---
name: ls-ads-server-side-tracking
description: "/linkedinstudio step (measure): Audit server-side paid-media measurement including server-side tag management, platform conversion APIs, event taxonomy, browser/server deduplication, consent, hashing, data quality, observability, and privacy. Use for server-side tracking,"
---
# ls-ads-server-side-tracking
Stage: `ls-stage-measure` | Upstream: `vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-server-side-tracking/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-server-side-tracking/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/measure/` and record KPI deltas in `kpis/kpis.json`.
