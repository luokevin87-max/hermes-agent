from plugins.memory.secondbrain.llm_classifier import (
    build_classification_prompt, parse_classification_response,
)

VALID_TYPES = {"instruction", "fact", "decision", "goal", "commitment",
               "preference", "relationship", "context", "event",
               "learning", "observation", "artifact", "error"}


def test_build_prompt_includes_pending_fields():
    batch = [
        {"id": "m1", "text": "用户偏好使用Cursor", "current_type": "instruction",
         "pending_fields": ["type"]},
        {"id": "m2", "text": "不确定是不是因为代码规范", "current_type": "fact",
         "pending_fields": ["understanding_stage", "understanding_faults"]},
    ]
    prompt = build_classification_prompt(batch)
    assert "m1" in prompt
    assert "type" in prompt
    assert "understanding_stage" in prompt


def test_parse_response_valid():
    response = '''{"results": [{"id": "m1", "type": "preference", "confidence": 0.9},
                                {"id": "m2", "understanding_stage": "exposure", "confidence": 0.85}]}'''
    parsed = parse_classification_response(response)
    assert len(parsed["results"]) == 2
    assert parsed["results"][0]["id"] == "m1"
    assert parsed["results"][0]["type"] in VALID_TYPES


def test_parse_response_invalid_json():
    parsed = parse_classification_response("not json")
    assert parsed["results"] == []
