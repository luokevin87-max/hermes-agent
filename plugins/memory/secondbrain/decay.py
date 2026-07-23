"""M5：衰减引擎 — 时间 + 情感加权，短期/长期分离。

短期(≤3天): time_weight=70%, emotion=30%
长期(>3天): emotion=70%, time=30%
"""
from __future__ import annotations
import math
from datetime import datetime, timezone


def compute_decay_score(entry: dict, *, lambda_: float = 0.01,
                        short_term_days: int = 3,
                        now_iso: str | None = None) -> float:
    importance = float(entry.get("importance") or 0)
    if importance <= 0:
        return 0.0
    activation = int(entry.get("activation_count") or 0)
    activation_factor = activation ** 0.3 if activation > 0 else 1.0
    created = entry.get("created_at") or entry.get("timestamp") or ""
    days = 0
    if created:
        try:
            c = datetime.fromisoformat(str(created).replace("Z", "+00:00"))
            now = datetime.fromisoformat(
                (now_iso or datetime.now(timezone.utc).isoformat()).replace("Z", "+00:00")
            )
            days = max(0, (now - c).days)
        except (ValueError, TypeError):
            pass
    time_decay = math.exp(-lambda_ * days)
    valence = float(entry.get("valence") or 0.5)
    arousal = float(entry.get("arousal") or 0.5)
    emotion_weight = 0.5 + 0.5 * (valence + arousal) / 2
    if days <= short_term_days:
        w_time, w_emotion = 0.7, 0.3
    else:
        w_time, w_emotion = 0.3, 0.7
    score = importance * activation_factor * (w_time * time_decay + w_emotion * emotion_weight)
    return round(min(score, 10.0), 4)
