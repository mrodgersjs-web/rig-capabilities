---
name: ls-comment-mining
description: "/linkedinstudio step (voice): Use when the user wants to mine comments and replies for audience reactions, customer language, questions, objections, complaints, product ideas, buying intent, sentiment, or voice-of-customer insights from public social posts and videos."
---
# ls-comment-mining
Stage: `ls-stage-voice` | Upstream: `vendor/linkedinstudio/ScrapeCreators-social-media-research-skills/skills/comment-mining/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/ScrapeCreators-social-media-research-skills/skills/comment-mining/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/voice/` and record KPI deltas in `kpis/kpis.json`.
