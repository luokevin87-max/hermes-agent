"""LLM 批量分类模块（混合架构的 LLM 端统一入口）。

所有 B/C 类模块标记 needs_llm=True 的条目被收集到 _llm_pending_queue，
攒够 batch_size(5) 条后调用 classify_batch() → 构造结构化 prompt →
调轻量 LLM(haiku 级) → 解析 JSON → 按 entry id 回写 history.jsonl。

LLM 调用封装在 provider 内部，不暴露成 model tool，不影响 system prompt 缓存。
成本：5条/批 × $0.00025/条 = $0.00125/批，~$0.75/月。
"""
from __future__ import annotations
import json
import logging
import re
from typing import Any, Callable

logger = logging.getLogger(__name__)

VALID_TYPES = {
    "instruction", "fact", "decision", "goal", "commitment",
    "preference", "relationship", "context", "event",
    "learning", "observation", "artifact", "error",
}
VALID_STAGES = {"exposure", "recall", "explanation", "application", "migration"}
VALID_DIRS = {"preferences", "entities", "events", "patterns",
              "tools", "skills", "system", "general"}


def build_classification_prompt(batch: list[dict]) -> str:
    """构造 LLM 分类 prompt。只包含需要 LLM 重新判定的字段。"""
    items_text = []
    for item in batch:
        fields_str = ", ".join(item.get("pending_fields", []))
        items_text.append(
            f"- id: {item['id']}\n"
            f"  text: {item['text'][:300]}\n"
            f"  current_type: {item.get('current_type', 'fact')}\n"
            f"  needs_reclassification: [{fields_str}]"
        )
    return (
        "Classify each memory entry below. Only re-classify the fields listed "
        "in 'needs_reclassification'. Do NOT change fields not listed.\n\n"
        "Rules:\n"
        "- type: one of {instruction,fact,decision,goal,commitment,preference,"
        "relationship,context,event,learning,observation,artifact,error}. "
        "Judge by overall meaning, not single keywords.\n"
        "- understanding_stage: one of {exposure,recall,explanation,application,"
        "migration}. If the text expresses uncertainty or asks a question, "
        "it's likely exposure. Only mark as explanation/application/migration "
        "if the text demonstrates genuine understanding.\n"
        "- understanding_faults: list from {understanding_illusion,"
        "terminology_masking,template_dependency,example_lock_in,"
        "weak_transferability,explanation_gap}. Empty list if none.\n"
        "- uri_dir: one of {preferences,entities,events,patterns,tools,"
        "skills,system,general}.\n"
        "- tags: list of relevant technical terms not already captured.\n"
        "- subjective: true only if the content is a personal preference, "
        "emotional state, or interpersonal commitment. Technical facts "
        "expressed with emotional words are NOT subjective.\n\n"
        "Entries:\n" + "\n".join(items_text) + "\n\n"
        'Return JSON: {"results": [{"id": "...", "type": "...", '
        '"understanding_stage": "...", "understanding_faults": [...], '
        '"uri_dir": "...", "tags": [...], "subjective": bool, '
        '"confidence": 0.0-1.0}, ...]}'
    )


def parse_classification_response(response: str) -> dict[str, Any]:
    """解析 LLM 返回的 JSON。无效时返回空结果不抛异常。"""
    try:
        data = json.loads(response)
    except json.JSONDecodeError:
        m = re.search(r'\{[\s\S]*"results"[\s\S]*\}', response)
        if m:
            try:
                data = json.loads(m.group(0))
            except json.JSONDecodeError:
                return {"results": []}
        else:
            return {"results": []}
    for r in data.get("results", []):
        if r.get("type") and r["type"] not in VALID_TYPES:
            r["type"] = "fact"
        if r.get("understanding_stage") and r["understanding_stage"] not in VALID_STAGES:
            r["understanding_stage"] = "recall"
        if r.get("uri_dir") and r["uri_dir"] not in VALID_DIRS:
            r["uri_dir"] = "general"
    return data


def classify_batch(batch: list[dict], store: Any, *,
                   llm_call: Callable[[str], str] | None = None) -> dict[str, int]:
    """批量 LLM 分类 + 回写 history.jsonl。

    llm_call 为 None 时跳过 LLM（测试/不可用模式）。
    返回 {"classified": N, "skipped": N}。
    """
    if not batch:
        return {"classified": 0, "skipped": 0}
    if llm_call is None:
        logger.info("llm_classifier: no llm_call, skipping batch of %d items", len(batch))
        return {"classified": 0, "skipped": len(batch)}
    prompt = build_classification_prompt(batch)
    try:
        response = llm_call(prompt)
    except Exception as e:
        logger.warning("llm_classifier: LLM call failed: %s", e)
        return {"classified": 0, "skipped": len(batch)}
    parsed = parse_classification_response(response)
    updated = 0
    updates_by_id = {r["id"]: r for r in parsed.get("results", []) if r.get("id")}
    if not updates_by_id:
        return {"classified": 0, "skipped": len(batch)}
    try:
        history_path = store.path("l2/history.jsonl")
        lines = history_path.read_text(encoding="utf-8").splitlines()
        new_lines = []
        for line in lines:
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                new_lines.append(line)
                continue
            rid = str(row.get("id") or "")
            if rid in updates_by_id:
                update = updates_by_id[rid]
                pending = next(
                    (b.get("pending_fields", []) for b in batch if b["id"] == rid), []
                )
                if "type" in pending and "type" in update:
                    row["type"] = update["type"]
                if "understanding_stage" in pending and "understanding_stage" in update:
                    row["understanding_stage"] = update["understanding_stage"]
                if "understanding_faults" in pending and "understanding_faults" in update:
                    row["understanding_faults"] = update["understanding_faults"]
                if "uri_tag" in pending and "uri_dir" in update:
                    row["uri_tag"] = f"viking://user/memories/{update['uri_dir']}/"
                if "tags" in pending and "tags" in update:
                    existing = set(row.get("tags") or [])
                    existing.update(update.get("tags", []))
                    row["tags"] = sorted(existing)
                if "subjective" in update:
                    row["subjective"] = bool(update["subjective"])
                if "confidence" in update:
                    row["confidence"] = float(update["confidence"])
                updated += 1
            new_lines.append(json.dumps(row, ensure_ascii=False, sort_keys=True))
        history_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    except Exception as e:
        logger.warning("llm_classifier: failed to write back: %s", e)
    return {"classified": updated, "skipped": len(batch) - updated}
