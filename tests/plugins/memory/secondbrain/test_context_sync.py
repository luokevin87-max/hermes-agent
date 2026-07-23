"""M6 测试：context_sync.py 多通道消息聚合去重"""
from plugins.memory.secondbrain.context_sync import aggregate_timeline, deduplicate_by_content


def test_aggregate_dedup_by_id():
    messages = [
        {"message_id": "1", "platform": "telegram", "timestamp": "2026-07-19T10:00:00"},
        {"message_id": "1", "platform": "discord", "timestamp": "2026-07-19T10:01:00"},
        {"message_id": "2", "platform": "telegram", "timestamp": "2026-07-19T09:00:00"},
    ]
    result = aggregate_timeline(messages)
    assert len(result) == 2
    assert result[0]["message_id"] == "2"  # 时间更早的排前面


def test_aggregate_limit():
    messages = [{"message_id": str(i), "timestamp": f"2026-07-19T{i:02d}:00:00"} for i in range(25)]
    result = aggregate_timeline(messages, limit=10)
    assert len(result) == 10


def test_deduplicate_by_content():
    messages = [
        {"content": "hello world"},
        {"content": "hello world"},
        {"content": "different"},
    ]
    result = deduplicate_by_content(messages)
    assert len(result) == 2
