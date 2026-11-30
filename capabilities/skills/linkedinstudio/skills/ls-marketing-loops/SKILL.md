---
name: ls-marketing-loops
description: "/linkedinstudio step (loop): When the user wants a recurring marketing job an AI agent runs on a cadence or trigger, or asks what a weekly or daily automated check should do, remember, and when it should stop: SEO and ads checks, churn watches, outbound triage. For one"
---
# ls-marketing-loops
Stage: `ls-stage-loop` | Upstream: `vendor/linkedinstudio/coreyhaines31-marketingskills/skills/marketing-loops/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/coreyhaines31-marketingskills/skills/marketing-loops/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/loop/` and record KPI deltas in `kpis/kpis.json`.
