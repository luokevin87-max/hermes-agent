from plugins.memory.secondbrain.store import SecondBrainStore
from plugins.memory.secondbrain.costs import SecondBrainCostStore
from plugins.memory.secondbrain.trace import SecondBrainTraceStore


def test_trace_store_records_api_success(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    trace = SecondBrainTraceStore(store)

    trace.record_api_event(
        event_type="api_success",
        session_id="s1",
        api_request_id="turn-1:api:1",
        model="gpt-test",
        provider="test-provider",
        duration_s=1.25,
        status="success",
        usage={"total_tokens": 42, "prompt_tokens": 20, "completion_tokens": 22},
    )

    rows = trace.list_recent(limit=5)
    assert rows[0]["api_request_id"] == "turn-1:api:1"
    assert rows[0]["total_tokens"] == 42
    assert rows[0]["status"] == "success"


def test_trace_store_records_api_error(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    trace = SecondBrainTraceStore(store)

    trace.record_api_event(
        event_type="api_error",
        session_id="s1",
        api_request_id="turn-1:api:2",
        model="gpt-test",
        provider="test-provider",
        duration_s=0.75,
        status="error",
        error_type="RateLimitError",
        error_message="bucket exhausted",
    )

    rows = trace.list_recent(limit=5)
    assert rows[0]["api_request_id"] == "turn-1:api:2"
    assert rows[0]["status"] == "error"
    assert rows[0]["error_type"] == "RateLimitError"


def test_cost_store_aggregates_by_model(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    costs = SecondBrainCostStore(store)

    costs.record_usage(
        session_id="s1",
        model="gpt-test",
        provider="test-provider",
        duration_s=2.0,
        usage={"prompt_tokens": 10, "completion_tokens": 15, "total_tokens": 25},
    )
    costs.record_usage(
        session_id="s2",
        model="gpt-test",
        provider="test-provider",
        duration_s=3.0,
        usage={"prompt_tokens": 5, "completion_tokens": 10, "total_tokens": 15},
    )

    summary = costs.summary_by_model()

    assert summary[0]["model"] == "gpt-test"
    assert summary[0]["total_tokens"] == 40
    assert summary[0]["call_count"] == 2
