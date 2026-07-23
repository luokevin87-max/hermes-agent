from __future__ import annotations

import hashlib
from collections import defaultdict
from typing import Any

from .health import SecondBrainHealth
from .store import SecondBrainStore, utc_now_iso


class SecondBrainDream:
    def __init__(self, store: SecondBrainStore):
        self.store = store

    def run(self) -> dict[str, Any]:
        rows = self.store.read_jsonl("l2/history.jsonl")
        duplicates = self._duplicates(rows)
        proposals = self._core_proposals(rows)
        wiki_drafts = self._wiki_drafts()
        health = SecondBrainHealth(self.store).run()
        report = {
            "version": 1,
            "timestamp": utc_now_iso(),
            "item_count": len(rows),
            "duplicate_count": len(duplicates),
            "duplicates": duplicates,
            "proposal_count": len(proposals),
            "proposals": proposals,
            "wiki_draft_count": len(wiki_drafts),
            "wiki_drafts": wiki_drafts,
            "health": health,
            "stale_count": health["stale_count"],
            "inconsistency_count": health["inconsistency_count"],
            "recommendations": health["recommendations"],
        }
        existing = self.store.read_json("l2/dream_report.json", {"version": 1, "reports": []})
        reports = list(existing.get("reports") or [])
        reports.append(report)
        # M5: Meta-Harness 自进化
        try:
            from .meta_harness import QualityEvaluator
            meta = QualityEvaluator(self.store.root).evaluate_and_fix()
            report["meta_harness"] = meta
        except Exception:
            report["meta_harness"] = {"overall_score": 0, "fixes_applied": []}

        self.store.atomic_write_json(
            "l2/dream_report.json", {"version": 1, "reports": reports}
        )
        return report

    def _duplicates(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        by_text: dict[str, list[str]] = defaultdict(list)
        for row in rows:
            text = " ".join(str(row.get("text") or "").split()).lower()
            if text:
                by_text[text].append(str(row.get("id") or ""))
        return [{"ids": ids} for ids in by_text.values() if len(ids) > 1]

    def _core_proposals(self, rows: list[dict[str, Any]]) -> list[dict[str, str]]:
        proposals: list[dict[str, str]] = []
        for row in rows:
            text = str(row.get("text") or "")
            if not self._looks_like_preference(text):
                continue
            proposal_id = self._proposal_id(text)
            rel = f"l3/core/_proposals/{proposal_id}.md"
            path = self.store.path(rel)
            if path.exists():
                continue
            path.write_text(
                "# Core Memory Proposal\n\n"
                f"Created: {utc_now_iso()}\n"
                f"Source: {row.get('id', '')}\n\n"
                "## Proposed Core Entry\n\n"
                f"{self._extract_sentence(text)}\n\n"
                "## Review Policy\n\n"
                "This proposal must be approved before it becomes core memory.\n",
                encoding="utf-8",
            )
            proposals.append({"id": proposal_id, "path": rel})
        return proposals

    def _wiki_drafts(self) -> list[dict[str, str]]:
        drafts: list[dict[str, str]] = []
        for source in self.store.iter_markdown("l3/outputs"):
            text = source.read_text(encoding="utf-8", errors="replace")
            if len(text.strip()) < 80:
                continue
            draft_id = self._proposal_id(source.as_posix())
            rel = f"l3/wiki/draft-{draft_id}.md"
            path = self.store.path(rel)
            if path.exists():
                continue
            path.write_text(
                "# Second Brain Draft\n\n"
                f"Created: {utc_now_iso()}\n"
                f"Source: {source.relative_to(self.store.root).as_posix()}\n\n"
                "## Summary\n\n"
                f"{self._extract_sentence(text)}\n",
                encoding="utf-8",
            )
            drafts.append({"id": draft_id, "path": rel})
        return drafts

    def _looks_like_preference(self, text: str) -> bool:
        needles = ["i want", "i hope", "i do not want", "like", "prefer", "preference"]
        lowered = text.lower()
        return any(n in lowered for n in needles)

    def _extract_sentence(self, text: str) -> str:
        compact = " ".join(text.split())
        return compact[:500]

    def _proposal_id(self, text: str) -> str:
        return "core-" + hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
