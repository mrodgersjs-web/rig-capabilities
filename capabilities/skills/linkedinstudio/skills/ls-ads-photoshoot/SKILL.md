---
name: ls-ads-photoshoot
description: "/linkedinstudio step (profile): Generate rights-cleared paid-ad product photography variants from an authorized source image and validated brand profile. Triggers on: product photo, product photography, virtual photoshoot, photoshoot, enhance product image, studio shot, l"
---
# ls-ads-photoshoot
Stage: `ls-stage-profile` | Upstream: `vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-photoshoot/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-photoshoot/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/profile/` and record KPI deltas in `kpis/kpis.json`.
