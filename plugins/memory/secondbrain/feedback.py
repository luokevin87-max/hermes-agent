"""M4：反馈闭环 — 引用检测 + 置信度状态机。

在 sync_turn 中利用 assistant_content 检测哪些检索召回的记忆被实际引用。
引用 → hit（置信度+0.05）；未引用 → miss（累计3次衰减-0.1）。
置信度低于阈值 → archive。
"""
from __future__ import annotations
import re
from typing import Any

HIT_DELTA = 0.05
MISS_DELTA = 0.03
DECAY_DELTA = 0.1
MISS_THRESHOLD = 3
ARCHIVE_THRESHOLD = 0.2

_CITATION_PATTERNS = [
    r"上次.*?说过",
    r"根据.*?记录",
    r"根据.*?偏好",
    r"之前的.*?提到",
]


class ConfidenceStateMachine:
    """置信度生命周期：假设(0.3) → 确认(0.5) → 衰退 → 归档(0.2)。纯规则，零 token。"""

    def __init__(self, *, hit_delta: float = HIT_DELTA, miss_delta: float = MISS_DELTA,
                 decay_delta: float = DECAY_DELTA, miss_threshold: int = MISS_THRESHOLD,
                 archive_threshold: float = ARCHIVE_THRESHOLD):
        self.hit_delta = hit_delta
        self.miss_delta = miss_delta
        self.decay_delta = decay_delta
        self.miss_threshold = miss_threshold
        self.archive_threshold = archive_threshold

    def transition(self, mem: dict[str, Any], event: str) -> None:
        if event == "hit":
            mem["confidence"] = min(1.0, float(mem.get("confidence", 0.3)) + self.hit_delta)
            mem["hit_count"] = int(mem.get("hit_count", 0)) + 1
            mem["miss_count"] = 0
        elif event == "miss":
            mem["miss_count"] = int(mem.get("miss_count", 0)) + 1
            if mem["miss_count"] >= self.miss_threshold:
                mem["confidence"] = max(0.0, float(mem.get("confidence", 0.5)) - self.decay_delta)
            if float(mem.get("confidence", 0.5)) < self.archive_threshold:
                mem["status"] = "archived"


def extract_citations(response: str, memories: list[dict]) -> set[str]:
    """提取回复中直接引用的记忆 ID。"""
    cited: set[str] = set()
    for mem in memories:
        mem_id = str(mem.get("id") or "")
        text = str(mem.get("text") or "")
        if not mem_id or not text:
            continue
        if text[:20] in response:
            cited.add(mem_id)
            continue
        keywords = text.split()[:3]
        for pattern in _CITATION_PATTERNS:
            if re.search(pattern, response):
                if any(kw in response for kw in keywords if len(kw) > 2):
                    cited.add(mem_id)
                    break
    return cited


def update_memory_feedback(retrieved: list[dict], llm_response: str, *,
                            csm: ConfidenceStateMachine | None = None) -> dict[str, int]:
    """根据 LLM 回复更新召回记忆的权重和置信度。返回统计。"""
    if csm is None:
        csm = ConfidenceStateMachine()
    cited_ids = extract_citations(llm_response, retrieved)
    stats = {"hit": 0, "miss": 0, "archived": 0}
    for mem in retrieved:
        mem_id = str(mem.get("id") or "")
        if mem_id in cited_ids:
            csm.transition(mem, "hit")
            stats["hit"] += 1
        else:
            csm.transition(mem, "miss")
            stats["miss"] += 1
            if mem.get("status") == "archived":
                stats["archived"] += 1
    return stats
