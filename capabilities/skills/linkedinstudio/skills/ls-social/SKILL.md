---
name: ls-social
description: "/linkedinstudio step (schedule): When the user wants organic social content for LinkedIn, X, Instagram, TikTok, or Facebook, or asks what to post, which format to favor, or from which account: posts, threads, carousels, short-form video scripts, calendars, build-in-public "
---
# ls-social
Stage: `ls-stage-schedule` | Upstream: `vendor/linkedinstudio/coreyhaines31-marketingskills/skills/social/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/coreyhaines31-marketingskills/skills/social/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/schedule/` and record KPI deltas in `kpis/kpis.json`.
