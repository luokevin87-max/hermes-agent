"""M6 测试：intent_analyzer.py 意图分析"""
from plugins.memory.secondbrain.intent_analyzer import analyze_intent, INTENT_TYPES


def test_preference_update():
    result = analyze_intent("以后用 black 格式化代码")
    assert result["intent"] in INTENT_TYPES
    assert len(result["queries"]) >= 1
    assert "dir" in result["queries"][0]


def test_event_recall():
    result = analyze_intent("上次那个项目发生了什么")
    assert result["intent"] in INTENT_TYPES


def test_general_chat():
    result = analyze_intent("hello")
    assert result["intent"] in INTENT_TYPES


def test_empty_query():
    result = analyze_intent("")
    assert result["intent"] == "general_chat"
