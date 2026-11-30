---
name: ls-li-comment
description: "/linkedinstudio step (engage): -"
---
# ls-li-comment
Stage: `ls-stage-engage` | Upstream: `vendor/linkedinstudio/Jakeschincariol-linkedin-agent-skill/skills/li-comment/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/Jakeschincariol-linkedin-agent-skill/skills/li-comment/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/engage/` and record KPI deltas in `kpis/kpis.json`.
