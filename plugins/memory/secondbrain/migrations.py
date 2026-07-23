"""history.jsonl 历史数据迁移脚本。

给每行补齐 MemoryEntry 新字段。幂等（已有字段跳过），dry-run 模式，
原文件备份到 archive/ 目录。
"""
from __future__ import annotations
import json
from pathlib import Path

from .schema import MemoryEntry


_MIGRATION_FIELDS = {
    "type", "confidence", "importance", "tags", "understanding_stage",
    "uri_tag", "access_count", "hit_count", "miss_count", "subjective",
    "superseded", "understanding_faults",
}


def migrate_history_jsonl(hermes_home: str | Path, *, dry_run: bool = False) -> dict[str, int]:
    """给 history.jsonl 每行补齐 MemoryEntry 新字段。

    幂等：已有所有迁移字段的行跳过。
    dry_run=True 时只统计不动文件。
    """
    hermes_home = Path(hermes_home)
    history_path = hermes_home / "memories" / "l2" / "history.jsonl"
    if not history_path.exists():
        return {"migrated": 0, "skipped": 0}

    lines = history_path.read_text(encoding="utf-8").splitlines()
    migrated = 0
    skipped = 0
    new_lines: list[str] = []

    for line in lines:
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            new_lines.append(line)
            continue
        entry = MemoryEntry.from_row(row)
        new_row = entry.to_row()
        if _row_needs_migration(row):
            migrated += 1
            new_lines.append(json.dumps(new_row, ensure_ascii=False, sort_keys=True))
        else:
            skipped += 1
            new_lines.append(line)

    if dry_run:
        return {"migrated": migrated, "skipped": skipped}

    if migrated > 0:
        _backup_and_write(hermes_home, history_path, new_lines)

    return {"migrated": migrated, "skipped": skipped}


def _row_needs_migration(row: dict) -> bool:
    return any(f not in row for f in _MIGRATION_FIELDS)


def _backup_and_write(hermes_home: Path, history_path: Path, new_lines: list[str]) -> None:
    archive_dir = hermes_home / "memories" / "archive"
    archive_dir.mkdir(parents=True, exist_ok=True)
    from datetime import datetime, timezone
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    backup = archive_dir / f"history_pre_migration_{ts}.jsonl"
    backup.write_text(history_path.read_text(encoding="utf-8"), encoding="utf-8")
    history_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
