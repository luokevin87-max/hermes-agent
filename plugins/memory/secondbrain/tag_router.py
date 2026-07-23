"""M3：查询时 Tag 路由剪枝。

从查询中提取 tag，用 tag 过滤候选条目（min_match 最少匹配数）。
无命中时 fallback 全量扫描（不损失召回）。
"""
from __future__ import annotations
import re

from .tag_extractor import DOMAIN_TAGS, BLACKLIST, extract_auto_tags


def extract_query_tags(query: str) -> list[str]:
    """从查询中提取 tag：DOMAIN_TAGS 命中 + token。"""
    if not query or not query.strip():
        return []
    query_lower = query.lower()
    tags: set[str] = set()
    for term in DOMAIN_TAGS:
        if term in query_lower:
            tags.add(term)
    known, _ = extract_auto_tags(query)
    for t in known:
        tags.add(t)
    return sorted(t for t in tags if t.lower() not in BLACKLIST)


def filter_by_tags(items: list[dict], query_tags: list[str], *,
                    min_match: int = 1) -> list[dict] | None:
    """用 query_tags 过滤 items。

    返回 None 表示无命中 → 调用方应 fallback 全量。
    返回 list 表示有命中（可能为空）。
    """
    if not query_tags:
        return items
    query_set = {t.lower() for t in query_tags}
    filtered = []
    for item in items:
        item_tags = {str(t).lower() for t in (item.get("tags") or [])}
        if not item_tags:
            text = str(item.get("text") or "").lower()
            item_tags = {t for t in query_set if t in text}
        if len(item_tags & query_set) >= min_match:
            filtered.append(item)
    if not filtered:
        return None
    return filtered
