---
name: ls-ads-reddit
description: "/linkedinstudio step (measure): Audit Reddit Ads measurement, campaign structure, community and interest targeting, creative-native fit, catalog advertising, budgets, brand safety, and reporting. Use for Reddit Ads, conversation ads, community targeting, Reddit Pixel, Red"
---
# ls-ads-reddit
Stage: `ls-stage-measure` | Upstream: `vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-reddit/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-reddit/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/measure/` and record KPI deltas in `kpis/kpis.json`.
