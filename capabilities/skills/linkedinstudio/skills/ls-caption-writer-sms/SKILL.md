---
name: ls-caption-writer-sms
description: "/linkedinstudio step (draft): When the user wants to write a caption for a visual-first social media post on Facebook, Instagram, TikTok, Pinterest, or YouTube. Also use when the user mentions 'caption,' 'Instagram caption,' 'IG caption,' 'Reels caption,' 'TikTok captio"
---
# ls-caption-writer-sms
Stage: `ls-stage-draft` | Upstream: `vendor/linkedinstudio/blacktwist-social-media-skills/skills/caption-writer-sms/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/blacktwist-social-media-skills/skills/caption-writer-sms/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/draft/` and record KPI deltas in `kpis/kpis.json`.
