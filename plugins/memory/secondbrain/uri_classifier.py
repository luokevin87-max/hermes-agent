"""B 类模块：URI 命名空间分类。

type 确定性映射直达（confidence=1.0, needs_llm=False）。
关键词匹配仅用于通用 type ("fact"/"context") 且置信度低，标记 needs_llm=True。
"""
from __future__ import annotations

TYPE_TO_DIR = {
    "preference": "preferences",
    "instruction": "system",
    "system": "system",
    "decision": "patterns",
    "goal": "plans",
    "commitment": "plans",
    "relationship": "entities",
    "event": "events",
    "learning": "patterns",
    "observation": "patterns",
    "artifact": "tools",
    "error": "system",
}

KEYWORD_TO_DIR = {
    "preferences": ["偏好", "喜欢", "不喜欢", "风格", "习惯"],
    "entities": ["项目", "公司", "团队"],
    "events": ["那天", "上次", "经历过"],
    "patterns": ["方法", "流程", "经验", "教训"],
    "tools": ["工具", "插件", "配置", "部署"],
    "system": ["规则", "铁律", "不能", "禁止"],
}

DEFAULT_URI = "viking://user/memories/general/"


def classify_uri_tag(category: str, content: str) -> tuple[str, float, bool]:
    """B 类：type 映射直达 + 关键词 LLM 兜底。

    返回 (uri, confidence, needs_llm)。
    """
    # 1. type 确定性映射（高置信，无需 LLM）
    if category in TYPE_TO_DIR:
        dir_name = TYPE_TO_DIR[category]
        return f"viking://user/memories/{dir_name}/", 1.0, False

    # 2. 关键词匹配（低置信，需 LLM 兜底）
    content_lower = content.lower()
    for dir_name, keywords in KEYWORD_TO_DIR.items():
        if any(kw in content_lower for kw in keywords):
            return f"viking://user/memories/{dir_name}/", 0.6, True

    # 3. 默认，LLM 兜底
    return DEFAULT_URI, 0.3, True
