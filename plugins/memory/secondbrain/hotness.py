"""M3：Hotness Score 热度评分。

base_score × (1 + activity_bonus) × time_decay
activity_bonus = min(cap, access_count × 0.05)
time_decay = max(floor, 1.0 - days_since_creation / 365)
"""
from __future__ import annotations
from datetime import datetime, timezone


def compute_hotness(entry: dict, base_score: float, *,
                    enabled: bool = True,
                    activity_bonus_cap: float = 0.5,
                    time_decay_floor: float = 0.3,
                    now_iso: str | None = None) -> float:
    if not enabled:
        return base_score
    access_count = int(entry.get("access_count") or 0)
    activity_bonus = min(activity_bonus_cap, access_count * 0.05)
    time_decay = 1.0
    created_at = entry.get("created_at") or entry.get("timestamp") or ""
    if created_at:
        try:
            c = datetime.fromisoformat(str(created_at).replace("Z", "+00:00"))
            now = datetime.fromisoformat(
                (now_iso or datetime.now(timezone.utc).isoformat()).replace("Z", "+00:00")
            )
            days_since = max(0, (now - c).days)
            time_decay = max(time_decay_floor, 1.0 - days_since / 365.0)
        except (ValueError, TypeError):
            pass
    return base_score * (1 + activity_bonus) * time_decay
