---
name: ls-linkedin-post
description: "/linkedinstudio step (engage): Use when the user wants to publish or schedule a LinkedIn post through Publora: text, a multi-image grid, a video, a PDF document, or @mentions. Not for analytics, reactions, comments or reshares (use linkedin-analytics), and not for other "
---
# ls-linkedin-post
Stage: `ls-stage-engage` | Upstream: `vendor/linkedinstudio/publora-skills/skills/linkedin-post/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/publora-skills/skills/linkedin-post/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/engage/` and record KPI deltas in `kpis/kpis.json`.
