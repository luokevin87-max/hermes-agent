"""M6：多通道上下文同步 — 跨平台消息聚合去重（默认关）。

按 message_id 去重，timestamp 排序，limit 截断。
"""
from __future__ import annotations


def aggregate_timeline(messages: list[dict], *, limit: int = 20) -> list[dict]:
    """跨通道消息聚合到统一时间线。

    去重方式：相同 message_id 保留第一条。
    排序：timestamp 升序。
    """
    seen_ids: set[str] = set()
    unique = []
    for m in messages:
        mid = str(m.get("message_id") or "")
        if mid and mid in seen_ids:
            continue
        seen_ids.add(mid)
        unique.append(m)
    unique.sort(key=lambda m: str(m.get("timestamp") or ""))
    return unique[:limit]


def deduplicate_by_content(messages: list[dict], *, threshold: int = 50) -> list[dict]:
    """按内容相似度去重：前 threshold 字符相同视为重复。"""
    seen: set[str] = set()
    unique = []
    for m in messages:
        content = str(m.get("content") or m.get("text") or "")[:threshold]
        if content and content in seen:
            continue
        seen.add(content)
        unique.append(m)
    return unique
