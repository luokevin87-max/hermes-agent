import json
from plugins.memory.secondbrain.meta_harness import QualityEvaluator, AutoCleaner


def test_quality_evaluator_empty(tmp_path):
    ev = QualityEvaluator(tmp_path)
    result = ev.evaluate_and_fix()
    assert "overall_score" in result
    assert result["overall_score"] >= 0


def test_quality_evaluator_with_data(tmp_path):
    l2 = tmp_path / "memories" / "l2"
    l2.mkdir(parents=True)
    entries = [
        {"id": "1", "text": "活跃脚本: test.py 一段低价值内容", "timestamp": "2026-07-19T00:00:00+00:00"},
        {"id": "2", "text": "docker 部署 postgresql 的完整流程记录", "timestamp": "2026-07-19T00:00:00+00:00"},
    ]
    (l2 / "history.jsonl").write_text("\n".join(json.dumps(e) for e in entries) + "\n", encoding="utf-8")
    ev = QualityEvaluator(tmp_path)
    result = ev.evaluate_and_fix()
    assert "l2_history" in result
    assert isinstance(result["fixes_applied"], list)


def test_auto_cleaner_archives(tmp_path):
    l2 = tmp_path / "memories" / "l2"
    archive = tmp_path / "memories" / "archive"
    l2.mkdir(parents=True)
    archive.mkdir(parents=True)
    entries = [
        {"id": "1", "text": "活跃脚本: x"},
        {"id": "2", "text": "docker 部署 postgresql 的完整流程记录这是一段较长的有价值内容"},
    ]
    (l2 / "history.jsonl").write_text("\n".join(json.dumps(e) for e in entries) + "\n", encoding="utf-8")
    cleaner = AutoCleaner(tmp_path)
    count = cleaner.clean_low_value()
    assert count >= 1
    assert any(archive.iterdir())
