"""M4：三步冲突检测 — 词重叠 → embedding(占位) → 规则/lLM 终判。

词重叠≥3 预筛（缩小候选集），embedding 相似度预检（有 provider 时启用），
规则终判（同 type + 高 Jaccard）或 LLM 终判。
"""
from __future__ import annotations
import re
from typing import Callable

_TOKEN_RE = re.compile(r"[\w\u4e00-\u9fff]+", re.UNICODE)


def _tokenize(text: str) -> set[str]:
    return {m.group(0).lower() for m in _TOKEN_RE.finditer(text or "")}


def _word_overlap_filter(memories: list[dict], *,
                         min_common_words: int = 3) -> list[tuple[dict, dict]]:
    """词重叠预筛选：≥min_common_words 个共同词才进下一步。"""
    pairs = []
    n = len(memories)
    token_sets = [(m, _tokenize(str(m.get("text") or ""))) for m in memories]
    for i in range(n):
        for j in range(i + 1, n):
            common = token_sets[i][1] & token_sets[j][1]
            if len(common) >= min_common_words:
                pairs.append((token_sets[i][0], token_sets[j][0]))
    return pairs


def _rule_judge(m1: dict, m2: dict) -> str:
    """无 LLM 时的规则判定：同 type + 高词重叠 → 疑似矛盾。"""
    if m1.get("type") != m2.get("type"):
        return "unrelated"
    t1 = _tokenize(str(m1.get("text") or ""))
    t2 = _tokenize(str(m2.get("text") or ""))
    overlap = len(t1 & t2)
    union = max(len(t1 | t2), 1)
    jaccard = overlap / union
    if jaccard >= 0.6:
        return "contradiction"
    if jaccard >= 0.3:
        return "complement"
    return "unrelated"


def detect_conflicts(memories: list[dict], *,
                     llm_judge: Callable[[str, str], str] | None = None,
                     min_common_words: int = 3) -> list[dict]:
    """三步冲突检测：词重叠预筛选 → 规则/LLM 终判。

    纯字符串操作，无外部依赖。embedding 相似度在 provider 可用时可选挂载。
    """
    candidates = _word_overlap_filter(memories, min_common_words=min_common_words)
    conflicts = []
    for m1, m2 in candidates:
        verdict = llm_judge(str(m1.get("text") or ""), str(m2.get("text") or "")) \
            if llm_judge else _rule_judge(m1, m2)
        if verdict == "contradiction":
            conflicts.append({
                "m1_id": m1.get("id"),
                "m2_id": m2.get("id"),
                "m1_text": str(m1.get("text") or "")[:100],
                "m2_text": str(m2.get("text") or "")[:100],
                "verdict": verdict,
                "confidence": 0.9 if llm_judge else 0.7,
            })
    return conflicts
