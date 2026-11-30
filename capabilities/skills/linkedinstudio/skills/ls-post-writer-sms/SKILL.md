---
name: ls-post-writer-sms
description: "/linkedinstudio step (draft): When the user wants to write a social media post for LinkedIn, Twitter/X, Threads, Bluesky, Facebook, Instagram, TikTok, Pinterest, or YouTube. Also use when the user mentions 'write a post,' 'draft a post,' 'LinkedIn post,' 'tweet,' 'Threa"
---
# ls-post-writer-sms
Stage: `ls-stage-draft` | Upstream: `vendor/linkedinstudio/blacktwist-social-media-skills/skills/post-writer-sms/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/blacktwist-social-media-skills/skills/post-writer-sms/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/draft/` and record KPI deltas in `kpis/kpis.json`.
