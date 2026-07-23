"""M6 测试：cron_state.py Cron 状态回写"""
from plugins.memory.secondbrain.cron_state import (
    save_cron_output, load_cron_context, resolve_context_from,
)


def test_save_and_load(tmp_path):
    save_cron_output("job_a", "output data", tmp_path)
    ctx = load_cron_context("job_a", tmp_path)
    assert ctx is not None
    assert ctx["job_id"] == "job_a"
    assert ctx["output"] == "output data"


def test_load_nonexistent(tmp_path):
    assert load_cron_context("nonexistent", tmp_path) is None


def test_resolve_context_from(tmp_path):
    save_cron_output("job_a", "a output", tmp_path)
    save_cron_output("job_b", "b output", tmp_path)
    ctx = resolve_context_from("job_a.job_b", tmp_path)
    assert ctx is not None
    assert "job_a" in ctx
    assert "job_b" in ctx


def test_resolve_empty(tmp_path):
    assert resolve_context_from("", tmp_path) is None
