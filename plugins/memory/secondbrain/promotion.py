from __future__ import annotations

import re
from dataclasses import dataclass

from .store import SecondBrainStore, utc_now_iso


def _slug(text: str, fallback: str) -> str:
    words = re.findall(r"[\w\u4e00-\u9fff]+", text.lower())
    slug = "-".join(words[:8]).strip("-")
    return slug[:80] or fallback


@dataclass
class L3PromotionPolicy:
    store: SecondBrainStore
    raw_char_threshold: int = 2500
    output_char_threshold: int = 1800

    def promote_turn(
        self,
        user_content: str,
        assistant_content: str,
        *,
        session_id: str,
        event_id: str,
    ) -> dict[str, list[str]]:
        raw_paths: list[str] = []
        output_paths: list[str] = []
        if self._should_promote_raw(user_content):
            raw_paths.append(
                self._write_raw(user_content, session_id=session_id, event_id=event_id)
            )
        if self._should_promote_output(assistant_content):
            output_paths.append(
                self._write_output(
                    assistant_content,
                    user_content=user_content,
                    session_id=session_id,
                    event_id=event_id,
                )
            )
        return {"raw_paths": raw_paths, "output_paths": output_paths}

    def _should_promote_raw(self, text: str) -> bool:
        return len((text or "").strip()) >= self.raw_char_threshold

    def _should_promote_output(self, text: str) -> bool:
        cleaned = (text or "").strip()
        if len(cleaned) < self.output_char_threshold:
            return False
        markers = [
            "# ",
            "## ",
            "plan",
            "proposal",
            "report",
            "summary",
            "design",
            "decision",
            "analysis",
        ]
        return any(marker.lower() in cleaned.lower() for marker in markers)

    def _write_raw(self, text: str, *, session_id: str, event_id: str) -> str:
        rel = f"l3/raw/{utc_now_iso()[:10]}-{_slug(text, event_id)}.md"
        self.store.path(rel).write_text(
            "# Raw Source\n\n"
            f"Created: {utc_now_iso()}\n"
            f"Source: sync_turn\n"
            f"Session: {session_id}\n"
            f"Event: {event_id}\n\n"
            "## Content\n\n"
            f"{text.strip()}\n",
            encoding="utf-8",
        )
        return rel

    def _write_output(
        self, text: str, *, user_content: str, session_id: str, event_id: str
    ) -> str:
        rel = f"l3/outputs/{utc_now_iso()[:10]}-{_slug(user_content or text, event_id)}.md"
        self.store.path(rel).write_text(
            "# Assistant Output\n\n"
            f"Created: {utc_now_iso()}\n"
            f"Source: sync_turn\n"
            f"Session: {session_id}\n"
            f"Event: {event_id}\n\n"
            "## Prompt\n\n"
            f"{(user_content or '').strip()[:1200]}\n\n"
            "## Output\n\n"
            f"{text.strip()}\n",
            encoding="utf-8",
        )
        return rel
