---
name: ls-social-media-context-sms
description: "/linkedinstudio step (voice): When the user wants to set up or update their social media profile, voice, audience, content pillars, or platform preferences. Also use when the user mentions 'set up context,' 'my voice,' 'my audience,' 'content pillars,' 'brand voice,' 'w"
---
# ls-social-media-context-sms
Stage: `ls-stage-voice` | Upstream: `vendor/linkedinstudio/blacktwist-social-media-skills/skills/social-media-context-sms/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/blacktwist-social-media-skills/skills/social-media-context-sms/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/voice/` and record KPI deltas in `kpis/kpis.json`.
