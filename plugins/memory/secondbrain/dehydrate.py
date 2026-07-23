"""M5：脱水压缩 — 关键句提取，零 LLM。

超过阈值长度的文本提取 top-N 关键句（关键词密度打分）。
"""
from __future__ import annotations
import re
from collections import Counter

_SENT_RE = re.compile(r"[^。！？\n]+[。！？\n]?", re.UNICODE)
_TOKEN_RE = re.compile(r"[\w\u4e00-\u9fff]+", re.UNICODE)
DEFAULT_THRESHOLD = 200


def extract_key_sentences(text: str, *, top_n: int = 3) -> list[str]:
    sentences = [s.strip() for s in _SENT_RE.findall(text) if s.strip()]
    if len(sentences) <= top_n:
        return sentences
    all_tokens = [m.group(0).lower() for m in _TOKEN_RE.finditer(text)]
    df = Counter(all_tokens)
    scored = []
    for s in sentences:
        tokens = [m.group(0).lower() for m in _TOKEN_RE.finditer(s)]
        score = sum(1.0 / max(df[t], 1) for t in tokens) / max(len(tokens), 1)
        scored.append((s, score))
    scored.sort(key=lambda x: x[1], reverse=True)
    return [s for s, _ in scored[:top_n]]


def compress_text(text: str, *, threshold: int = DEFAULT_THRESHOLD) -> str:
    if len(text) <= threshold:
        return text
    key = extract_key_sentences(text, top_n=3)
    return "。".join(key) + ("。" if key else "")
