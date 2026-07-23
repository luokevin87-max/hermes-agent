from datetime import datetime, timedelta, timezone
from plugins.memory.secondbrain.decay import compute_decay_score


def _iso(dt):
    return dt.isoformat()


def test_decay_short_term():
    now = datetime.now(timezone.utc)
    entry = {"importance": 7, "activation_count": 1,
             "created_at": _iso(now - timedelta(days=1)),
             "valid_until": _iso(now + timedelta(days=90)),
             "valence": 0.5, "arousal": 0.5}
    score = compute_decay_score(entry, now_iso=_iso(now))
    assert 0 < score <= 10


def test_decay_long_term():
    now = datetime.now(timezone.utc)
    entry = {"importance": 7, "activation_count": 1,
             "created_at": _iso(now - timedelta(days=100)),
             "valid_until": _iso(now + timedelta(days=265)),
             "valence": 0.9, "arousal": 0.8}
    score = compute_decay_score(entry, now_iso=_iso(now))
    assert 0 < score <= 10


def test_decay_zero_importance():
    entry = {"importance": 0, "activation_count": 0}
    assert compute_decay_score(entry) == 0
