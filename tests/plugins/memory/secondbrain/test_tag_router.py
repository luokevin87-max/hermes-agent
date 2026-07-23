from plugins.memory.secondbrain.tag_router import extract_query_tags, filter_by_tags


def test_extract_query_tags():
    tags = extract_query_tags("用 docker 部署 postgresql")
    assert "docker" in tags
    assert "postgresql" in tags


def test_filter_by_tags_match():
    items = [
        {"id": "1", "tags": ["docker", "python"]},
        {"id": "2", "tags": ["java"]},
        {"id": "3", "tags": []},
    ]
    filtered = filter_by_tags(items, ["docker"], min_match=1)
    assert filtered is not None
    assert len(filtered) == 1
    assert filtered[0]["id"] == "1"


def test_filter_by_tags_fallback_none():
    items = [{"id": "1", "tags": ["java"]}]
    filtered = filter_by_tags(items, ["docker"], min_match=1)
    assert filtered is None


def test_filter_no_query_tags_returns_all():
    items = [{"id": "1", "tags": []}, {"id": "2", "tags": ["x"]}]
    filtered = filter_by_tags(items, [], min_match=1)
    assert filtered == items
