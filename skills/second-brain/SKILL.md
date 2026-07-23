---
name: second-brain
description: Use Hermes' local second brain: L1 directory index, L2 automatic memory/search, and L3 raw/wiki/outputs/core knowledge layers.
---

# Hermes Second Brain

Use this skill when the user asks to remember, organize, search, promote, audit,
or explain the local second-brain memory system.

## Layers

- L1: `memories/l1/MEMORY.md` is the directory and policy index. Do not treat
  it as the full memory body.
- L2: `memories/l2/` is the automatic event, search, cache, and dream layer.
- L3: `memories/l3/raw`, `wiki`, `outputs`, and `core` are the readable second-brain layers.

## Rules

- Raw conversation evidence goes to L2 automatically through the active memory provider.
- L3 wiki pages summarize durable topics and should cite source paths or ids.
- L3 outputs store substantial generated artifacts such as reports, proposals, plans, and articles.
- L3 core stores stable preferences, principles, and identity facts only after approval.
- Never promote a one-off statement directly into core memory.

## Commands

- `hermes memory setup secondbrain`
- `hermes memory brain init`
- `hermes memory brain status`
- `hermes memory brain search "<query>"`
- `hermes memory brain rebuild`
- `hermes memory brain dream`

## Observability Commands

- `hermes memory brain cache` shows recall cache status.
- `hermes memory brain trace` shows recent API trace events.
- `hermes memory brain costs` shows model/provider token usage summaries.
- `hermes memory brain skills` shows skill usage summaries.
- `hermes memory brain cron install` installs opt-in maintenance jobs.
