"""M6：意图分析器 — 11 种意图分类 + QueryPlan 生成（默认关）。

启发式模式识别 + LLM 兜底。输出查询计划指导检索端。
"""
from __future__ import annotations
import re
from typing import Any

INTENT_TYPES = [
    "preference_update", "preference_query", "entity_recall", "event_recall",
    "decision_trace", "rule_statement", "skill_request", "correction",
    "new_task", "conflict_resolution", "general_chat",
]

INTENT_SIGNALS = {
    "preference_update": {"keywords": ["偏好", "习惯", "喜欢", "不喜欢", "改成"],
                          "patterns": [r"以后.{0,5}用", r"换.{0,5}用"]},
    "preference_query":  {"keywords": ["什么偏好", "喜欢什么", "怎么设置"],
                          "patterns": [r"有什么.*偏好", r"以前.*喜欢"]},
    "entity_recall":     {"keywords": ["那个", "什么项目", "那个工具"],
                          "patterns": [r"上次.*那个", r"之前.*那个"]},
    "event_recall":      {"keywords": ["上次", "之前", "那天", "刚才", "发生过"],
                          "patterns": [r"上次.*怎么", r"之前.*发生"]},
    "decision_trace":    {"keywords": ["为什么选", "为什么用", "怎么决定"],
                          "patterns": [r"为什么.*选择", r"为什么.*用"]},
    "rule_statement":    {"keywords": ["规则", "铁律", "禁止", "必须", "不能"],
                          "patterns": [r"^不能", r"永远不要"]},
    "skill_request":     {"keywords": ["帮我", "怎么做", "怎么实现", "写一个"],
                          "patterns": [r"帮我.{0,5}写", r"怎么.{0,5}实现"]},
    "correction":        {"keywords": ["不对", "错了", "纠正", "不是这样"],
                          "patterns": [r"不是.{0,3}是", r"错了.{0,3}应该"]},
    "new_task":          {"keywords": ["新任务", "之后", "下一件事", "接下来"],
                          "patterns": [r"下一步", r"接下来要"]},
    "conflict_resolution":{"keywords": ["矛盾", "冲突", "不一致"],
                           "patterns": [r"两个.*冲突", r"不一致"]},
}

QUERY_PLAN_MAP = {
    "preference_update": {"primary_dir": "preferences", "priority": 1, "strategy": "write"},
    "preference_query":  {"primary_dir": "preferences", "priority": 1, "strategy": "hybrid"},
    "entity_recall":     {"primary_dir": "entities",    "priority": 1, "strategy": "hybrid"},
    "event_recall":      {"primary_dir": "events",      "priority": 1, "strategy": "semantic"},
    "decision_trace":    {"primary_dir": "patterns",    "priority": 2, "strategy": "hybrid"},
    "rule_statement":    {"primary_dir": "system",      "priority": 1, "strategy": "write"},
    "skill_request":     {"primary_dir": "skills",      "priority": 3, "strategy": "delegate"},
    "correction":        {"primary_dir": "system",      "priority": 1, "strategy": "write"},
    "new_task":          {"primary_dir": "plans",       "priority": 2, "strategy": "write"},
    "conflict_resolution":{"primary_dir": "system",     "priority": 1, "strategy": "hybrid"},
    "general_chat":      {"primary_dir": "general",     "priority": 4, "strategy": "keyword"},
}


def analyze_intent(query: str, llm_api_fn: Any = None) -> dict:
    """11 种意图分类 + QueryPlan。LLM 不可用时降级启发式。"""
    if not query or not query.strip():
        return {"intent": "general_chat", "queries": [], "source": "heuristic"}
    query_lower = query.lower()
    scores = {}
    for intent, info in INTENT_SIGNALS.items():
        s = 0
        for kw in info["keywords"]:
            if kw in query_lower:
                s += 2
        for pat in info["patterns"]:
            if re.search(pat, query):
                s += 3
        scores[intent] = s
    best = max(scores, key=scores.get)
    total = max(sum(scores.values()), 1)
    if scores[best] == 0:
        best = "general_chat"
    plan = QUERY_PLAN_MAP.get(best, QUERY_PLAN_MAP["general_chat"])
    return {
        "intent": best,
        "queries": [{"dir": plan["primary_dir"], "strategy": plan["strategy"],
                      "priority": plan["priority"]}],
        "source": "heuristic",
    }
