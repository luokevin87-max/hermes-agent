"""M6 测试：skill_version.py Skill 版本约束"""
from plugins.memory.secondbrain.skill_version import (
    register_skill, check_stale, list_stale_skills, version_is_compatible,
)


def test_register_and_check_not_stale(tmp_path):
    register_skill("test-skill", "1.2.3", tmp_path)
    assert check_stale("test-skill", hermes_home=tmp_path) is False


def test_check_nonexistent(tmp_path):
    assert check_stale("no-such-skill", hermes_home=tmp_path) is False


def test_list_stale(tmp_path):
    register_skill("old-skill", "0.1.0", tmp_path)
    stale = list_stale_skills(tmp_path, max_age_days=0)
    assert len(stale) >= 1


def test_version_compatible():
    assert version_is_compatible("1.0.0", "1.9.9") is True
    assert version_is_compatible("1.0.0", "2.0.0") is False
