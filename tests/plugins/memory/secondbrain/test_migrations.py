import json

from plugins.memory.secondbrain.migrations import migrate_history_jsonl


def test_migrate_adds_missing_fields(tmp_path):
    hermes_home = tmp_path / "hermes"
    l2_dir = hermes_home / "memories" / "l2"
    l2_dir.mkdir(parents=True)
    history = l2_dir / "history.jsonl"
    history.write_text(
        json.dumps({"id": "old1", "kind": "turn", "timestamp": "2026-01-01T00:00:00Z",
                    "session_id": "s1", "text": "legacy 1", "source": "sync_turn"}) + "\n" +
        json.dumps({"id": "old2", "kind": "turn", "timestamp": "2026-01-02T00:00:00Z",
                    "session_id": "s1", "text": "legacy 2", "source": "sync_turn"}) + "\n",
        encoding="utf-8",
    )
    report = migrate_history_jsonl(hermes_home, dry_run=False)
    assert report["migrated"] == 2
    assert report["skipped"] == 0
    lines = history.read_text(encoding="utf-8").strip().splitlines()
    for line in lines:
        row = json.loads(line)
        assert "type" in row and row["type"] == "fact"
        assert "confidence" in row and row["confidence"] == 0.3
        assert "tags" in row and row["tags"] == []
        assert "understanding_stage" in row


def test_migrate_dry_run_does_not_modify(tmp_path):
    hermes_home = tmp_path / "hermes"
    l2_dir = hermes_home / "memories" / "l2"
    l2_dir.mkdir(parents=True)
    history = l2_dir / "history.jsonl"
    original = json.dumps({"id": "old1", "text": "legacy"}) + "\n"
    history.write_text(original, encoding="utf-8")
    report = migrate_history_jsonl(hermes_home, dry_run=True)
    assert report["migrated"] == 1
    assert history.read_text(encoding="utf-8") == original  # 未改动


def test_migrate_idempotent(tmp_path):
    """迁移过的数据再跑一次不应重复修改"""
    hermes_home = tmp_path / "hermes"
    l2_dir = hermes_home / "memories" / "l2"
    l2_dir.mkdir(parents=True)
    history = l2_dir / "history.jsonl"
    history.write_text(
        json.dumps({"id": "old1", "text": "legacy", "type": "fact",
                     "confidence": 0.3, "importance": 5, "tags": [],
                     "understanding_stage": "recall", "uri_tag": "viking://user/memories/general/",
                     "access_count": 0, "hit_count": 0, "miss_count": 0,
                     "subjective": False, "superseded": False, "understanding_faults": []}) + "\n",
        encoding="utf-8",
    )
    report = migrate_history_jsonl(hermes_home, dry_run=False)
    assert report["migrated"] == 0  # 已有字段，跳过
