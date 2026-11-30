---
name: ls-ads-microsoft
description: "/linkedinstudio step (measure): Audit Microsoft Advertising measurement, UET, search and audience campaigns, Google imports, syndication, keywords, creative, bidding, budgets, Copilot inventory, and policy. Use for Microsoft Ads, Bing Ads, UET, Microsoft Audience Network,"
---
# ls-ads-microsoft
Stage: `ls-stage-measure` | Upstream: `vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-microsoft/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-microsoft/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/measure/` and record KPI deltas in `kpis/kpis.json`.
