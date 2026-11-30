---
name: ls-calendar-scheduling
description: "/linkedinstudio step (schedule): Use when a product needs a booking surface — a pick-a-slot page, a Cal.com/Calendly embed, or real availability plus the confirmed meeting written to Google/Outlook — or when fixing double-booking, DST drift, or orphaned reschedule events. "
---
# ls-calendar-scheduling
Stage: `ls-stage-schedule` | Upstream: `vendor/linkedinstudio/ericrisco-rsc-harness/skills/calendar-scheduling/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/ericrisco-rsc-harness/skills/calendar-scheduling/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/schedule/` and record KPI deltas in `kpis/kpis.json`.
