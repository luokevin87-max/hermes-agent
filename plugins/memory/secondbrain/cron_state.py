"""M6：Cron 状态自动回写 — job 间链式执行上下文传递（默认关）。

save_cron_output: 保存 job 输出。
load_cron_context: 读取某 job 的输出给下一个 job。
resolve_context_from: 链式引用解析（job_a → job_b → job_c）。
"""
from __future__ import annotations
import json
from pathlib import Path
from datetime import datetime, timezone


def _cron_dir(hermes_home: str | Path) -> Path:
    d = Path(hermes_home) / "memories" / "cron"
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_cron_output(job_id: str, output: str,
                     hermes_home: str | Path) -> None:
    d = _cron_dir(hermes_home)
    data = {
        "job_id": job_id,
        "output": output[:5000],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    (d / f"{job_id}.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def load_cron_context(job_id: str, hermes_home: str | Path) -> dict | None:
    f = _cron_dir(hermes_home) / f"{job_id}.json"
    if not f.exists():
        return None
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def resolve_context_from(context_from: str,
                         hermes_home: str | Path) -> dict | None:
    """解析链式 context_from: "job_id" 或 "job_id.job_id2" 格式。"""
    if not context_from:
        return None
    jobs = context_from.split(".")
    results = {}
    for jid in jobs:
        ctx = load_cron_context(jid, hermes_home)
        if ctx:
            results[jid] = ctx
    return results if results else None
