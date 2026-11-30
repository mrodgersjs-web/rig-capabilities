---
name: ls-content-repurposing
description: "/linkedinstudio step (schedule): Use when the user wants to turn public social videos, transcripts, posts, or creator research into reusable content assets such as LinkedIn posts, X threads, short-form scripts, newsletters, blog outlines, carousels, or content calendars."
---
# ls-content-repurposing
Stage: `ls-stage-schedule` | Upstream: `vendor/linkedinstudio/ScrapeCreators-social-media-research-skills/skills/content-repurposing/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/ScrapeCreators-social-media-research-skills/skills/content-repurposing/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/schedule/` and record KPI deltas in `kpis/kpis.json`.
