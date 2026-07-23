"""M6：Skill 版本约束 — 注册 + stale 检测（默认关）。

语义化版本解析 + 30 天未更新标记 stale。
"""
from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
import json


def _parse_semver(version: str) -> tuple[int, int, int]:
    try:
        parts = version.lstrip("v").split(".")
        return (int(parts[0]), int(parts[1]), int(parts[2]) if len(parts) > 2 else 0)
    except (ValueError, IndexError):
        return (0, 0, 0)


def _skills_file(hermes_home: str | Path) -> Path:
    d = Path(hermes_home) / "skills"
    d.mkdir(parents=True, exist_ok=True)
    return d / "versions.json"

def _load_versions(hermes_home: str | Path) -> dict:
    f = _skills_file(hermes_home)
    if f.exists():
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    return {}

def _save_versions(hermes_home: str | Path, data: dict) -> None:
    _skills_file(hermes_home).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def register_skill(name: str, version: str,
                   hermes_home: str | Path) -> None:
    data = _load_versions(hermes_home)
    data[name] = {
        "version": version,
        "registered_at": datetime.now(timezone.utc).isoformat(),
    }
    _save_versions(hermes_home, data)


def check_stale(name: str, *, max_age_days: int = 30,
                hermes_home: str | Path | None = None) -> bool:
    """检查 skill 是否过期。hermes_home 为 None 时只检查版本。"""
    if hermes_home is None:
        return False
    data = _load_versions(hermes_home)
    if name not in data:
        return False
    try:
        registered = datetime.fromisoformat(
            data[name]["registered_at"].replace("Z", "+00:00")
        )
        now = datetime.now(timezone.utc)
        return (now - registered).days >= max_age_days
    except (ValueError, KeyError):
        return False


def list_stale_skills(hermes_home: str | Path, *,
                      max_age_days: int = 30) -> list[dict]:
    data = _load_versions(hermes_home)
    stale = []
    for name, info in data.items():
        if check_stale(name, max_age_days=max_age_days, hermes_home=hermes_home):
            stale.append({"name": name, "version": info.get("version", "unknown"),
                          "registered_at": info.get("registered_at", "")})
    return stale


def version_is_compatible(required: str, actual: str) -> bool:
    """语义化版本兼容性检查。同一主版本号为兼容。"""
    r = _parse_semver(required)
    a = _parse_semver(actual)
    return r[0] == a[0]  # 主版本相同即可
