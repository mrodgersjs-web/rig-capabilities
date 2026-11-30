---
name: ls-ads-setup
description: "/linkedinstudio step (profile): Set up a paid-media client, account, data-source, privacy, and mutation-guardrail profile for Claude Ads. Use for onboarding, initial configuration, API tokens or credential profiles, environment-variable or keychain setup, connecting expor"
---
# ls-ads-setup
Stage: `ls-stage-profile` | Upstream: `vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-setup/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/AgriciDaniel-claude-ads/skills/ads-setup/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/profile/` and record KPI deltas in `kpis/kpis.json`.
