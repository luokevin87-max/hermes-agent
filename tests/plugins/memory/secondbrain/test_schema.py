import json

from plugins.memory.secondbrain.schema import MemoryEntry, DEFAULT_CONFIDENCE


def test_memory_entry_defaults():
    entry = MemoryEntry(id="l2_001", text="hello", session_id="s1")
    assert entry.id == "l2_001"
    assert entry.text == "hello"
    assert entry.session_id == "s1"
    assert entry.type == "fact"                      # 默认类型
    assert entry.confidence == DEFAULT_CONFIDENCE    # 0.3
    assert entry.importance == 5                     # 1-10 中位
    assert entry.valid_until is None                 # 永久
    assert entry.tags == []
    assert entry.access_count == 0
    assert entry.hit_count == 0
    assert entry.miss_count == 0
    assert entry.understanding_stage == "recall"
    assert entry.understanding_faults == []
    assert entry.subjective is False
    assert entry.superseded is False
    assert entry.uri_tag == "viking://user/memories/general/"


def test_memory_entry_to_row_roundtrip():
    entry = MemoryEntry(id="l2_001", text="hello", session_id="s1", type="preference")
    row = entry.to_row()
    restored = MemoryEntry.from_row(row)
    assert restored.id == entry.id
    assert restored.type == "preference"
    assert restored.text == entry.text


def test_memory_entry_from_legacy_row_missing_fields():
    """历史数据缺新字段时不报错，走默认值"""
    legacy = {"id": "old_001", "kind": "turn", "timestamp": "2026-01-01T00:00:00Z",
              "session_id": "s1", "text": "legacy", "source": "sync_turn"}
    entry = MemoryEntry.from_row(legacy)
    assert entry.id == "old_001"
    assert entry.type == "fact"
    assert entry.confidence == DEFAULT_CONFIDENCE
