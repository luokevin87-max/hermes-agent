from plugins.memory.secondbrain.skills import SecondBrainSkillTracker
from plugins.memory.secondbrain.store import SecondBrainStore


def test_skill_tracker_records_usage_and_stats(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    tracker = SecondBrainSkillTracker(store)

    tracker.record_skill_usage("second-brain", success=True, duration_s=1.2, session_id="s1")
    tracker.record_skill_usage("second-brain", success=False, duration_s=2.0, session_id="s1")

    rows = store.read_jsonl("skills/skill_log.jsonl")
    stats = store.read_json("skills/skill_stats.json", {})

    assert len(rows) == 2
    assert stats["second-brain"]["usage_count"] == 2
    assert stats["second-brain"]["success_count"] == 1
