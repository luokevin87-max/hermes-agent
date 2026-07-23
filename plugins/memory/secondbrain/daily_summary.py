"""M4：每日摘要 — TF-IDF 关键词共现聚类 + LLM/规则 fallback。"""
from __future__ import annotations
import re
from collections import Counter
from typing import Callable

_TOKEN_RE = re.compile(r"[\w\u4e00-\u9fff]+", re.UNICODE)


def _tokenize(text: str) -> list[str]:
    return [m.group(0).lower() for m in _TOKEN_RE.finditer(text or "")]


def _tfidf_cluster(memories: list[dict], *, n_clusters: int = 3) -> list[list[dict]]:
    if not memories:
        return []
    all_tokens: list[list[str]] = [_tokenize(str(m.get("text") or "")) for m in memories]
    df = Counter()
    for tokens in all_tokens:
        for t in set(tokens):
            df[t] += 1
    keywords_per_mem: list[set[str]] = []
    for tokens in all_tokens:
        tf = Counter(tokens)
        scored = {t: tf[t] / max(df[t], 1) for t in tokens}
        top = sorted(scored, key=scored.get, reverse=True)[:3]
        keywords_per_mem.append(set(top))
    clusters: list[list[dict]] = []
    used = [False] * len(memories)
    for i, m in enumerate(memories):
        if used[i]:
            continue
        cluster = [m]
        used[i] = True
        for j in range(i + 1, len(memories)):
            if used[j]:
                continue
            if keywords_per_mem[i] & keywords_per_mem[j]:
                cluster.append(memories[j])
                used[j] = True
        clusters.append(cluster)
    if len(clusters) > n_clusters:
        clusters.sort(key=len, reverse=True)
        merged = clusters[:n_clusters - 1] + [sum(clusters[n_clusters - 1:], [])]
        clusters = merged
    return clusters


def generate_daily_summary(date: str, memories: list[dict], *,
                           llm_summarize: Callable | None = None,
                           n_clusters: int = 3) -> str:
    """生成每日摘要。LLM 不可用时用规则聚合。"""
    if not memories:
        return ""
    clusters = _tfidf_cluster(memories, n_clusters=min(n_clusters, max(1, len(memories) // 5 + 1)))
    if llm_summarize:
        try:
            return llm_summarize(clusters)
        except Exception:
            pass
    tokens = []
    for m in memories:
        tokens.extend(_tokenize(str(m.get("text") or "")))
    top = Counter(tokens).most_common(5)
    keywords = ", ".join(t for t, _ in top)
    return f"今日共记录 {len(memories)} 条记忆。高频关键词：{keywords}"
