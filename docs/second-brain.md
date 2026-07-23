# Hermes Second Brain

Hermes Second Brain is a local memory provider that keeps automatic memory
capture separate from readable long-term knowledge.

## Directory Layout

```text
memories/
  l1/MEMORY.md
  l2/history.jsonl
  l2/index.json
  l2/dream_report.json
  l2/recall_cache.json
  traces/trace_db.db
  traces/recall_trace.jsonl
  traces/write_trace.jsonl
  costs/cost_db.db
  skills/skill_log.jsonl
  skills/skill_stats.json
  l3/raw/
  l3/wiki/
  l3/outputs/
  l3/core/
```

L1 is a compact directory. L2 is the automatic memory engine. L3 is the second
brain users can read and curate.

## Enable

```bash
hermes memory setup secondbrain
hermes memory brain init
```

## Observability Commands

- `hermes memory brain cache` shows recall cache status.
- `hermes memory brain trace` shows recent API trace events.
- `hermes memory brain costs` shows model/provider token usage summaries.
- `hermes memory brain skills` shows skill usage summaries.
- `hermes memory brain cron install` installs opt-in maintenance jobs.

## Rollout Notes

Second Brain observability uses a companion plugin named `secondbrain-observer`.
It is enabled when `hermes memory setup secondbrain` is run. The plugin records
API trace and usage summaries only when `memory.provider: secondbrain` is active.
It does not expose model tools and does not alter the system prompt.

## Safety

Second Brain injects recall as dynamic user context through the memory provider
prefetch path. It does not mutate the stable system prompt and does not expose
additional model tools.
