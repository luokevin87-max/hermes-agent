import argparse

from hermes_cli.subcommands.memory import build_memory_parser


def test_memory_brain_parser_accepts_nested_command():
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command")
    build_memory_parser(subparsers, cmd_memory=lambda args: None)

    args = parser.parse_args(["memory", "brain", "search", "wiki core"])

    assert args.command == "memory"
    assert args.memory_command == "brain"
    assert args.brain_command == "search"
    assert args.query == "wiki core"


def test_memory_brain_parser_accepts_core_proposal_commands():
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command")
    build_memory_parser(subparsers, cmd_memory=lambda args: None)

    proposals = parser.parse_args(["memory", "brain", "proposals"])
    approve = parser.parse_args(["memory", "brain", "approve", "core-abc"])
    reject = parser.parse_args(["memory", "brain", "reject", "core-def"])

    assert proposals.brain_command == "proposals"
    assert approve.brain_command == "approve"
    assert approve.proposal == "core-abc"
    assert reject.brain_command == "reject"
    assert reject.proposal == "core-def"


def test_memory_brain_parser_accepts_costs_command():
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command")
    build_memory_parser(subparsers, cmd_memory=lambda args: None)

    args = parser.parse_args(["memory", "brain", "costs"])

    assert args.memory_command == "brain"
    assert args.brain_command == "costs"


def test_memory_brain_parser_accepts_cache_and_trace_commands():
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command")
    build_memory_parser(subparsers, cmd_memory=lambda args: None)

    cache = parser.parse_args(["memory", "brain", "cache"])
    trace = parser.parse_args(["memory", "brain", "trace"])

    assert cache.brain_command == "cache"
    assert trace.brain_command == "trace"


def test_memory_brain_parser_accepts_skills_command():
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command")
    build_memory_parser(subparsers, cmd_memory=lambda args: None)

    args = parser.parse_args(["memory", "brain", "skills"])

    assert args.memory_command == "brain"
    assert args.brain_command == "skills"


def test_memory_brain_parser_accepts_cron_install_command():
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command")
    build_memory_parser(subparsers, cmd_memory=lambda args: None)

    args = parser.parse_args(["memory", "brain", "cron", "install"])

    assert args.memory_command == "brain"
    assert args.brain_command == "cron"
    assert args.cron_action == "install"
