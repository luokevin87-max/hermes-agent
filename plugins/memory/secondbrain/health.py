from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from .store import SecondBrainStore


def _parse_ts(value: str) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


class SecondBrainHealth:
    def __init__(self, store: SecondBrainStore):
        self.store = store

    def run(self, *, stale_days: int = 30) -> dict[str, Any]:
        rows = self.store.read_jsonl("l2/history.jsonl")
        index = self.store.read_json("l2/index.json", {"items": []})
        stale = self._stale(rows, stale_days=stale_days)
        inconsistencies = self._index_inconsistencies(
            rows, list(index.get("items") or [])
        )
        recommendations = self._recommendations(stale, inconsistencies)
        return {
            "stale_count": len(stale),
            "stale": stale,
            "inconsistency_count": len(inconsistencies),
            "inconsistencies": inconsistencies,
            "recommendations": recommendations,
        }

    def _stale(
        self, rows: list[dict[str, Any]], *, stale_days: int
    ) -> list[dict[str, Any]]:
        cutoff = datetime.now(timezone.utc) - timedelta(days=stale_days)
        out = []
        for row in rows:
            ts = _parse_ts(str(row.get("timestamp") or ""))
            if ts is not None and ts < cutoff:
                out.append({"id": str(row.get("id") or ""), "timestamp": ts.isoformat()})
        return out

    def _index_inconsistencies(
        self, rows: list[dict[str, Any]], items: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        indexed_ids = {
            str(item.get("id") or "") for item in items if item.get("source") == "l2"
        }
        missing = []
        for row in rows:
            row_id = str(row.get("id") or "")
            if row_id and row_id not in indexed_ids:
                missing.append({"id": row_id, "problem": "missing_from_index"})
        return missing

    def _recommendations(
        self, stale: list[dict[str, Any]], inconsistencies: list[dict[str, Any]]
    ) -> list[str]:
        recs = []
        if stale:
            recs.append("Review stale L2 memories and promote durable knowledge to L3 wiki/core.")
        if inconsistencies:
            recs.append("Run `hermes memory brain rebuild` to repair the L2 index.")
        return recs
