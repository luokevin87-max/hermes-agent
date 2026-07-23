from plugins.memory.secondbrain.dream import SecondBrainDream
from plugins.memory.secondbrain.store import SecondBrainStore


def test_dream_report_detects_duplicate_text(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    store.append_jsonl(
        "l2/history.jsonl",
        {"id": "a", "text": "The user likes automatic second brain memory."},
    )
    store.append_jsonl(
        "l2/history.jsonl",
        {"id": "b", "text": "The user likes automatic second brain memory."},
    )

    report = SecondBrainDream(store).run()

    assert report["duplicate_count"] == 1
    assert report["duplicates"][0]["ids"] == ["a", "b"]


def test_dream_generates_core_proposal_for_stable_preference(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    store.append_jsonl(
        "l2/history.jsonl",
        {
            "id": "pref-1",
            "text": "User: I do not want manual CLI operation; I want the agent to trigger memory automatically.",
        },
    )

    report = SecondBrainDream(store).run()

    proposals = list(
        (tmp_path / "memories" / "l3" / "core" / "_proposals").glob("*.md")
    )
    assert report["proposal_count"] == 1
    assert proposals
    assert "trigger memory automatically" in proposals[0].read_text(encoding="utf-8")


def test_dream_generates_wiki_draft_from_outputs(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    output = store.path("l3/outputs/2026-07-06-second-brain-plan.md")
    output.write_text(
        "# Assistant Output\n\n"
        "## Output\n\n"
        "Second brain should use L1 index, L2 automatic memory, and L3 readable knowledge.",
        encoding="utf-8",
    )

    report = SecondBrainDream(store).run()

    drafts = list((tmp_path / "memories" / "l3" / "wiki").glob("draft-*.md"))
    assert report["wiki_draft_count"] == 1
    assert drafts
    assert "Second Brain Draft" in drafts[0].read_text(encoding="utf-8")


def test_dream_report_includes_health_recommendations(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    store.append_jsonl(
        "l2/history.jsonl",
        {
            "id": "missing-index",
            "text": "This turn should be reported as missing from the index.",
        },
    )

    report = SecondBrainDream(store).run()

    assert report["health"]["inconsistency_count"] == 1
    assert report["inconsistency_count"] == 1
    assert report["recommendations"]
