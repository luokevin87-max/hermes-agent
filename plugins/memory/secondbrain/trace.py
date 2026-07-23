from __future__ import annotations

import sqlite3
from typing import Any

from .store import SecondBrainStore, utc_now_iso


class SecondBrainTraceStore:
    def __init__(self, store: SecondBrainStore):
        self.store = store
        self.db_path = self.store.path("traces/trace_db.db")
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
                CREATE TABLE IF NOT EXISTS api_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    api_request_id TEXT NOT NULL,
                    model TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    duration_s REAL NOT NULL,
                    status TEXT NOT NULL,
                    prompt_tokens INTEGER NOT NULL DEFAULT 0,
                    completion_tokens INTEGER NOT NULL DEFAULT 0,
                    total_tokens INTEGER NOT NULL DEFAULT 0,
                    error_type TEXT NOT NULL DEFAULT '',
                    error_message TEXT NOT NULL DEFAULT ''
                )
                """
            )

    def record_api_event(
        self,
        *,
        event_type: str,
        session_id: str,
        api_request_id: str,
        model: str,
        provider: str,
        duration_s: float,
        status: str,
        usage: dict[str, Any] | None = None,
        error_type: str = "",
        error_message: str = "",
    ) -> None:
        usage = usage or {}
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO api_events (
                    created_at, event_type, session_id, api_request_id, model,
                    provider, duration_s, status, prompt_tokens,
                    completion_tokens, total_tokens, error_type, error_message
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    utc_now_iso(),
                    event_type,
                    session_id or "",
                    api_request_id or "",
                    model or "",
                    provider or "",
                    float(duration_s or 0),
                    status or "",
                    int(usage.get("prompt_tokens") or 0),
                    int(usage.get("completion_tokens") or 0),
                    int(usage.get("total_tokens") or 0),
                    error_type or "",
                    str(error_message or "")[:1000],
                ),
            )

    def list_recent(self, *, limit: int = 20) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM api_events ORDER BY id DESC LIMIT ?",
                (int(limit),),
            ).fetchall()
        return [dict(row) for row in rows]
