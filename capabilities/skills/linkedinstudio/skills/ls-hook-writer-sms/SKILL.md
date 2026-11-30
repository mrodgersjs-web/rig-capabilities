---
name: ls-hook-writer-sms
description: "/linkedinstudio step (hook): When the user wants help writing opening lines, hooks, first sentences, video hooks, thumbnails titles, or pin titles that grab attention. Also use when the user mentions 'hook,' 'opening line,' 'first line,' 'scroll stopper,' 'attention gr"
---
# ls-hook-writer-sms
Stage: `ls-stage-hook` | Upstream: `vendor/linkedinstudio/blacktwist-social-media-skills/skills/hook-writer-sms/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/blacktwist-social-media-skills/skills/hook-writer-sms/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/hook/` and record KPI deltas in `kpis/kpis.json`.
