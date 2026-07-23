from plugins.memory.secondbrain.daily_summary import generate_daily_summary


def test_generate_daily_summary_no_llm():
    memories = [
        {"text": "docker 部署测试", "timestamp": "2026-07-19T10:00:00+00:00"},
        {"text": "python 代码 review", "timestamp": "2026-07-19T11:00:00+00:00"},
    ]
    summary = generate_daily_summary("2026-07-19", memories, llm_summarize=None)
    assert isinstance(summary, str)
    assert len(summary) > 0


def test_generate_daily_summary_empty():
    summary = generate_daily_summary("2026-07-19", [], llm_summarize=None)
    assert summary == ""
