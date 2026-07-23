from plugins.memory.secondbrain.typed_memory import TypedMemoryClassifier, VALID_TYPES


def test_strong_signal_high_confidence():
    c = TypedMemoryClassifier()
    result = c.classify("报错：连接超时，重试失败")
    assert result.confidence >= 0.8
    assert result.needs_llm is False


def test_weak_signal_low_confidence():
    c = TypedMemoryClassifier()
    result = c.classify("不确定是不是代码规范问题")
    assert result.confidence < 0.8


def test_result_type_is_valid():
    c = TypedMemoryClassifier()
    for text in ["用户要求回复用中文", "今天天气不错", "决定使用 PostgreSQL",
                 "用户偏好使用 Cursor", "报错：连接超时"]:
        result = c.classify(text)
        assert result.type in VALID_TYPES
        assert 0.0 <= result.confidence <= 1.0


def test_default_fallback():
    c = TypedMemoryClassifier()
    result = c.classify("hello")
    assert result.type == "fact"
    assert result.confidence <= 0.5
