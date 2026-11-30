---
name: ls-ads-generate
description: "/linkedinstudio step (profile): Generate paid-ad image assets from a validated creative brief and brand profile using an explicitly configured image provider. Triggers on: generate ads, generate ad images, create ad creatives, create ad images, make ad images, generate vi"
---
# ls-ads-generate
Stage: `ls-stage-profile` | Upstream: `vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-generate/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-generate/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/profile/` and record KPI deltas in `kpis/kpis.json`.
