"""M6 测试：evidence.py 证据摄入 + 检索 + 引用验证"""
from plugins.memory.secondbrain.evidence import EvidenceStore


def test_ingest_and_search(tmp_path):
    store = EvidenceStore(tmp_path)
    ev_id = store.ingest("url", "https://example.com/doc", tags=["docker"])
    assert ev_id.startswith("ev_")
    results = store.search("docker", limit=3)
    assert len(results) >= 1
    assert results[0]["id"] == ev_id


def test_validate_citation(tmp_path):
    store = EvidenceStore(tmp_path)
    ev_id = store.ingest("api", '{"key": "val"}')
    assert store.validate_citation(ev_id) is True
    assert store.validate_citation("ev_nonexistent") is False


def test_search_empty(tmp_path):
    store = EvidenceStore(tmp_path)
    assert store.search("nonexistent") == []
