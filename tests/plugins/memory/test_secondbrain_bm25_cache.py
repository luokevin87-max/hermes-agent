from plugins.memory.secondbrain import SecondBrainMemoryProvider
from plugins.memory.secondbrain.index import SecondBrainIndex
from plugins.memory.secondbrain.store import SecondBrainStore


def test_bm25_prefers_compact_multi_term_match_over_repetition(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    store.append_jsonl(
        "l2/history.jsonl",
        {
            "id": "compact",
            "session_id": "s1",
            "text": "BM25 recall cache improves second brain search.",
            "kind": "turn",
        },
    )
    store.append_jsonl(
        "l2/history.jsonl",
        {
            "id": "repeated",
            "session_id": "s1",
            "text": "recall " * 80,
            "kind": "turn",
        },
    )

    idx = SecondBrainIndex(store)
    idx.rebuild()

    results = idx.search("BM25 recall cache", session_id="s1", limit=2)

    assert results[0]["id"] == "compact"
    assert results[0]["algorithm"] == "bm25"


def test_prefetch_writes_and_reuses_recall_cache(tmp_path):
    provider = SecondBrainMemoryProvider({"recall_top_k": "3"})
    provider.initialize("s1", hermes_home=str(tmp_path), platform="cli")
    provider.sync_turn(
        "Hermes second brain BM25 recall cache should be reused.",
        "Acknowledged.",
        session_id="s1",
    )

    first = provider.prefetch("How does BM25 recall cache work?", session_id="s1")
    second = provider.prefetch("How does BM25 recall cache work?", session_id="s1")

    assert "## Second Brain Context" in first
    assert second == first
    cache = provider._store.read_json("l2/recall_cache.json", {})
    assert cache["entries"]
    traces = provider._store.read_jsonl("traces/recall_trace.jsonl")
    assert traces[-1]["cache"] == "hit"
