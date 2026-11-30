---
name: ls-performance-analyzer-sms
description: "/linkedinstudio step (engage): When the user wants to analyze how their social media posts are performing. Also use when the user mentions 'analytics,' 'performance,' 'how did my posts do,' 'engagement,' 'impressions,' 'what's working,' 'post metrics,' 'my best posts,' o"
---
# ls-performance-analyzer-sms
Stage: `ls-stage-engage` | Upstream: `vendor/linkedinstudio/blacktwist-social-media-skills/skills/performance-analyzer-sms/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/blacktwist-social-media-skills/skills/performance-analyzer-sms/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/engage/` and record KPI deltas in `kpis/kpis.json`.
