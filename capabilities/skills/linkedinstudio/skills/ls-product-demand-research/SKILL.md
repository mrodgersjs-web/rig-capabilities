---
name: ls-product-demand-research
description: "/linkedinstudio step (voice): Use when the user wants to validate a product idea, find pain points, mine demand signals, discover objections, or gather voice-of-customer language from Reddit, social posts, video transcripts, and comments. Produces evidence-backed produc"
---
# ls-product-demand-research
Stage: `ls-stage-voice` | Upstream: `vendor/linkedinstudio/ScrapeCreators-social-media-research-skills/skills/product-demand-research/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/ScrapeCreators-social-media-research-skills/skills/product-demand-research/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/voice/` and record KPI deltas in `kpis/kpis.json`.
