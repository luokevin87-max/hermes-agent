"""B 类：13 型 Typed Memory 分类。

强信号词（"报错""决定""偏好"）→ 置信度≥0.8 → 直接采用。
弱信号/混合语境 → 置信度<0.8 → needs_llm=True 进 LLM 队列兜底。
"""
from __future__ import annotations
import re
from dataclasses import dataclass

VALID_TYPES = {
    "instruction", "fact", "decision", "goal", "commitment",
    "preference", "relationship", "context", "event",
    "learning", "observation", "artifact", "error",
}


@dataclass
class ClassificationResult:
    type: str
    confidence: float
    scores: dict[str, int]
    needs_llm: bool


class TypedMemoryClassifier:
    """B 类混合分类器：强信号规则直达，弱信号标记 needs_llm。"""

    TYPES = sorted(VALID_TYPES)

    STRONG_SIGNALS = {
        "error": ["报错", "错误", "异常", "崩溃", "bug", "超时"],
        "decision": ["决定"],
        "preference": ["偏好", "习惯"],
        "goal": ["目标"],
        "commitment": ["承诺"],
        "learning": ["学到", "学会了"],
    }

    RULES: dict[str, dict] = {
        "instruction": {"keywords": [("要求", 2), ("不要", 3), ("必须", 3), ("禁止", 4)],
                        "patterns": [r"用户要求", r"必须.{0,10}之前"]},
        "preference":  {"keywords": [("喜欢", 3), ("不喜欢", 3), ("倾向", 2)],
                        "patterns": [r"用户偏好", r"不喜欢用"]},
        "decision":    {"keywords": [("选择", 2), ("选了", 2), ("采用", 2)],
                        "patterns": [r"决定使用"]},
        "goal":        {"keywords": [("计划", 2), ("打算", 2)]},
        "commitment":  {"keywords": [("答应", 2), ("保证", 2)]},
        "relationship":{"keywords": [("朋友", 2), ("同事", 2), ("团队", 2)]},
        "context":     {"keywords": [("背景", 2), ("当前", 2)]},
        "event":       {"keywords": [("发生", 3), ("那天", 2), ("上次", 2), ("刚刚", 2)]},
        "learning":    {"keywords": [("理解了", 2), ("掌握了", 2), ("研究", 2)]},
        "observation": {"keywords": [("发现", 4), ("注意到", 3)]},
        "artifact":    {"keywords": [("创建了", 3), ("生成了", 3)]},
        "error":       {"keywords": [("失败", 2)],
                        "patterns": [r"报错[:：]", r"异常[:：]"]},
        "fact":        {"keywords": [("是", 1), ("有", 1)]},
    }

    def classify(self, text: str, *, llm_threshold: float = 0.8) -> ClassificationResult:
        text_lower = text.lower()
        strong_type, strong_conf = self._check_strong_signals(text_lower)
        scores = {t: self._rule_score(text, text_lower, t) for t in self.TYPES}
        best_type = max(scores, key=scores.get)
        total = max(sum(scores.values()), 1)
        rule_conf = min(1.0, scores[best_type] / total)

        if strong_conf >= llm_threshold and strong_type:
            return ClassificationResult(
                type=strong_type, confidence=strong_conf,
                scores=scores, needs_llm=False,
            )

        if scores[best_type] == 0:
            best_type = "fact"
            rule_conf = 0.3
        # 仅匹配了低价值的通用词（如 "是"/"有" 权重 1），置信度降低
        if best_type == "fact" and scores["fact"] <= 2:
            rule_conf = min(rule_conf, 0.3)

        return ClassificationResult(
            type=best_type, confidence=round(rule_conf, 3),
            scores=scores, needs_llm=(rule_conf < llm_threshold),
        )

    def _check_strong_signals(self, text_lower: str) -> tuple[str | None, float]:
        for t, keywords in self.STRONG_SIGNALS.items():
            hits = sum(1 for kw in keywords if kw in text_lower)
            if hits >= 1:
                return t, min(0.95, 0.7 + hits * 0.1)
        return None, 0.0

    def _rule_score(self, text: str, text_lower: str, type_name: str) -> int:
        rule = self.RULES.get(type_name, {"keywords": [], "patterns": []})
        score = sum(w for kw, w in rule["keywords"] if kw in text_lower)
        for p in rule.get("patterns", []):
            if re.search(p, text):
                score += 3
        return score
