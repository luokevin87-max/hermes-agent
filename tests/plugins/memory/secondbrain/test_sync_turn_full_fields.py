"""M1.3 集成测试：sync_turn 写入完整 MemoryEntry 字段 + store archive 目录"""
import json

from plugins.memory.secondbrain import SecondBrainMemoryProvider


def test_init_tree_creates_archive_dir(tmp_path):
    provider = SecondBrainMemoryProvider({"auto_capture": "true"})
    provider.initialize("s1", hermes_home=str(tmp_path / "hermes"), platform="cli")
    assert (tmp_path / "hermes" / "memories" / "archive").is_dir()


def test_sync_turn_writes_full_metadata(tmp_path):
    provider = SecondBrainMemoryProvider({"auto_capture": "true"})
    provider.initialize("s1", hermes_home=str(tmp_path / "hermes"), platform="cli")
    provider.sync_turn("hello world this is a test message", "hi there response back")
    history = tmp_path / "hermes" / "memories" / "l2" / "history.jsonl"
    row = json.loads(history.read_text(encoding="utf-8").strip().splitlines()[0])
    # M1 要求：sync_turn 写入的 row 必须包含所有 MemoryEntry 字段
    assert "type" in row
    assert row["type"] == "fact"
    assert "confidence" in row
    assert "tags" in row and row["tags"] == []
    assert "understanding_stage" in row
    assert "access_count" in row
    assert "subjective" in row
    assert "uri_tag" in row
