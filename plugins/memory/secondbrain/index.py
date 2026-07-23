from __future__ import annotations

import math
import re
from collections import Counter
from pathlib import Path
from typing import Any

from .store import SecondBrainStore, utc_now_iso

_TOKEN_RE = re.compile(r"[\w\u4e00-\u9fff]+", re.UNICODE)
BM25_K1 = 1.5
BM25_B = 0.75


def tokenize(text: str) -> list[str]:
    return [m.group(0).lower() for m in _TOKEN_RE.finditer(text or "")]


def _term_counts(text: str) -> dict[str, int]:
    return dict(Counter(tokenize(text)))


def _doc_len(item: dict[str, Any]) -> int:
    return max(sum(int(v) for v in (item.get("terms") or {}).values()), 1)


class SecondBrainIndex:
    def __init__(self, store: SecondBrainStore):
        self.store = store

    def rebuild(self) -> dict[str, int]:
        items: list[dict[str, Any]] = []
        for row in self.store.read_jsonl("l2/history.jsonl"):
            text = str(row.get("text") or "")
            if text.strip():
                terms = _term_counts(text)
                items.append(
                    {
                        "id": str(row.get("id") or f"l2-{len(items) + 1}"),
                        "source": "l2",
                        "path": "l2/history.jsonl",
                        "title": str(row.get("kind") or "L2 memory"),
                        "text": text,
                        "terms": terms,
                        "doc_len": _doc_len({"terms": terms}),
                        "session_id": str(row.get("session_id") or ""),
                        "updated_at": str(row.get("timestamp") or ""),
                        # M3: 检索端加权排序需要的字段
                        "type": str(row.get("type") or "fact"),
                        "tags": list(row.get("tags") or []),
                        "valid_until": row.get("valid_until"),
                        "understanding_stage": str(row.get("understanding_stage") or "recall"),
                        "importance": int(row.get("importance") or 5),
                        "access_count": int(row.get("access_count") or 0),
                        "hit_count": int(row.get("hit_count") or 0),
                        "miss_count": int(row.get("miss_count") or 0),
                        "subjective": bool(row.get("subjective") or False),
                    }
                )

        for rel_dir in ["l3/raw", "l3/wiki", "l3/outputs", "l3/core"]:
            for path in self.store.iter_markdown(rel_dir):
                text = path.read_text(encoding="utf-8", errors="replace")
                rel = path.relative_to(self.store.root).as_posix()
                title = self._title_from_markdown(path, text)
                terms = _term_counts(text)
                items.append(
                    {
                        "id": rel,
                        "source": "l3",
                        "path": rel,
                        "title": title,
                        "text": text[:8000],
                        "terms": terms,
                        "doc_len": _doc_len({"terms": terms}),
                        "session_id": "",
                        "updated_at": "",
                    }
                )

        self.store.atomic_write_json(
            "l2/index.json",
            {
                "version": 1,
                "rebuilt_at": utc_now_iso(),
                "items": items,
            },
        )
        return {"items": len(items)}

    def search(
        self, query: str, limit: int = 5, *, session_id: str = ""
    ) -> list[dict[str, Any]]:
        index = self.store.read_json("l2/index.json", {"items": []})
        items = list(index.get("items") or [])
        if not items:
            self.rebuild()
            index = self.store.read_json("l2/index.json", {"items": []})
            items = list(index.get("items") or [])

        query_terms = tokenize(query)
        if not query_terms:
            return []

        scoped_session_id = str(session_id or "").strip()
        if scoped_session_id:
            primary_items = [
                item
                for item in items
                if item.get("source") != "l2"
                or str(item.get("session_id") or "") == scoped_session_id
            ]
            fallback_items = [
                item
                for item in items
                if item.get("source") == "l2"
                and str(item.get("session_id") or "") != scoped_session_id
            ]
        else:
            primary_items = items
            fallback_items = []

        doc_count = max(len(items), 1)
        df = Counter()
        for item in items:
            for term in (item.get("terms") or {}).keys():
                df[term] += 1

        scored = self._score_items(primary_items, query_terms, df, doc_count)
        if not scored and fallback_items:
            scored = self._score_items(fallback_items, query_terms, df, doc_count)

        scored.sort(key=lambda row: row["score"], reverse=True)
        return scored[:limit]

    def _score_items(
        self,
        items: list[dict[str, Any]],
        query_terms: list[str],
        df: Counter,
        doc_count: int,
    ) -> list[dict[str, Any]]:
        scored: list[dict[str, Any]] = []
        avgdl = max(sum(_doc_len(item) for item in items) / max(len(items), 1), 1.0)
        for item in items:
            terms = item.get("terms") or {}
            score = 0.0
            matched: list[str] = []
            for term in query_terms:
                tf = int(terms.get(term) or 0)
                if not tf:
                    continue
                matched.append(term)
                idf = math.log(1 + (doc_count - df[term] + 0.5) / (df[term] + 0.5))
                length_norm = BM25_K1 * (
                    1 - BM25_B + BM25_B * (_doc_len(item) / avgdl)
                )
                score += idf * ((tf * (BM25_K1 + 1)) / (tf + length_norm))
            if score > 0:
                scored.append(
                    {
                        "id": item["id"],
                        "source": item["source"],
                        "path": item["path"],
                        "title": item.get("title") or item["path"],
                        "text": item.get("text") or "",
                        "session_id": str(item.get("session_id") or ""),
                        "score": round(score, 4),
                        "algorithm": "bm25",
                        "reason": f"matched terms: {', '.join(sorted(set(matched)))}",
                        # M3: 检索端加权排序字段
                        "type": item.get("type", "fact"),
                        "tags": item.get("tags", []),
                        "valid_until": item.get("valid_until"),
                        "understanding_stage": item.get("understanding_stage", "recall"),
                        "importance": item.get("importance", 5),
                        "access_count": item.get("access_count", 0),
                        "subjective": item.get("subjective", False),
                    }
                )
        return scored

    def post_process(
        self, scored: list[dict], query: str, *,
        weights: dict | None = None,
        understanding_boost: dict | None = None,
        hotness_cfg: dict | None = None,
    ) -> list[dict]:
        """BM25 打分后的加权排序：过期过滤 → Tag 剪枝 → 加权 → Hotness。"""
        if not scored:
            return scored
        if weights is None:
            weights = {"semantic": 0.6, "keyword": 0.2, "importance": 0.2}
        if understanding_boost is None:
            understanding_boost = {
                "exposure": 1.0, "recall": 1.0,
                "explanation": 1.15, "application": 1.3, "migration": 1.5,
            }
        if hotness_cfg is None:
            hotness_cfg = {"enabled": True}

        # 1. 过期过滤
        from .time_awareness import is_expired
        scored = [r for r in scored if not is_expired(r.get("valid_until"))]

        # 2. Tag 剪枝
        from .tag_router import extract_query_tags, filter_by_tags
        query_tags = extract_query_tags(query)
        if query_tags:
            filtered = filter_by_tags(scored, query_tags)
            if filtered is not None:
                scored = filtered

        # 3. 加权排序
        from .hotness import compute_hotness
        max_bm25 = max((r["score"] for r in scored), default=1.0)
        for r in scored:
            bm25_norm = r["score"] / max_bm25 if max_bm25 > 0 else 0
            importance = float(r.get("importance") or 5) / 10.0
            stage = r.get("understanding_stage") or "recall"
            stage_boost = understanding_boost.get(stage, 1.0)
            hotness = compute_hotness(r, base_score=0.5, **hotness_cfg)
            w_sem = float(weights.get("semantic", 0.6))
            w_kw = float(weights.get("keyword", 0.2))
            w_imp = float(weights.get("importance", 0.2))
            hybrid = (w_sem * bm25_norm + w_kw * bm25_norm + w_imp * importance)
            r["hybrid_score"] = round(hybrid * stage_boost * hotness, 4)
        scored.sort(key=lambda r: r.get("hybrid_score", 0), reverse=True)
        return scored

    def _title_from_markdown(self, path: Path, text: str) -> str:
        for line in text.splitlines():
            if line.startswith("# "):
                return line[2:].strip()
        return path.stem.replace("-", " ").strip().title()
