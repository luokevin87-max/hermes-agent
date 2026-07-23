from __future__ import annotations

from typing import Any

from .store import SecondBrainStore, utc_now_iso


class SecondBrainSkillTracker:
    def __init__(self, store: SecondBrainStore):
        self.store = store

    def record_skill_usage(
        self,
        skill_name: str,
        *,
        success: bool,
        duration_s: float = 0.0,
        session_id: str = "",
    ) -> None:
        name = (skill_name or "").strip()
        if not name:
            return
        row = {
            "skill_name": name,
            "timestamp": utc_now_iso(),
            "success": bool(success),
            "duration_s": float(duration_s or 0),
            "session_id": session_id or "",
        }
        self.store.append_jsonl("skills/skill_log.jsonl", row)
        self._update_stats(row)

    def _update_stats(self, row: dict[str, Any]) -> None:
        stats = self.store.read_json("skills/skill_stats.json", {})
        name = row["skill_name"]
        current = dict(stats.get(name) or {})
        current["usage_count"] = int(current.get("usage_count") or 0) + 1
        current["success_count"] = int(current.get("success_count") or 0) + (
            1 if row["success"] else 0
        )
        current["failure_count"] = int(current.get("failure_count") or 0) + (
            0 if row["success"] else 1
        )
        current["last_used_at"] = row["timestamp"]
        total_duration = float(current.get("_total_duration_s") or 0.0) + float(
            row["duration_s"] or 0
        )
        current["_total_duration_s"] = total_duration
        current["avg_duration_s"] = total_duration / max(current["usage_count"], 1)
        stats[name] = current
        self.store.atomic_write_json("skills/skill_stats.json", stats)
