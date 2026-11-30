---
name: ls-ads-google
description: "/linkedinstudio step (measure): Audit Google Ads measurement, Search, Shopping, Performance Max, Demand Gen, YouTube-linked inventory, keywords and search terms, negative-keyword generation or review, creative assets, bidding, budgets, settings, and policy. Use for Google"
---
# ls-ads-google
Stage: `ls-stage-measure` | Upstream: `vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-google/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-google/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/measure/` and record KPI deltas in `kpis/kpis.json`.
