---
name: ls-ads-audit
description: "/linkedinstudio step (ads): Run a source-grounded paid-advertising audit for one or more of Google, Meta, YouTube, LinkedIn, TikTok, Microsoft, Apple, Amazon, Reddit, Pinterest, Snapchat, and X. Use for full ad checks, account health reviews, paid-media diagnostics, p"
---
# ls-ads-audit
Stage: `ls-stage-ads` | Upstream: `vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-audit/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-audit/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/ads/` and record KPI deltas in `kpis/kpis.json`.
