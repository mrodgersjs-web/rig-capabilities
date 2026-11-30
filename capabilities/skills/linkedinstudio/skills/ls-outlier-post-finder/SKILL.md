---
name: ls-outlier-post-finder
description: "/linkedinstudio step (hook): Use when the user wants to find posts, videos, reels, shorts, tweets, or social content that overperformed versus a creator, brand, or competitor baseline. Finds outliers, explains why they worked, extracts hooks and formats, and produces a"
---
# ls-outlier-post-finder
Stage: `ls-stage-hook` | Upstream: `vendor/linkedinstudio/ScrapeCreators-social-media-research-skills/skills/outlier-post-finder/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/ScrapeCreators-social-media-research-skills/skills/outlier-post-finder/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/hook/` and record KPI deltas in `kpis/kpis.json`.
