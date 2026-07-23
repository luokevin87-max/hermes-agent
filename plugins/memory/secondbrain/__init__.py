from __future__ import annotations

import hashlib
import re
from typing import Any, Dict, List, Optional

from agent.memory_provider import MemoryProvider

from .index import SecondBrainIndex
from .recall_cache import RecallCache
from .schema import MemoryEntry
from .store import SecondBrainStore, utc_now_iso
from .typed_memory import TypedMemoryClassifier
from .tag_extractor import extract_auto_tags
from .uri_classifier import classify_uri_tag
from .understanding import detect_faults, classify_understanding
from .time_awareness import extract_valid_until, default_valid_until

_SKILL_TAG_RE = re.compile(r"<skill\s+name=[\"']?([^\"'>\s]+)[\"']?\s*>")
_SKILL_INVOCATION_RE = re.compile(
    r'(?:invoked|with)\s+the\s+"([^"]+)"\s+skill',
    re.IGNORECASE,
)


def _truthy(value: Any, default: bool = True) -> bool:
    if value is None:
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


class SecondBrainMemoryProvider(MemoryProvider):
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self._config = dict(config or {})
        self._session_id = ""
        self._platform = ""
        self._store: SecondBrainStore | None = None
        self._index: SecondBrainIndex | None = None
        self._auto_capture = _truthy(self._config.get("auto_capture"), True)
        self._recall_top_k = _int(self._config.get("recall_top_k"), 5)
        self._recall_char_limit = _int(self._config.get("recall_char_limit"), 3500)
        self._raw_char_threshold = _int(self._config.get("raw_char_threshold"), 2500)
        self._output_char_threshold = _int(
            self._config.get("output_char_threshold"), 1800
        )
        self._llm_pending_queue: list[dict] = []  # M2: 待 LLM 批量分类队列
        self._last_retrieved_entries: list[dict] = []  # M4: 上一轮检索结果（用于反馈）

    @property
    def name(self) -> str:
        return "secondbrain"

    def is_available(self) -> bool:
        return True

    def initialize(self, session_id: str, **kwargs) -> None:
        hermes_home = kwargs.get("hermes_home")
        if not hermes_home:
            from hermes_constants import get_hermes_home

            hermes_home = get_hermes_home()
        self._session_id = session_id
        self._platform = str(kwargs.get("platform") or "")
        self._store = SecondBrainStore(hermes_home)
        self._store.init_tree()
        self._index = SecondBrainIndex(self._store)

    def system_prompt_block(self) -> str:
        return ""

    def get_config_schema(self):
        return [
            {
                "key": "auto_capture",
                "description": "Automatically write completed turns to L2",
                "default": "true",
                "choices": ["true", "false"],
            },
            {
                "key": "recall_top_k",
                "description": "Maximum second-brain memories recalled per turn",
                "default": "5",
            },
            {
                "key": "recall_char_limit",
                "description": "Maximum characters injected as dynamic context",
                "default": "3500",
            },
            {
                "key": "raw_char_threshold",
                "description": "Long user input threshold for L3 raw promotion",
                "default": "2500",
            },
            {
                "key": "output_char_threshold",
                "description": "Assistant output threshold for L3 outputs promotion",
                "default": "1800",
            },
        ]

    def save_config(self, values: Dict[str, Any], hermes_home: str) -> None:
        del values, hermes_home
        from hermes_cli.config import load_config, save_config

        cfg = load_config()
        cfg.setdefault("memory", {})["provider"] = "secondbrain"
        plugins_cfg = cfg.setdefault("plugins", {})
        enabled = list(plugins_cfg.get("enabled") or [])
        if "secondbrain-observer" not in enabled:
            enabled.append("secondbrain-observer")
        plugins_cfg["enabled"] = enabled
        save_config(cfg)

    def sync_turn(
        self,
        user_content: str,
        assistant_content: str,
        *,
        session_id: str = "",
        messages: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        if not self._auto_capture or not self._store or not self._index:
            return
        text = self._memory_text(user_content, assistant_content)
        if len(text.strip()) < 24:
            return

        # M4: 反馈闭环 — 引用检测 + 置信度更新
        fb_cfg = (self._config.get("secondbrain") or {}).get("feedback") or {}
        if _truthy(fb_cfg.get("enabled"), True) and self._last_retrieved_entries and assistant_content:
            try:
                from .feedback import update_memory_feedback, ConfidenceStateMachine
                csm = ConfidenceStateMachine(
                    hit_delta=float(fb_cfg.get("confidence_hit_delta", 0.05)),
                    miss_delta=float(fb_cfg.get("confidence_miss_delta", 0.03)),
                    archive_threshold=float(fb_cfg.get("archive_threshold", 0.2)),
                    miss_threshold=int(fb_cfg.get("miss_decay_threshold", 3)),
                )
                update_memory_feedback(self._last_retrieved_entries, assistant_content, csm=csm)
            except Exception:
                pass
        self._last_retrieved_entries = []

        event_id = self._event_id(session_id or self._session_id, text)
        entry = MemoryEntry(
            id=event_id,
            text=text,
            session_id=session_id or self._session_id,
            timestamp=utc_now_iso(),
            platform=self._platform,
            kind="turn",
            source="sync_turn",
        )

        sb_cfg = self._config.get("secondbrain") or {}
        llm_cfg = sb_cfg.get("llm_classifier") or {}
        needs_llm_fields: list[str] = []

        # 1. Typed Memory — B 类
        if _truthy((sb_cfg.get("typed_memory") or {}).get("enabled"), True):
            try:
                result = TypedMemoryClassifier().classify(
                    text,
                    llm_threshold=float(llm_cfg.get("rule_confidence_threshold", 0.8)),
                )
                entry.type = result.type
                entry.confidence = result.confidence
                if result.needs_llm:
                    needs_llm_fields.append("type")
            except Exception:
                pass

        # 2. Tag 提取 — B 类，返回 (known, unknown)
        if _truthy((sb_cfg.get("tag_extraction") or {}).get("enabled"), True):
            try:
                known, unknown = extract_auto_tags(text)
                entry.tags = known
                if unknown:
                    needs_llm_fields.append("tags")
            except Exception:
                pass

        # 3. URI 命名空间 — B 类，返回 (uri, confidence, needs_llm)
        try:
            uri, uri_conf, uri_needs_llm = classify_uri_tag(entry.type, text)
            entry.uri_tag = uri
            if uri_needs_llm:
                needs_llm_fields.append("uri_tag")
        except Exception:
            pass

        # 4. 理解检测 — C 类
        if _truthy((sb_cfg.get("understanding") or {}).get("enabled"), True):
            try:
                entry.understanding_faults = detect_faults(text)
                cls_result = classify_understanding(text)
                entry.understanding_stage = cls_result["stage"]
                if cls_result.get("needs_llm"):
                    needs_llm_fields.append("understanding_stage")
                    needs_llm_fields.append("understanding_faults")
            except Exception:
                pass

        # 5. 时间感知 — A 类（纯规则，无 LLM）
        if _truthy((sb_cfg.get("time_awareness") or {}).get("enabled"), True):
            try:
                vu = extract_valid_until(text)
                if not vu:
                    defaults = (sb_cfg.get("time_awareness") or {}).get("defaults") or {}
                    days = int(defaults.get("l2", 90))
                    vu = default_valid_until("l2", days=days)
                entry.valid_until = vu
            except Exception:
                pass

        # 6. 主客观隔离 — 从 typed_memory type 派生，不做关键词匹配
        SUBJECTIVE_TYPES = {"preference", "commitment", "relationship"}
        entry.subjective = entry.type in SUBJECTIVE_TYPES

        # 写入前：LLM 分类启用且有条目需要兜底 → 加入批量队列
        if (_truthy(llm_cfg.get("enabled"), True) and needs_llm_fields
                and entry.id and entry.text):
            self._llm_pending_queue.append({
                "id": entry.id,
                "text": entry.text,
                "current_type": entry.type,
                "pending_fields": needs_llm_fields,
            })
            if len(self._llm_pending_queue) >= _int(llm_cfg.get("batch_size"), 5):
                from .llm_classifier import classify_batch
                classify_batch(self._llm_pending_queue, self._store)
                self._llm_pending_queue.clear()

        row = entry.to_row()
        self._store.append_jsonl("l2/history.jsonl", row)
        self._store.append_jsonl(
            "traces/write_trace.jsonl",
            {
                "event": "sync_turn",
                "id": event_id,
                "timestamp": row["timestamp"],
                "session_id": row["session_id"],
                "chars": len(text),
            },
        )
        skill_names = self._extract_skill_names(messages or [])
        if skill_names:
            from .skills import SecondBrainSkillTracker

            tracker = SecondBrainSkillTracker(self._store)
            for skill_name in skill_names:
                tracker.record_skill_usage(
                    skill_name,
                    success=bool(assistant_content.strip()),
                    session_id=row["session_id"],
                )

        from .promotion import L3PromotionPolicy

        promoted = L3PromotionPolicy(
            self._store,
            raw_char_threshold=self._raw_char_threshold,
            output_char_threshold=self._output_char_threshold,
        ).promote_turn(
            user_content,
            assistant_content,
            session_id=row["session_id"],
            event_id=event_id,
        )
        if promoted["raw_paths"] or promoted["output_paths"]:
            self._store.append_jsonl(
                "traces/write_trace.jsonl",
                {
                    "event": "l3_promote",
                    "id": event_id,
                    "timestamp": utc_now_iso(),
                    "session_id": row["session_id"],
                    "raw_paths": promoted["raw_paths"],
                    "output_paths": promoted["output_paths"],
                },
            )
        self._index.rebuild()

    def prefetch(self, query: str, *, session_id: str = "") -> str:
        if not self._store or not self._index or len((query or "").strip()) < 8:
            return ""
        recall_session_id = session_id or self._session_id
        index_payload = self._store.read_json(
            "l2/index.json", {"rebuilt_at": "", "items": []}
        )
        cache = RecallCache(self._store)
        cache_key = cache.key(
            query=query,
            session_id=recall_session_id,
            top_k=self._recall_top_k,
            index_rebuilt_at=str(index_payload.get("rebuilt_at") or ""),
        )
        cached = cache.get(cache_key)
        if cached:
            self._store.append_jsonl(
                "traces/recall_trace.jsonl",
                {
                    "event": "prefetch",
                    "timestamp": utc_now_iso(),
                    "session_id": recall_session_id,
                    "query": query[:500],
                    "cache": "hit",
                    "results": [],
                },
            )
            return cached[: self._recall_char_limit]

        results = self._index.search(
            query, limit=self._recall_top_k * 2, session_id=recall_session_id
        )
        if not results:
            return ""

        # M3: 加权排序后处理
        sb_cfg = self._config.get("secondbrain") or {}
        retrieval_cfg = sb_cfg.get("retrieval") or {}
        h_cfg = retrieval_cfg.get("hotness") or {}
        h_enabled = _truthy(h_cfg.get("enabled") if isinstance(h_cfg, dict) else True, True)
        results = self._index.post_process(
            results, query,
            weights=retrieval_cfg.get("weights"),
            understanding_boost=retrieval_cfg.get("understanding_boost"),
            hotness_cfg={"enabled": h_enabled},
        )
        results = results[:self._recall_top_k]
        if not results:
            return ""
        parts = ["## Second Brain Context"]
        total = len(parts[0])
        for result in results:
            snippet = self._snippet(result["text"], 420)
            block = (
                f"- Source: {result['path']}\n"
                f"  Title: {result['title']}\n"
                f"  Reason: {result['reason']}\n"
                f"  Memory: {snippet}"
            )
            if total + len(block) > self._recall_char_limit:
                break
            parts.append(block)
            total += len(block)
        text = "\n".join(parts)
        cache.put(
            cache_key,
            text,
            {
                "session_id": recall_session_id,
                "query": query[:500],
                "result_count": len(results),
            },
        )
        self._store.append_jsonl(
            "traces/recall_trace.jsonl",
            {
                "event": "prefetch",
                "timestamp": utc_now_iso(),
                "session_id": recall_session_id,
                "query": query[:500],
                "cache": "miss",
                "results": [
                    {
                        "path": r["path"],
                        "score": r["score"],
                        "session_id": r.get("session_id", ""),
                    }
                    for r in results
                ],
            },
        )
        self._last_retrieved_entries = results  # M4: 记录给下一轮反馈
        return text[: self._recall_char_limit]

    def queue_prefetch(self, query: str, *, session_id: str = "") -> None:
        return None

    def on_pre_compress(self, messages: List[Dict[str, Any]]) -> str:
        if not self._store:
            return ""
        text = "\n".join(
            str(m.get("content") or "")[:1000] for m in messages if isinstance(m, dict)
        )
        if text.strip():
            self._store.append_jsonl(
                "l2/history.jsonl",
                {
                    "id": self._event_id(self._session_id, text),
                    "kind": "pre_compress",
                    "timestamp": utc_now_iso(),
                    "session_id": self._session_id,
                    "text": text[:4000],
                    "source": "on_pre_compress",
                },
            )
        return ""

    def on_session_end(self, messages: List[Dict[str, Any]]) -> None:
        del messages
        if self._index:
            self._index.rebuild()
        if self._store:
            from .dream import SecondBrainDream

            SecondBrainDream(self._store).run()

    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        return []

    def handle_tool_call(self, tool_name: str, args: Dict[str, Any], **kwargs) -> str:
        del tool_name, args, kwargs
        return '{"error":"secondbrain exposes no model tools in v1"}'

    def _memory_text(self, user_content: str, assistant_content: str) -> str:
        return f"User: {user_content[:2000]}\nAssistant: {assistant_content[:2000]}"

    def _extract_skill_names(self, messages: List[Dict[str, Any]]) -> list[str]:
        names: list[str] = []
        for msg in messages:
            content = str(msg.get("content") or "")
            names.extend(_SKILL_TAG_RE.findall(content))
            names.extend(_SKILL_INVOCATION_RE.findall(content))
        return sorted({name.strip() for name in names if name.strip()})

    def _event_id(self, session_id: str, text: str) -> str:
        h = hashlib.sha256(f"{session_id}\n{text}".encode("utf-8")).hexdigest()[:16]
        return f"sb-{h}"

    def _snippet(self, text: str, limit: int) -> str:
        one_line = " ".join((text or "").split())
        return one_line if len(one_line) <= limit else one_line[: limit - 1] + "..."


def register(ctx):
    ctx.register_memory_provider(SecondBrainMemoryProvider())
