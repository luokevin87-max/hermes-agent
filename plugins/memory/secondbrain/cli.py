from __future__ import annotations

from types import SimpleNamespace

from hermes_constants import get_hermes_home

from .dream import SecondBrainDream
from .index import SecondBrainIndex
from .store import SecondBrainStore

try:
    from cron.jobs import create_job
except Exception:
    create_job = None


def cmd_brain(args: SimpleNamespace) -> None:
    store = SecondBrainStore(get_hermes_home())
    command = getattr(args, "brain_command", None) or "status"
    if command == "init":
        store.init_tree()
        print(f"Second brain initialized at {store.root}")
    elif command == "status":
        store.init_tree()
        items = store.read_json("l2/index.json", {"items": []}).get("items") or []
        print(f"Second brain root: {store.root}")
        print(f"Indexed items: {len(items)}")
    elif command == "rebuild":
        store.init_tree()
        summary = SecondBrainIndex(store).rebuild()
        print(f"Second brain index rebuilt: {summary['items']} items")
    elif command == "search":
        store.init_tree()
        query = getattr(args, "query", "") or ""
        results = SecondBrainIndex(store).search(query, limit=10)
        if not results:
            print("No second-brain matches.")
            return
        for i, row in enumerate(results, 1):
            print(f"{i}. {row['title']} [{row['path']}] score={row['score']}")
            print(f"   {row['reason']}")
    elif command == "dream":
        store.init_tree()
        report = SecondBrainDream(store).run()
        print(
            "Second brain dream complete: "
            f"{report['duplicate_count']} duplicates, "
            f"{report['proposal_count']} core proposals"
        )
    elif command == "cache":
        store.init_tree()
        payload = store.read_json("l2/recall_cache.json", {"entries": {}})
        entries = payload.get("entries") or {}
        print(f"Recall cache entries: {len(entries)}")
    elif command == "trace":
        store.init_tree()
        from .trace import SecondBrainTraceStore

        rows = SecondBrainTraceStore(store).list_recent(limit=20)
        if not rows:
            print("No second-brain trace records.")
            return
        for row in rows:
            print(
                f"{row['created_at']} {row['status']} "
                f"{row['provider']} / {row['model']} "
                f"{row['api_request_id']} tokens={row['total_tokens']}"
            )
    elif command == "costs":
        store.init_tree()
        from .costs import SecondBrainCostStore

        rows = SecondBrainCostStore(store).summary_by_model()
        if not rows:
            print("No second-brain cost records.")
            return
        for row in rows:
            print(
                f"{row['provider']} / {row['model']}: "
                f"{row['call_count']} calls, {row['total_tokens']} tokens"
            )
    elif command == "skills":
        store.init_tree()
        stats = store.read_json("skills/skill_stats.json", {})
        if not stats:
            print("No second-brain skill usage records.")
            return
        for name, row in sorted(stats.items()):
            print(
                f"{name}: {row.get('usage_count', 0)} uses, "
                f"{row.get('success_count', 0)} successes"
            )
    elif command == "cron":
        action = getattr(args, "cron_action", "") or "install"
        if action != "install":
            print("Unknown brain cron command. Use install.")
            return
        if create_job is None:
            print("Cron subsystem is not available.")
            return
        jobs = [
            {
                "name": "secondbrain-dream",
                "schedule": "0 9 * * *",
                "prompt": (
                    "Run `hermes memory brain dream` and report only if "
                    "recommendations are created."
                ),
            },
            {
                "name": "secondbrain-index-rebuild",
                "schedule": "0 10 * * 0",
                "prompt": (
                    "Run `hermes memory brain rebuild` and report the indexed "
                    "item count."
                ),
            },
            {
                "name": "secondbrain-cost-report",
                "schedule": "0 8 * * 6",
                "prompt": (
                    "Run `hermes memory brain costs` and summarize usage "
                    "anomalies."
                ),
            },
        ]
        for job in jobs:
            create_job(**job)
        print("Installed 3 second-brain cron jobs.")
    elif command == "proposals":
        store.init_tree()
        proposals = _proposal_paths(store)
        if not proposals:
            print("No pending core memory proposals.")
            return
        for path in proposals:
            print(f"{path.stem}: {path.relative_to(store.root).as_posix()}")
    elif command == "approve":
        store.init_tree()
        proposal = _find_proposal(store, getattr(args, "proposal", ""))
        if proposal is None:
            print("Core proposal not found.")
            return
        destination = store.path(f"l3/core/{proposal.stem}.md")
        destination.write_text(proposal.read_text(encoding="utf-8"), encoding="utf-8")
        proposal.unlink()
        print(f"Approved core proposal: {proposal.stem}")
    elif command == "reject":
        store.init_tree()
        proposal = _find_proposal(store, getattr(args, "proposal", ""))
        if proposal is None:
            print("Core proposal not found.")
            return
        proposal.unlink()
        print(f"Rejected core proposal: {proposal.stem}")
    else:
        print(
            "Unknown brain command. Use init, status, rebuild, search, dream, "
            "cache, trace, costs, skills, cron, proposals, approve, or reject."
        )


def _proposal_paths(store: SecondBrainStore):
    return sorted(store.path("l3/core/_proposals").glob("*.md"))


def _find_proposal(store: SecondBrainStore, raw: str):
    name = (raw or "").strip()
    if not name:
        return None
    if not name.endswith(".md"):
        name += ".md"
    candidate = store.path(f"l3/core/_proposals/{name}")
    if candidate.exists() and candidate.is_file():
        return candidate
    return None
