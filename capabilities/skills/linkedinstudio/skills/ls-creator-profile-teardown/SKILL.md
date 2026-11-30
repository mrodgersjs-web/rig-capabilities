---
name: ls-creator-profile-teardown
description: "/linkedinstudio step (hook): Use when the user wants to analyze a creator, influencer, founder, or brand social account and understand positioning, content pillars, outlier posts, hooks, format choices, audience reaction, and what can be copied or tested."
---
# ls-creator-profile-teardown
Stage: `ls-stage-hook` | Upstream: `vendor/linkedinstudio/ScrapeCreators-social-media-research-skills/skills/creator-profile-teardown/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/ScrapeCreators-social-media-research-skills/skills/creator-profile-teardown/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/hook/` and record KPI deltas in `kpis/kpis.json`.
