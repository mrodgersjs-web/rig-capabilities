---
name: ls-ads-create
description: "/linkedinstudio step (profile): Create source-grounded paid-ad campaign concepts, messaging, copy, creative briefs, and production plans from a validated brand profile, campaign objective, platform requirements, and optional audit evidence. Triggers on: campaign brief, ca"
---
# ls-ads-create
Stage: `ls-stage-profile` | Upstream: `vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-create/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-create/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/profile/` and record KPI deltas in `kpis/kpis.json`.
