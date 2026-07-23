import json

from plugins.memory.secondbrain.store import SecondBrainStore


def test_init_creates_layered_memory_tree(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()

    expected = [
        "l1/MEMORY.md",
        "l2/history.jsonl",
        "l2/index.json",
        "l2/dream_report.json",
        "l2/recall_cache.json",
        "l3/raw",
        "l3/wiki",
        "l3/outputs",
        "l3/core",
        "l3/core/_proposals",
        "traces/recall_trace.jsonl",
        "traces/write_trace.jsonl",
        "costs/.gitkeep",
        "skills/.gitkeep",
    ]
    for rel in expected:
        assert (tmp_path / "memories" / rel).exists(), rel


def test_l1_memory_md_is_directory_index_not_body(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()

    text = (tmp_path / "memories" / "l1" / "MEMORY.md").read_text(
        encoding="utf-8"
    )
    assert "# Hermes Second Brain Index" in text
    assert "L1 is a compact directory" in text
    assert "Actual memory content lives in L2 and L3" in text


def test_append_jsonl_writes_one_json_object_per_line(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()

    store.append_jsonl("l2/history.jsonl", {"id": "m1", "text": "hello"})
    store.append_jsonl("l2/history.jsonl", {"id": "m2", "text": "world"})

    lines = (tmp_path / "memories" / "l2" / "history.jsonl").read_text(
        encoding="utf-8"
    ).splitlines()
    assert [json.loads(line)["id"] for line in lines] == ["m1", "m2"]


def test_init_tree_tolerates_concurrent_json_default_creation(tmp_path, monkeypatch):
    store = SecondBrainStore(tmp_path)
    original = store.atomic_write_json
    raced = []

    def racing_write(rel, data):
        if rel == "l2/index.json" and not raced:
            raced.append(rel)
            p = store.path(rel)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(data), encoding="utf-8")
            raise PermissionError("simulated concurrent initializer")
        original(rel, data)

    monkeypatch.setattr(store, "atomic_write_json", racing_write)

    store.init_tree()

    assert store.path("l2/index.json").exists()
