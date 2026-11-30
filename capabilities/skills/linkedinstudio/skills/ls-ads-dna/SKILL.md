---
name: ls-ads-dna
description: "/linkedinstudio step (voice): Extract a public-safe brand and offer profile for paid advertising from an authorized website and operator input. Triggers on: brand DNA, brand profile, brand identity, brand style, brand colors, brand voice, visual identity, style guide, w"
---
# ls-ads-dna
Stage: `ls-stage-voice` | Upstream: `vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-dna/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-dna/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/voice/` and record KPI deltas in `kpis/kpis.json`.
