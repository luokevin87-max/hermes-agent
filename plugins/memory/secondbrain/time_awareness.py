"""A 类模块：时间感知（纯规则，无需 LLM）。

valid_until 提取：正则匹配 ISO 日期格式，几乎无误。
衰减因子：remaining_time / total_lifespan，越接近过期越小。
"""
from __future__ import annotations
import re
from datetime import datetime, timedelta, timezone

_DATE_RE = re.compile(
    r"(?:有效期|截止|到期|valid until)[:：]\s*(\d{4}-\d{2}-\d{2})",
    re.IGNORECASE,
)


def extract_valid_until(content: str) -> str | None:
    """从内容中提取明确的有效期日期。无匹配返回 None。"""
    m = _DATE_RE.search(content or "")
    if not m:
        return None
    try:
        dt = datetime.strptime(m.group(1), "%Y-%m-%d").replace(tzinfo=timezone.utc)
        return dt.isoformat()
    except ValueError:
        return None


def default_valid_until(layer: str, *, days: int) -> str | None:
    """按层级给默认有效期。days=0 或负数表示永久。"""
    if days <= 0:
        return None
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def is_expired(valid_until: str | None, *, now_iso: str | None = None) -> bool:
    if not valid_until:
        return False
    try:
        v = datetime.fromisoformat(valid_until.replace("Z", "+00:00"))
    except ValueError:
        return False
    now = datetime.fromisoformat(
        (now_iso or datetime.now(timezone.utc).isoformat()).replace("Z", "+00:00")
    )
    return v <= now


def decay_factor(created_at: str, valid_until: str, *,
                 now_iso: str | None = None) -> float:
    """时间衰减因子：remaining/total，越接近过期越小。"""
    try:
        c = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        v = datetime.fromisoformat(valid_until.replace("Z", "+00:00"))
        now = datetime.fromisoformat(
            (now_iso or datetime.now(timezone.utc).isoformat()).replace("Z", "+00:00")
        )
    except (ValueError, AttributeError):
        return 1.0
    total = (v - c).total_seconds()
    if total <= 0:
        return 1.0
    remaining = (v - now).total_seconds()
    return max(0.0, min(1.0, remaining / total))
