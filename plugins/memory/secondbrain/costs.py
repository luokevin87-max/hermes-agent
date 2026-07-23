from __future__ import annotations

import sqlite3
from typing import Any

from .store import SecondBrainStore, utc_now_iso


class SecondBrainCostStore:
    def __init__(self, store: SecondBrainStore):
        self.store = store
        self.db_path = self.store.path("costs/cost_db.db")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS usage_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    model TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    duration_s REAL NOT NULL,
                    prompt_tokens INTEGER NOT NULL DEFAULT 0,
                    completion_tokens INTEGER NOT NULL DEFAULT 0,
                    total_tokens INTEGER NOT NULL DEFAULT 0
                )
                """
            )

    def record_usage(
        self,
        *,
        session_id: str,
        model: str,
        provider: str,
        duration_s: float,
        usage: dict[str, Any],
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO usage_events (
                    created_at, session_id, model, provider, duration_s,
                    prompt_tokens, completion_tokens, total_tokens
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    utc_now_iso(),
                    session_id or "",
                    model or "",
                    provider or "",
                    float(duration_s or 0),
                    int(usage.get("prompt_tokens") or 0),
                    int(usage.get("completion_tokens") or 0),
                    int(usage.get("total_tokens") or 0),
                ),
            )

    def summary_by_model(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT model, provider, COUNT(*) AS call_count,
                       SUM(prompt_tokens) AS prompt_tokens,
                       SUM(completion_tokens) AS completion_tokens,
                       SUM(total_tokens) AS total_tokens,
                       AVG(duration_s) AS avg_duration_s
                FROM usage_events
                GROUP BY model, provider
                ORDER BY total_tokens DESC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def write_weekly_report(self) -> str:
        rows = self.summary_by_model()
        lines = ["# Second Brain Cost Report", "", f"Generated: {utc_now_iso()}", ""]
        for row in rows:
            lines.append(
                f"- {row['provider']} / {row['model']}: "
                f"{row['call_count']} calls, {row['total_tokens']} tokens, "
                f"avg {row['avg_duration_s']:.2f}s"
            )
        text = "\n".join(lines) + "\n"
        self.store.path("costs/weekly_report.md").write_text(text, encoding="utf-8")
        return text
