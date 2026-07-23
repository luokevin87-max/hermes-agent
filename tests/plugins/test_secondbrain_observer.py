from plugins.secondbrain_observer import on_api_request_error, on_post_api_request


def test_observer_post_api_request_writes_trace(tmp_path, monkeypatch):
    monkeypatch.setattr("plugins.secondbrain_observer.get_hermes_home", lambda: tmp_path)
    monkeypatch.setattr(
        "plugins.secondbrain_observer._secondbrain_enabled",
        lambda: True,
    )

    on_post_api_request(
        session_id="s1",
        api_request_id="api-1",
        model="gpt-test",
        provider="test-provider",
        api_duration=0.5,
        usage={"total_tokens": 10, "prompt_tokens": 6, "completion_tokens": 4},
        response={"ok": True},
    )

    from plugins.memory.secondbrain.store import SecondBrainStore
    from plugins.memory.secondbrain.costs import SecondBrainCostStore
    from plugins.memory.secondbrain.trace import SecondBrainTraceStore

    store = SecondBrainStore(tmp_path)
    rows = SecondBrainTraceStore(store).list_recent(limit=1)
    assert rows[0]["api_request_id"] == "api-1"
    costs = SecondBrainCostStore(store).summary_by_model()
    assert costs[0]["total_tokens"] == 10


def test_observer_api_request_error_writes_trace(tmp_path, monkeypatch):
    monkeypatch.setattr("plugins.secondbrain_observer.get_hermes_home", lambda: tmp_path)
    monkeypatch.setattr(
        "plugins.secondbrain_observer._secondbrain_enabled",
        lambda: True,
    )

    on_api_request_error(
        session_id="s1",
        api_request_id="api-2",
        model="gpt-test",
        provider="test-provider",
        api_duration=0.25,
        error={"type": "TimeoutError", "message": "request timed out"},
    )

    from plugins.memory.secondbrain.store import SecondBrainStore
    from plugins.memory.secondbrain.trace import SecondBrainTraceStore

    rows = SecondBrainTraceStore(SecondBrainStore(tmp_path)).list_recent(limit=1)
    assert rows[0]["api_request_id"] == "api-2"
    assert rows[0]["status"] == "error"
    assert rows[0]["error_type"] == "TimeoutError"
