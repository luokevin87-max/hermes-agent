"""M5：Meta-Harness 自进化引擎。

四引擎：QualityEvaluator(质量评估) + AutoCleaner(低价值清理) +
AutoTuner(阈值自适应) + StructureOptimizer(结构优化)。
规则引擎做候选压缩，偏差<10%不调参。
"""
from __future__ import annotations
import json
import re
from pathlib import Path
from datetime import datetime, timezone

LOW_VALUE_PATTERNS = [
    (r"活跃脚本:", "记录脚本名"),
    (r"最近完成:", "时效性强"),
    (r"已配置", "一次性配置"),
]
LOW_VALUE_MAX_LEN = 80


class QualityEvaluator:
    def __init__(self, hermes_home, *, auto_fix_threshold: int = 85):
        self.home = Path(hermes_home)
        self.auto_fix_threshold = auto_fix_threshold

    def evaluate_and_fix(self) -> dict:
        l2_file = self.home / "memories" / "l2" / "history.jsonl"
        rows = []
        if l2_file.exists():
            rows = [json.loads(l) for l in l2_file.read_text(encoding="utf-8").splitlines() if l.strip()]
        total = len(rows)
        low_value = sum(1 for r in rows if any(re.search(p, str(r.get("text", "")))
                        for p, _ in LOW_VALUE_PATTERNS) and len(str(r.get("text", ""))) < LOW_VALUE_MAX_LEN)
        prefixes = [str(r.get("text", ""))[:20] for r in rows]
        duplicates = sum(1 for p in set(prefixes) if prefixes.count(p) > 1)
        too_short = sum(1 for r in rows if len(str(r.get("text", ""))) < 20)
        l2_score = self._calc_score(total, low_value, duplicates, too_short)
        fixes = []
        if l2_score < self.auto_fix_threshold:
            cleaned = AutoCleaner(self.home).clean_low_value()
            if cleaned > 0:
                fixes.append(f"L2 auto-clean: {cleaned} low-value items archived")
        tune = AutoTuner(self.home).suggest_and_apply()
        if tune.get("applied"):
            fixes.append(f"dehydrate threshold: {tune['old']} -> {tune['new']}")
        merge = StructureOptimizer(self.home).auto_merge()
        if merge.get("merged", 0) > 0:
            fixes.append(f"similar items merged: {merge['merged']} groups")
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "l2_history": {"total": total, "quality_score": l2_score},
            "overall_score": l2_score,
            "fixes_applied": fixes,
        }

    @staticmethod
    def _calc_score(total, low, dupes, short):
        if total == 0:
            return 0
        s = 100.0 - min(30, (low / total) * 50) - min(20, (dupes / total) * 30) - min(20, (short / total) * 40)
        return max(0, round(s, 1))


class AutoCleaner:
    def __init__(self, hermes_home):
        self.home = Path(hermes_home)

    def clean_low_value(self) -> int:
        l2_file = self.home / "memories" / "l2" / "history.jsonl"
        if not l2_file.exists():
            return 0
        lines = [l for l in l2_file.read_text(encoding="utf-8").splitlines() if l.strip()]
        keep, archive_lines = [], []
        for line in lines:
            try:
                obj = json.loads(line)
                text = str(obj.get("text", ""))
                is_low = any(re.search(p, text) for p, _ in LOW_VALUE_PATTERNS) and len(text) < LOW_VALUE_MAX_LEN
                (archive_lines if is_low else keep).append(line)
            except json.JSONDecodeError:
                keep.append(line)
        if archive_lines:
            a_dir = self.home / "memories" / "archive"
            a_dir.mkdir(parents=True, exist_ok=True)
            ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            (a_dir / f"l2_archive_{ts}.jsonl").write_text("\n".join(archive_lines) + "\n", encoding="utf-8")
            l2_file.write_text("\n".join(keep) + "\n", encoding="utf-8")
        return len(archive_lines)


class AutoTuner:
    def __init__(self, hermes_home, *, current_threshold: int = 200, min_delta_pct: int = 10):
        self.home = Path(hermes_home)
        self.current_threshold = current_threshold
        self.min_delta_pct = min_delta_pct

    def suggest_and_apply(self) -> dict:
        l2_file = self.home / "memories" / "l2" / "history.jsonl"
        if not l2_file.exists():
            return {"applied": False}
        lines = [l for l in l2_file.read_text(encoding="utf-8").splitlines() if l.strip()]
        lengths = []
        for l in lines:
            try:
                lengths.append(len(str(json.loads(l).get("text", ""))))
            except json.JSONDecodeError:
                pass
        if not lengths:
            return {"applied": False}
        median = sorted(lengths)[len(lengths) // 2]
        new_threshold = int(median * 1.1)
        if abs(new_threshold - self.current_threshold) / max(self.current_threshold, 1) < self.min_delta_pct / 100:
            return {"applied": False}
        return {"applied": True, "old": self.current_threshold, "new": new_threshold}


class StructureOptimizer:
    def __init__(self, hermes_home):
        self.home = Path(hermes_home)

    def auto_merge(self) -> dict:
        l2_file = self.home / "memories" / "l2" / "history.jsonl"
        if not l2_file.exists():
            return {"merged": 0}
        lines = [l for l in l2_file.read_text(encoding="utf-8").splitlines() if l.strip()]
        entries = []
        for l in lines:
            try:
                entries.append(json.loads(l))
            except json.JSONDecodeError:
                entries.append({"text": l})
        merged = 0
        keep = []
        prefix_map = {}
        for e in entries:
            text = str(e.get("text", ""))
            cat = str(e.get("category") or e.get("type") or "unknown")
            key = f"{cat}:{text[:20]}"
            if key in prefix_map:
                prev = prefix_map[key]
                prev["text"] = str(prev.get("text", "")) + "；" + text
                merged += 1
                continue
            prefix_map[key] = e
            keep.append(e)
        if merged > 0:
            backup = l2_file.with_suffix(".jsonl.bak")
            l2_file.rename(backup)
            l2_file.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in keep) + "\n", encoding="utf-8")
        return {"merged": merged, "remaining": len(keep)}
