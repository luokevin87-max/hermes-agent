from types import SimpleNamespace

from plugins.memory.secondbrain.cli import cmd_brain
from plugins.memory.secondbrain.costs import SecondBrainCostStore
from plugins.memory.secondbrain.skills import SecondBrainSkillTracker
from plugins.memory.secondbrain.store import SecondBrainStore
from plugins.memory.secondbrain.trace import SecondBrainTraceStore


def test_brain_costs_prints_summary(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("plugins.memory.secondbrain.cli.get_hermes_home", lambda: tmp_path)
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    SecondBrainCostStore(store).record_usage(
        session_id="s1",
        model="gpt-test",
        provider="test-provider",
        duration_s=1.0,
        usage={"total_tokens": 12},
    )

    cmd_brain(SimpleNamespace(brain_command="costs"))

    out = capsys.readouterr().out
    assert "gpt-test" in out
    assert "12" in out


def test_brain_cache_prints_status(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("plugins.memory.secondbrain.cli.get_hermes_home", lambda: tmp_path)
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    store.atomic_write_json(
        "l2/recall_cache.json",
        {"version": 1, "entries": {"abc": {"text": "cached context"}}},
    )

    cmd_brain(SimpleNamespace(brain_command="cache"))

    out = capsys.readouterr().out
    assert "Recall cache entries: 1" in out


def test_brain_trace_prints_recent_events(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("plugins.memory.secondbrain.cli.get_hermes_home", lambda: tmp_path)
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    SecondBrainTraceStore(store).record_api_event(
        event_type="api_success",
        session_id="s1",
        api_request_id="api-1",
        model="gpt-test",
        provider="test-provider",
        duration_s=0.5,
        status="success",
        usage={"total_tokens": 12},
    )

    cmd_brain(SimpleNamespace(brain_command="trace"))

    out = capsys.readouterr().out
    assert "api-1" in out
    assert "gpt-test" in out
    assert "12" in out


def test_brain_skills_prints_summary(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("plugins.memory.secondbrain.cli.get_hermes_home", lambda: tmp_path)
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    SecondBrainSkillTracker(store).record_skill_usage(
        "second-brain",
        success=True,
        session_id="s1",
    )

    cmd_brain(SimpleNamespace(brain_command="skills"))

    out = capsys.readouterr().out
    assert "second-brain" in out
    assert "1" in out


def test_brain_cron_install_creates_expected_jobs(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("plugins.memory.secondbrain.cli.get_hermes_home", lambda: tmp_path)
    created = []

    def fake_create_job(**kwargs):
        created.append(kwargs)
        return {"id": f"job-{len(created)}", **kwargs}

    monkeypatch.setattr("plugins.memory.secondbrain.cli.create_job", fake_create_job)

    cmd_brain(SimpleNamespace(brain_command="cron", cron_action="install"))

    names = {job["name"] for job in created}
    assert names == {
        "secondbrain-dream",
        "secondbrain-index-rebuild",
        "secondbrain-cost-report",
    }
    assert "Installed 3 second-brain cron jobs" in capsys.readouterr().out
