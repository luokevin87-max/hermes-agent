from plugins.memory.secondbrain.feedback import (
    ConfidenceStateMachine, extract_citations,
)


def test_csm_hit_increases_confidence():
    csm = ConfidenceStateMachine()
    mem = {"confidence": 0.3, "hit_count": 0, "miss_count": 0}
    csm.transition(mem, "hit")
    assert mem["confidence"] == 0.35
    assert mem["hit_count"] == 1


def test_csm_miss_no_decay_first():
    csm = ConfidenceStateMachine()
    mem = {"confidence": 0.5, "hit_count": 3, "miss_count": 0}
    csm.transition(mem, "miss")
    assert mem["miss_count"] == 1
    assert mem["confidence"] == 0.5  # 首次不衰减


def test_csm_miss_3_times_decays():
    csm = ConfidenceStateMachine()
    mem = {"confidence": 0.5, "hit_count": 3, "miss_count": 2}
    csm.transition(mem, "miss")
    assert mem["miss_count"] == 3
    assert mem["confidence"] == 0.4


def test_extract_citations_direct():
    memories = [{"id": "m1", "text": "用户偏好使用 Cursor 写代码"}]
    cited = extract_citations("根据用户偏好使用 Cursor 的记录...", memories)
    assert "m1" in cited
