"""M6：证据驱动工作流 — 证据摄入、检索、引用验证（默认关）。

存储：sqlite3 键值对 (ev_id → source_type + source_value + tags)。
检索：倒排索引关键词匹配（纯规则，零 LLM）。
引用验证：输入 ev_id 检查是否存在。
"""
from __future__ import annotations
import json
import re
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

_TOKEN_RE = re.compile(r"[\w\u4e00-\u9fff]+", re.UNICODE)


class EvidenceStore:
    """SQLite 证据存储。"""

    def __init__(self, hermes_home: str | Path):
        self.db_path = Path(hermes_home) / "memories" / "evidence.db"

    def _conn(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path))
        conn.execute("CREATE TABLE IF NOT EXISTS evidence ("
                     "id TEXT PRIMARY KEY, source_type TEXT, source_value TEXT, "
                     "tags TEXT, ingested_at TEXT)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ev_tags ON evidence(tags)")
        conn.commit()
        return conn

    def ingest(self, source_type: str, source_value: str,
               tags: list[str] | None = None) -> str:
        ev_id = _ev_id(source_type, source_value)
        c = self._conn()
        c.execute(
            "INSERT OR REPLACE INTO evidence VALUES (?,?,?,?,?)",
            (ev_id, source_type, source_value[:2000],
             json.dumps(tags or [], ensure_ascii=False),
             datetime.now(timezone.utc).isoformat()),
        )
        c.commit()
        c.close()
        return ev_id

    def search(self, query: str, limit: int = 5) -> list[dict]:
        tokens = [m.group(0).lower() for m in _TOKEN_RE.finditer(query or "")]
        if not tokens:
            return []
        c = self._conn()
        results = []
        for row in c.execute("SELECT id, source_type, source_value, tags, ingested_at FROM evidence"):
            row_text = " ".join([str(row[i]) for i in range(5)]).lower()
            score = sum(1 for t in tokens if t in row_text)
            if score > 0:
                results.append({
                    "id": row[0], "source_type": row[1], "source_value": row[2],
                    "tags": json.loads(row[3] or "[]"), "ingested_at": row[4],
                    "score": score,
                })
        c.close()
        results.sort(key=lambda r: r["score"], reverse=True)
        return results[:limit]

    def validate_citation(self, ev_id: str) -> bool:
        c = self._conn()
        row = c.execute("SELECT 1 FROM evidence WHERE id=?", (ev_id,)).fetchone()
        c.close()
        return row is not None


def _ev_id(source_type: str, source_value: str) -> str:
    import hashlib
    h = hashlib.sha256(f"{source_type}:{source_value}".encode()).hexdigest()[:12]
    return f"ev_{h}"


def inject_evidence(query: str, store: EvidenceStore, limit: int = 3) -> str:
    """pre_llm_call 时注入相关证据到上下文。"""
    results = store.search(query, limit=limit)
    if not results:
        return ""
    lines = ["\n## Related Evidence"]
    for r in results:
        lines.append(f"- [{r['id']}] ({r['source_type']}) {r['source_value'][:200]}")
    return "\n".join(lines)
