"""``hermes memory`` subcommand parser.

Extracted from ``hermes_cli/main.py:main()`` (god-file Phase 2 follow-up).
Handler injected to avoid importing ``main``.
"""

from __future__ import annotations

from typing import Callable


def build_memory_parser(subparsers, *, cmd_memory: Callable) -> None:
    """Attach the ``memory`` subcommand to ``subparsers``."""
    memory_parser = subparsers.add_parser(
        "memory",
        help="Configure external memory provider",
        description=(
            "Set up and manage external memory provider plugins.\n\n"
            "Available providers: honcho, openviking, mem0, hindsight,\n"
            "holographic, retaindb, byterover.\n\n"
            "Only one external provider can be active at a time.\n"
            "Built-in memory (MEMORY.md/USER.md) is always active."
        ),
    )
    memory_sub = memory_parser.add_subparsers(dest="memory_command")
    _setup_parser = memory_sub.add_parser(
        "setup", help="Interactive provider selection and configuration"
    )
    _setup_parser.add_argument(
        "provider",
        nargs="?",
        default=None,
        help="Provider to configure directly (e.g. honcho), skipping the picker",
    )
    memory_sub.add_parser("status", help="Show current memory provider config")
    memory_sub.add_parser("off", help="Disable external provider (built-in only)")
    _reset_parser = memory_sub.add_parser(
        "reset",
        help="Erase all built-in memory (MEMORY.md and USER.md)",
    )
    _reset_parser.add_argument(
        "--yes",
        "-y",
        action="store_true",
        help="Skip confirmation prompt",
    )
    _reset_parser.add_argument(
        "--target",
        choices=["all", "memory", "user"],
        default="all",
        help="Which store to reset: 'all' (default), 'memory', or 'user'",
    )
    brain_parser = memory_sub.add_parser(
        "brain",
        help="Manage local second-brain memory layers",
    )
    brain_sub = brain_parser.add_subparsers(dest="brain_command")
    brain_sub.add_parser("init", help="Create l1/l2/l3 second-brain directories")
    brain_sub.add_parser("status", help="Show second-brain status")
    brain_sub.add_parser("rebuild", help="Rebuild the L2 search index")
    brain_search = brain_sub.add_parser("search", help="Search L2/L3 memory")
    brain_search.add_argument("query", help="Search query")
    brain_sub.add_parser("dream", help="Run duplicate checks and core proposal generation")
    brain_sub.add_parser("cache", help="Show second-brain recall cache status")
    brain_sub.add_parser("trace", help="Show recent second-brain API trace events")
    brain_sub.add_parser("costs", help="Show second-brain model usage and cost summary")
    brain_sub.add_parser("skills", help="Show second-brain skill usage summary")
    brain_cron = brain_sub.add_parser(
        "cron", help="Install second-brain maintenance cron jobs"
    )
    brain_cron_sub = brain_cron.add_subparsers(dest="cron_action")
    brain_cron_sub.add_parser(
        "install", help="Install dream, rebuild, and cost report cron jobs"
    )
    brain_sub.add_parser("proposals", help="List pending core memory proposals")
    brain_approve = brain_sub.add_parser("approve", help="Approve a core memory proposal")
    brain_approve.add_argument("proposal", help="Proposal id or markdown filename")
    brain_reject = brain_sub.add_parser("reject", help="Reject a core memory proposal")
    brain_reject.add_argument("proposal", help="Proposal id or markdown filename")
    memory_parser.set_defaults(func=cmd_memory)
