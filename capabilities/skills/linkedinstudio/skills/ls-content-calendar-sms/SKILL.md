---
name: ls-content-calendar-sms
description: "/linkedinstudio step (schedule): When the user wants to plan a posting schedule, create a content calendar, or organize when and what to post. Also use when the user mentions 'content calendar,' 'posting schedule,' 'when should I post,' 'weekly plan,' 'monthly plan,' 'batc"
---
# ls-content-calendar-sms
Stage: `ls-stage-schedule` | Upstream: `vendor/linkedinstudio/blacktwist-social-media-skills/skills/content-calendar-sms/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/blacktwist-social-media-skills/skills/content-calendar-sms/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/schedule/` and record KPI deltas in `kpis/kpis.json`.
