---
name: ls-linkedin-outreach
description: "/linkedinstudio step (engage): Use when running LinkedIn social selling as a repeatable motion — Sales Navigator saved searches and trigger alerts, weekly request budgets, fixing a low acceptance rate, turning profile views and post engagers into warm threads, logging ev"
---
# ls-linkedin-outreach
Stage: `ls-stage-engage` | Upstream: `vendor/linkedinstudio/ericrisco-rsc-harness/skills/linkedin-outreach/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/ericrisco-rsc-harness/skills/linkedin-outreach/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/engage/` and record KPI deltas in `kpis/kpis.json`.
