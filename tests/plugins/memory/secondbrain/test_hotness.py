from datetime import datetime, timedelta, timezone
from plugins.memory.secondbrain.hotness import compute_hotness


def _iso(dt):
    return dt.isoformat()


def test_hotness_new_high_access():
    now = datetime.now(timezone.utc)
    entry = {"access_count": 20, "created_at": _iso(now - timedelta(days=1))}
    h = compute_hotness(entry, base_score=0.5, now_iso=_iso(now))
    assert 0.7 < h < 0.8


def test_hotness_old_low_access():
    now = datetime.now(timezone.utc)
    entry = {"access_count": 1, "created_at": _iso(now - timedelta(days=403))}
    h = compute_hotness(entry, base_score=0.5, now_iso=_iso(now))
    assert h < 0.2


def test_hotness_disabled():
    entry = {"access_count": 100, "created_at": "2020-01-01T00:00:00+00:00"}
    h = compute_hotness(entry, base_score=0.5, enabled=False)
    assert h == 0.5
