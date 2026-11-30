---
name: ls-ads-launch
description: "/linkedinstudio step (schedule): Draft or explicitly apply a paid-ad campaign launch through Claude Ads capability-gated adapters. Use for campaign creation, launch plans, publishing ads, activating campaigns, uploading creative, or requests to push a campaign live."
---
# ls-ads-launch
Stage: `ls-stage-schedule` | Upstream: `vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-launch/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-launch/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/schedule/` and record KPI deltas in `kpis/kpis.json`.
