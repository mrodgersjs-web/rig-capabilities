---
name: ls-trend-discovery
description: "/linkedinstudio step (research): Use when the user wants to discover trending social topics, hashtags, sounds, posts, reels, shorts, creators, or formats in a niche. Searches public trend and discovery endpoints, ranks evidence, and turns trends into practical content angl"
---
# ls-trend-discovery
Stage: `ls-stage-research` | Upstream: `vendor/linkedinstudio/ScrapeCreators-social-media-research-skills/skills/trend-discovery/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/ScrapeCreators-social-media-research-skills/skills/trend-discovery/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/research/` and record KPI deltas in `kpis/kpis.json`.
