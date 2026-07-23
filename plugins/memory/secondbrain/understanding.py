"""C 类模块：理解检测。

五阶段分类：全部标记 needs_llm=True（关键词与认知深度无相关性）。
断层检测：仅保留术语堆砌>=3 规则（高信号、低误报），其余断层类型标 needs_llm。
"""
from __future__ import annotations
import re

_TERM_STACK_RE = re.compile(
    r'(?:深度学习|神经网络|Transformer|注意力机制|Embedding|RAG|向量|语义'
    r'|知识图谱|大语言模型|LLM|Agent|Prompt|API|微调|RLHF)',
    re.IGNORECASE,
)


def detect_faults(content: str) -> list[dict]:
    """C 类：术语堆砌>=3 规则检测，其余断层标 needs_llm。

    只对 terminology_masking 做规则检测（高信号，低误报）。
    "好像/可能/大概"等词无语境区分能力 -> 不在此做规则检测。
    """
    faults: list[dict] = []
    terms = _TERM_STACK_RE.findall(content)
    if len(terms) >= 3:
        faults.append({
            "fault_type": "terminology_masking",
            "confidence": min(0.9, 0.5 + len(terms) * 0.1),
            "evidence": terms,
            "needs_llm": False,
        })
    faults.append({
        "fault_type": "__pending_llm__",
        "needs_llm": True,
        "pending_types": [
            "understanding_illusion", "template_dependency",
            "example_lock_in", "weak_transferability", "explanation_gap",
        ],
    })
    return faults


def classify_understanding(content: str) -> dict:
    """C 类：五阶段分类不做关键词规则，全部标记 needs_llm。

    '为什么/因为'等信号词与认知深度无相关性：
    - '为什么会报错？' -> exposure（提问，不理解）
    - '这就是为什么用 B+树' -> explanation（能解释原理）
    同一词两种深度，规则无区分能力。
    """
    return {
        "stage": "recall",
        "confidence": 0.3,
        "needs_llm": True,
        "scores": {},
        "signals_found": [],
    }
