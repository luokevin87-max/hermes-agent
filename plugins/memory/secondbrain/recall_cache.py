from __future__ import annotations

import hashlib
from typing import Any

from .store import SecondBrainStore, utc_now_iso


class RecallCache:
    def __init__(self, store: SecondBrainStore, max_entries: int = 128):
        self.store = store
        self.max_entries = max_entries

    def key(
        self, *, query: str, session_id: str, top_k: int, index_rebuilt_at: str
    ) -> str:
        raw = "\n".join(
            [
                session_id or "",
                query.strip().lower(),
                str(top_k),
                index_rebuilt_at or "",
            ]
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]

    def get(self, key: str) -> str:
        payload = self.store.read_json(
            "l2/recall_cache.json", {"version": 1, "entries": {}}
        )
        entry = (payload.get("entries") or {}).get(key)
        if not isinstance(entry, dict):
            return ""
        text = str(entry.get("text") or "")
        if text:
            entry["last_used_at"] = utc_now_iso()
            payload["entries"][key] = entry
            self.store.atomic_write_json("l2/recall_cache.json", payload)
        return text

    def put(self, key: str, text: str, metadata: dict[str, Any]) -> None:
        payload = self.store.read_json(
            "l2/recall_cache.json", {"version": 1, "entries": {}}
        )
        entries = dict(payload.get("entries") or {})
        entries[key] = {
            "text": text,
            "metadata": metadata,
            "created_at": utc_now_iso(),
            "last_used_at": utc_now_iso(),
        }
        while len(entries) > self.max_entries:
            oldest = min(entries, key=lambda k: entries[k].get("last_used_at") or "")
            entries.pop(oldest, None)
        self.store.atomic_write_json(
            "l2/recall_cache.json", {"version": 1, "entries": entries}
        )
