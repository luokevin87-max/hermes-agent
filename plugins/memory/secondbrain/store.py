from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class SecondBrainStore:
    def __init__(self, hermes_home: str | Path):
        self.hermes_home = Path(hermes_home)
        self.root = self.hermes_home / "memories"

    def path(self, rel: str | Path) -> Path:
        rel_path = Path(rel)
        if rel_path.is_absolute() or ".." in rel_path.parts:
            raise ValueError(f"invalid second-brain relative path: {rel!r}")
        return self.root / rel_path

    def init_tree(self) -> None:
        for rel in [
            "l1",
            "l2",
            "l3/raw",
            "l3/wiki",
            "l3/outputs",
            "l3/core",
            "l3/core/_proposals",
            "archive",
            "traces",
            "costs",
            "skills",
        ]:
            self.path(rel).mkdir(parents=True, exist_ok=True)

        self._ensure_text("l1/MEMORY.md", self.default_l1_index())
        self._ensure_text("l2/history.jsonl", "")
        self._ensure_json("l2/index.json", {"version": 1, "items": []})
        self._ensure_json("l2/dream_report.json", {"version": 1, "reports": []})
        self._ensure_json("l2/recall_cache.json", {"version": 1, "entries": {}})
        self._ensure_text("traces/recall_trace.jsonl", "")
        self._ensure_text("traces/write_trace.jsonl", "")
        self._ensure_text("costs/.gitkeep", "")
        self._ensure_text("skills/.gitkeep", "")

    def default_l1_index(self) -> str:
        return (
            "# Hermes Second Brain Index\n\n"
            "L1 is a compact directory and navigation layer. "
            "Actual memory content lives in L2 and L3.\n\n"
            "## Layers\n\n"
            "- L2 history: `../l2/history.jsonl`\n"
            "- L2 index: `../l2/index.json`\n"
            "- L3 raw: `../l3/raw/`\n"
            "- L3 wiki: `../l3/wiki/`\n"
            "- L3 outputs: `../l3/outputs/`\n"
            "- L3 core: `../l3/core/`\n"
            "- Core proposals: `../l3/core/_proposals/`\n\n"
            "## Policy\n\n"
            "- Write raw events automatically to L2.\n"
            "- Promote durable knowledge to L3 wiki only after synthesis.\n"
            "- Promote stable identity, preference, and principle facts to "
            "L3 core only through proposals.\n"
        )

    def _ensure_text(self, rel: str, text: str) -> None:
        p = self.path(rel)
        if not p.exists():
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")

    def _ensure_json(self, rel: str, data: dict[str, Any]) -> None:
        p = self.path(rel)
        if not p.exists():
            try:
                self.atomic_write_json(rel, data)
            except (FileExistsError, PermissionError):
                if not p.exists():
                    raise

    def append_jsonl(self, rel: str, item: dict[str, Any]) -> None:
        p = self.path(rel)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as f:
            f.write(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n")

    def read_jsonl(self, rel: str) -> list[dict[str, Any]]:
        p = self.path(rel)
        if not p.exists():
            return []
        out: list[dict[str, Any]] = []
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                out.append(json.loads(line))
        return out

    def read_json(self, rel: str, default: dict[str, Any]) -> dict[str, Any]:
        p = self.path(rel)
        if not p.exists():
            return dict(default)
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return dict(default)

    def atomic_write_json(self, rel: str, data: dict[str, Any]) -> None:
        p = self.path(rel)
        p.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=p.name, suffix=".tmp", dir=str(p.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
                f.write("\n")
            os.replace(tmp_name, p)
        finally:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)

    def iter_markdown(self, rel_dir: str) -> Iterable[Path]:
        root = self.path(rel_dir)
        if not root.exists():
            return []
        return sorted(p for p in root.rglob("*.md") if p.is_file())
