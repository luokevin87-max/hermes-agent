from plugins.memory.secondbrain.conflict_detection import (
    detect_conflicts, _word_overlap_filter,
)


def test_word_overlap_filter():
    m1 = {"id": "1", "text": "docker 部署 postgresql 数据库配置"}
    m2 = {"id": "2", "text": "docker 部署 postgresql 生产环境"}
    m3 = {"id": "3", "text": "今天天气不错适合出门"}
    pairs = _word_overlap_filter([m1, m2, m3], min_common_words=3)
    assert len(pairs) >= 1
    matched_ids = {p[0]["id"] for p in pairs} | {p[1]["id"] for p in pairs}
    assert "1" in matched_ids and "2" in matched_ids


def test_word_overlap_no_match():
    m1 = {"id": "1", "text": "docker 部署"}
    m2 = {"id": "2", "text": "java 编程"}
    pairs = _word_overlap_filter([m1, m2], min_common_words=3)
    assert pairs == []


def test_detect_conflicts_no_llm():
    memories = [
        {"id": "1", "text": "用户偏好使用 Cursor 写代码", "type": "preference"},
        {"id": "2", "text": "用户偏好使用 VSCode 写代码", "type": "preference"},
        {"id": "3", "text": "今天天气不错", "type": "fact"},
    ]
    conflicts = detect_conflicts(memories, llm_judge=None)
    assert isinstance(conflicts, list)
