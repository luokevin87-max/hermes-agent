"""M6 测试：emotion_bucket.py 情绪记忆桶 CRUD"""
from plugins.memory.secondbrain.emotion_bucket import EmotionBucket


def test_create_and_get(tmp_path):
    bucket = EmotionBucket(tmp_path)
    bid = bucket.create("test", "content here")
    assert bid.startswith("eb_")
    got = bucket.get(bid)
    assert got is not None
    assert got["name"] == "test"
    assert got["valence"] == 0.5
    assert got["archived"] is False


def test_update(tmp_path):
    bucket = EmotionBucket(tmp_path)
    bid = bucket.create("test", "content")
    assert bucket.update(bid, valence=0.9, arousal=0.7)
    got = bucket.get(bid)
    assert got["valence"] == 0.9


def test_archive(tmp_path):
    bucket = EmotionBucket(tmp_path)
    bid = bucket.create("test", "content")
    assert bucket.archive(bid)
    got = bucket.get(bid)
    assert got["archived"] is True


def test_search(tmp_path):
    bucket = EmotionBucket(tmp_path)
    bucket.create("docker", "deploy postgresql")
    bucket.create("python", "write script")
    results = bucket.search("docker")
    assert len(results) >= 1


def test_get_nonexistent(tmp_path):
    bucket = EmotionBucket(tmp_path)
    assert bucket.get("eb_nonexistent") is None
