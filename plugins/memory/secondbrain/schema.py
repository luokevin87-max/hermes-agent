"""L2 记忆条目完整数据模型。

所有字段都有默认值，保证从历史 row 反序列化时不报错。
"""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import Any, Optional

DEFAULT_CONFIDENCE = 0.3
DEFAULT_IMPORTANCE = 5
DEFAULT_TYPE = "fact"
DEFAULT_UNDERSTANDING_STAGE = "recall"
DEFAULT_URI_TAG = "viking://user/memories/general/"

VALID_TYPES = {
    "instruction", "fact", "decision", "goal", "commitment",
    "preference", "relationship", "context", "event",
    "learning", "observation", "artifact", "error",
}

VALID_STAGES = {"exposure", "recall", "explanation", "application", "migration"}


@dataclass
class MemoryEntry:
    """L2 记忆条目的完整数据模型。

    所有可选字段在 from_row() 反序列化缺字段时走默认值，保证向后兼容。
    """
    id: str
    text: str
    session_id: str = ""

    # M1 基础扩展
    type: str = DEFAULT_TYPE
    confidence: float = DEFAULT_CONFIDENCE
    importance: int = DEFAULT_IMPORTANCE
    valid_until: Optional[str] = None          # ISO 8601, None=永久
    tags: list[str] = field(default_factory=list)
    subjective: bool = False                    # 主客观隔离标志
    superseded: bool = False

    # M2 写入端补充
    uri_tag: str = DEFAULT_URI_TAG
    understanding_stage: str = DEFAULT_UNDERSTANDING_STAGE
    understanding_faults: list[dict] = field(default_factory=list)

    # M3 检索端补充
    access_count: int = 0

    # M4 反馈端补充
    hit_count: int = 0
    miss_count: int = 0

    # 元数据
    timestamp: str = ""
    platform: str = ""
    kind: str = "turn"
    source: str = "sync_turn"

    def to_row(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> "MemoryEntry":
        """从 history.jsonl 的一行反序列化，缺字段走默认值。"""
        return cls(
            id=str(row.get("id") or ""),
            text=str(row.get("text") or ""),
            session_id=str(row.get("session_id") or ""),
            type=str(row.get("type") or DEFAULT_TYPE),
            confidence=float(row.get("confidence") or DEFAULT_CONFIDENCE),
            importance=int(row.get("importance") or DEFAULT_IMPORTANCE),
            valid_until=row.get("valid_until") if row.get("valid_until") else None,
            tags=list(row.get("tags") or []),
            subjective=bool(row.get("subjective") or False),
            superseded=bool(row.get("superseded") or False),
            uri_tag=str(row.get("uri_tag") or DEFAULT_URI_TAG),
            understanding_stage=str(row.get("understanding_stage") or DEFAULT_UNDERSTANDING_STAGE),
            understanding_faults=list(row.get("understanding_faults") or []),
            access_count=int(row.get("access_count") or 0),
            hit_count=int(row.get("hit_count") or 0),
            miss_count=int(row.get("miss_count") or 0),
            timestamp=str(row.get("timestamp") or ""),
            platform=str(row.get("platform") or ""),
            kind=str(row.get("kind") or "turn"),
            source=str(row.get("source") or "sync_turn"),
        )
