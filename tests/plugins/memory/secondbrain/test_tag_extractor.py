from plugins.memory.secondbrain.tag_extractor import extract_auto_tags


def test_extract_tech_terms():
    known, unknown = extract_auto_tags("用 PostgreSQL 存数据，Docker 部署")
    assert "postgresql" in known or "docker" in known


def test_blacklist_filter():
    known, _ = extract_auto_tags("the system is running on linux")
    assert "the" not in known
    assert "is" not in known


def test_extract_empty():
    known, unknown = extract_auto_tags("")
    assert known == []
    assert unknown == []


def test_extract_person_names():
    known, _ = extract_auto_tags("张三说要用 black 格式化")
    assert "张三" in known or "黑" in known or "black" in known
