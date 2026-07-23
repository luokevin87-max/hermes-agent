from plugins.memory.secondbrain.uri_classifier import classify_uri_tag


def test_type_mapped_high_confidence():
    uri, conf, needs_llm = classify_uri_tag("preference", "任何内容")
    assert uri == "viking://user/memories/preferences/"
    assert conf == 1.0
    assert needs_llm is False


def test_keyword_only_needs_llm():
    uri, conf, needs_llm = classify_uri_tag("fact", "上次说的那个项目")
    assert isinstance(uri, str)
    assert conf < 0.8 or needs_llm is True


def test_default_fallback():
    uri, conf, needs_llm = classify_uri_tag("fact", "hello world")
    assert uri == "viking://user/memories/general/"
    assert needs_llm is True
