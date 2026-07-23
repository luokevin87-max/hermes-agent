from plugins.memory.secondbrain.index import SecondBrainIndex
from plugins.memory.secondbrain.store import SecondBrainStore


def test_rebuild_indexes_l2_history_and_l3_markdown(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    store.append_jsonl(
        "l2/history.jsonl",
        {
            "id": "turn-1",
            "text": "The user prefers an automatic second brain and does not want manual CLI upkeep.",
            "kind": "turn",
        },
    )
    wiki = store.path("l3/wiki/second-brain.md")
    wiki.write_text("# Second Brain\n\nKarpathy-style LLM wiki.", encoding="utf-8")

    idx = SecondBrainIndex(store)
    summary = idx.rebuild()

    assert summary["items"] == 2
    data = store.read_json("l2/index.json", {})
    assert {item["source"] for item in data["items"]} == {"l2", "l3"}


def test_rebuild_preserves_l2_session_id(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    store.append_jsonl(
        "l2/history.jsonl",
        {
            "id": "turn-1",
            "session_id": "sess-a",
            "text": "Hermes second brain current session memory.",
            "kind": "turn",
        },
    )

    SecondBrainIndex(store).rebuild()

    data = store.read_json("l2/index.json", {})
    assert data["items"][0]["session_id"] == "sess-a"


def test_search_prefers_matching_entries(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    store.append_jsonl(
        "l2/history.jsonl",
        {
            "id": "m1",
            "text": "Hermes second brain needs raw wiki outputs core layers.",
            "kind": "memory",
        },
    )
    store.append_jsonl(
        "l2/history.jsonl",
        {
            "id": "m2",
            "text": "A completely unrelated dinner note.",
            "kind": "memory",
        },
    )
    idx = SecondBrainIndex(store)
    idx.rebuild()

    results = idx.search("wiki core second brain", limit=2)

    assert results[0]["id"] == "m1"
    assert results[0]["score"] > 0
    assert "reason" in results[0]


def test_search_scopes_l2_results_to_current_session_first(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    store.append_jsonl(
        "l2/history.jsonl",
        {
            "id": "current",
            "session_id": "sess-a",
            "text": "Hermes second brain wiki core alpha current session.",
            "kind": "turn",
        },
    )
    store.append_jsonl(
        "l2/history.jsonl",
        {
            "id": "other",
            "session_id": "sess-b",
            "text": "Hermes second brain wiki core wiki core beta other session.",
            "kind": "turn",
        },
    )
    idx = SecondBrainIndex(store)
    idx.rebuild()

    results = idx.search("wiki core second brain", session_id="sess-a", limit=3)

    assert [row["id"] for row in results] == ["current"]
    assert results[0]["session_id"] == "sess-a"


def test_search_falls_back_to_other_l2_sessions_when_scoped_search_is_empty(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    store.append_jsonl(
        "l2/history.jsonl",
        {
            "id": "other",
            "session_id": "sess-b",
            "text": "Hermes second brain beta fallback memory.",
            "kind": "turn",
        },
    )
    idx = SecondBrainIndex(store)
    idx.rebuild()

    results = idx.search("beta fallback memory", session_id="sess-a", limit=2)

    assert results[0]["id"] == "other"
    assert results[0]["session_id"] == "sess-b"
