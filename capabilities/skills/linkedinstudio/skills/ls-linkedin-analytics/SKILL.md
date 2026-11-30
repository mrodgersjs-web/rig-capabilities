---
name: ls-linkedin-analytics
description: "/linkedinstudio step (engage): Analyze LinkedIn performance and manage engagement through Publora. Use when the user asks how a LinkedIn post or account performed (impressions, reach, reactions, comments, reshares, follower growth) or wants to react, comment, reshare or "
---
# ls-linkedin-analytics
Stage: `ls-stage-engage` | Upstream: `vendor/linkedinstudio/publora-skills/skills/linkedin-analytics/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/publora-skills/skills/linkedin-analytics/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/engage/` and record KPI deltas in `kpis/kpis.json`.
