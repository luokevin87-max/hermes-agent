from plugins.memory.secondbrain.understanding import detect_faults, classify_understanding

VALID_STAGES = {"exposure", "recall", "explanation", "application", "migration"}


def test_detect_terminology_masking_rule():
    faults = detect_faults("Transformer 的注意力机制通过 Embedding 和 RAG 实现")
    assert any(f["fault_type"] == "terminology_masking" for f in faults)


def test_classify_stage_needs_llm():
    result = classify_understanding("不确定是不是因为代码规范问题")
    assert result["stage"] in VALID_STAGES
    assert result["needs_llm"] is True
    assert result["confidence"] < 0.8


def test_classify_defaults():
    result = classify_understanding("任何文本")
    assert result["stage"] == "recall"
    assert result["confidence"] <= 0.5


def test_no_fault_for_simple_text():
    faults = [f for f in detect_faults("用户说不用表格") if f["fault_type"] != "__pending_llm__"]
    assert faults == []
