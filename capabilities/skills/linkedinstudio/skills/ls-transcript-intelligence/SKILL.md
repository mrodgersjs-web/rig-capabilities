---
name: ls-transcript-intelligence
description: "/linkedinstudio step (hook): Use when the user wants to summarize, analyze, or repurpose transcripts from TikTok, Instagram, YouTube, Facebook, X/Twitter, LinkedIn, Rumble, or Reddit video posts. Extracts hooks, claims, quotes, content atoms, themes, and reusable scrip"
---
# ls-transcript-intelligence
Stage: `ls-stage-hook` | Upstream: `vendor/linkedinstudio/ScrapeCreators-social-media-research-skills/skills/transcript-intelligence/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/ScrapeCreators-social-media-research-skills/skills/transcript-intelligence/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/hook/` and record KPI deltas in `kpis/kpis.json`.
