"""M6：情绪记忆桶 — valence/arousal 坐标 + 软删除（默认关）。

每个桶: {id, name, content, valence(0-1), arousal(0-1), importance(1-10),
         domain, tags, bucket_type("dynamic"|"static"), archived(bool)}。
存储: SQLite + 倒排索引关键词搜索。
"""
from __future__ import annotations
import json
import re
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

_TOKEN_RE = re.compile(r"[\w\u4e00-\u9fff]+", re.UNICODE)


class EmotionBucket:
    def __init__(self, hermes_home: str | Path):
        self.db_path = Path(hermes_home) / "memories" / "emotions.db"

    def _conn(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path))
        conn.execute(
            "CREATE TABLE IF NOT EXISTS buckets ("
            "id TEXT PRIMARY KEY, name TEXT, content TEXT, valence REAL, "
            "arousal REAL, importance INTEGER, domain TEXT, tags TEXT, "
            "bucket_type TEXT, archived INTEGER, created_at TEXT, updated_at TEXT)"
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_buckets_tags ON buckets(tags)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_buckets_archived ON buckets(archived)")
        conn.commit()
        return conn

    def create(self, name: str, content: str, *, valence: float = 0.5,
               arousal: float = 0.5, importance: int = 5, domain: str | None = None,
               tags: list[str] | None = None, bucket_type: str = "dynamic") -> str:
        import hashlib
        h = hashlib.sha256(f"{name}:{content}".encode()).hexdigest()[:12]
        bid = f"eb_{h}"
        now = datetime.now(timezone.utc).isoformat()
        c = self._conn()
        c.execute(
            "INSERT OR REPLACE INTO buckets VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (bid, name, content[:2000], valence, arousal, importance,
             domain or "", json.dumps(tags or [], ensure_ascii=False),
             bucket_type, 0, now, now),
        )
        c.commit()
        c.close()
        return bid

    def get(self, bucket_id: str) -> dict | None:
        c = self._conn()
        row = c.execute(
            "SELECT id,name,content,valence,arousal,importance,domain,tags,"
            "bucket_type,archived,created_at,updated_at FROM buckets WHERE id=?",
            (bucket_id,),
        ).fetchone()
        c.close()
        if not row:
            return None
        return {
            "id": row[0], "name": row[1], "content": row[2], "valence": row[3],
            "arousal": row[4], "importance": row[5], "domain": row[6],
            "tags": json.loads(row[7] or "[]"), "bucket_type": row[8],
            "archived": bool(row[9]), "created_at": row[10], "updated_at": row[11],
        }

    def update(self, bucket_id: str, **fields) -> bool:
        c = self._conn()
        existing = c.execute("SELECT 1 FROM buckets WHERE id=?", (bucket_id,)).fetchone()
        if not existing:
            c.close()
            return False
        allowed = {"name", "content", "valence", "arousal", "importance",
                    "domain", "tags", "bucket_type"}
        sets = []
        values = []
        for k, v in fields.items():
            if k in allowed:
                sets.append(f"{k}=?")
                values.append(v if k != "tags" else json.dumps(v, ensure_ascii=False))
        if not sets:
            c.close()
            return False
        values.append(datetime.now(timezone.utc).isoformat())
        values.append(bucket_id)
        c.execute(f"UPDATE buckets SET {', '.join(sets)}, updated_at=? WHERE id=?", values)
        c.commit()
        c.close()
        return True

    def search(self, query: str, *, limit: int = 5) -> list[dict]:
        tokens = [m.group(0).lower() for m in _TOKEN_RE.finditer(query or "")]
        if not tokens:
            return []
        c = self._conn()
        results = []
        for row in c.execute(
            "SELECT id,name,content,valence,arousal,importance,domain,tags,"
            "bucket_type,archived,created_at,updated_at FROM buckets WHERE archived=0"
        ):
            row_text = str(row[2]).lower() + " " + str(row[1]).lower()
            score = sum(1 for t in tokens if t in row_text)
            if score > 0:
                results.append({
                    "id": row[0], "name": row[1], "content": row[2],
                    "valence": row[3], "arousal": row[4], "importance": row[5],
                    "domain": row[6], "tags": json.loads(row[7] or "[]"),
                    "bucket_type": row[8], "archived": bool(row[9]),
                    "created_at": row[10], "updated_at": row[11],
                    "score": score,
                })
        c.close()
        results.sort(key=lambda r: (r["score"], r["importance"]), reverse=True)
        return results[:limit]

    def archive(self, bucket_id: str) -> bool:
        c = self._conn()
        cur = c.execute("UPDATE buckets SET archived=1, updated_at=? WHERE id=?",
                        (datetime.now(timezone.utc).isoformat(), bucket_id))
        changed = cur.rowcount > 0
        c.commit()
        c.close()
        return changed
