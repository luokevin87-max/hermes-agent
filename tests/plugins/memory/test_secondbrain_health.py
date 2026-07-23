from datetime import datetime, timedelta, timezone

from plugins.memory.secondbrain.health import SecondBrainHealth
from plugins.memory.secondbrain.store import SecondBrainStore


def _iso(days_ago: int) -> str:
    dt = datetime.now(timezone.utc) - timedelta(days=days_ago)
    return dt.replace(microsecond=0).isoformat()


def test_health_reports_stale_l2_memories(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    store.append_jsonl(
        "l2/history.jsonl",
        {
            "id": "old",
            "timestamp": _iso(45),
            "session_id": "s1",
            "text": "Old deployment note that may be stale.",
            "kind": "turn",
        },
    )

    report = SecondBrainHealth(store).run(stale_days=30)

    assert report["stale_count"] == 1
    assert report["stale"][0]["id"] == "old"
    assert report["recommendations"]


def test_health_reports_index_missing_history_item(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    store.append_jsonl(
        "l2/history.jsonl",
        {
            "id": "turn-1",
            "timestamp": _iso(0),
            "session_id": "s1",
            "text": "This item exists only in history.",
            "kind": "turn",
        },
    )
    store.atomic_write_json("l2/index.json", {"version": 1, "items": []})

    report = SecondBrainHealth(store).run(stale_days=30)

    assert report["inconsistency_count"] == 1
    assert report["inconsistencies"][0]["id"] == "turn-1"
