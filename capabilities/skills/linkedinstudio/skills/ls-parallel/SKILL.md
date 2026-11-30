---
name: ls-parallel
description: "/linkedinstudio step (harness): Use when two or more pieces of work are genuinely independent — disjoint files, no shared state, no ordering edge — and should fan out across subagents, then be gathered and reconciled under a combined test suite. Decides WHAT can run concu"
---
# ls-parallel
Stage: `ls-stage-harness` | Upstream: `vendor/linkedinstudio/ericrisco-rsc-harness/skills/parallel/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/ericrisco-rsc-harness/skills/parallel/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/harness/` and record KPI deltas in `kpis/kpis.json`.
