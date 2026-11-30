---
name: ls-zeroshot-memory-init
description: "/linkedinstudio step (harness): Initialize or backfill Zeroshot Active Memory from local run history using isolated discovery subagents and final graph/repository maintenance against recorded current checkouts. Use when the user requests memory initialization, not ordinar"
---
# ls-zeroshot-memory-init
Stage: `ls-stage-harness` | Upstream: `vendor/linkedinstudio/the-open-engine-zeroshot/npm/zeroshot/skills/zeroshot-memory-init/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/the-open-engine-zeroshot/npm/zeroshot/skills/zeroshot-memory-init/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/harness/` and record KPI deltas in `kpis/kpis.json`.
