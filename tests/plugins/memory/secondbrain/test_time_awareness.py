from datetime import datetime, timedelta, timezone
from plugins.memory.secondbrain.time_awareness import (
    extract_valid_until, default_valid_until, is_expired, decay_factor,
)


def test_extract_explicit_date():
    v = extract_valid_until("这个偏好有效期：2026-12-31")
    assert v is not None
    assert v.startswith("2026-12-31")


def test_extract_none():
    assert extract_valid_until("普通记忆没有日期") is None


def test_default_valid_until_l2():
    v = default_valid_until("l2", days=90)
    assert v is not None


def test_is_expired_past():
    past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    assert is_expired(past) is True


def test_is_expired_future():
    future = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
    assert is_expired(future) is False


def test_is_expired_none():
    assert is_expired(None) is False


def test_decay_factor_full_life():
    now = datetime.now(timezone.utc)
    created = now.isoformat()
    valid = (now + timedelta(days=90)).isoformat()
    f = decay_factor(created, valid, now_iso=now.isoformat())
    assert 0.95 <= f <= 1.0


def test_decay_factor_near_expiry():
    now = datetime.now(timezone.utc)
    created = (now - timedelta(days=89)).isoformat()
    valid = (now + timedelta(days=1)).isoformat()
    f = decay_factor(created, valid, now_iso=now.isoformat())
    assert f < 0.05
