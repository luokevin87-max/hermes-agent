from plugins.memory.secondbrain.dehydrate import compress_text, extract_key_sentences


def test_extract_key_sentences():
    text = "第一句话关于docker部署。第二句话讲java编程。第三句话又是docker相关。"
    sentences = extract_key_sentences(text, top_n=2)
    assert len(sentences) <= 2
    assert any("docker" in s.lower() for s in sentences)


def test_compress_short_text():
    result = compress_text("短文本")
    assert result == "短文本"


def test_compress_long_text():
    long = "这是第一句话关于docker部署。" * 20
    result = compress_text(long, threshold=50)
    assert len(result) < len(long)
    assert len(result) > 0
