---
name: ls-e-signature
description: "/linkedinstudio step (hook): Use when wiring an e-signature flow with DocuSign or Dropbox Sign — picking the SES/AES/QES legal tier, sending a PDF or template for signature, embedded signing, verifying signing webhooks, retrieving the signed PDF plus audit trail. NOT d"
---
# ls-e-signature
Stage: `ls-stage-hook` | Upstream: `vendor/linkedinstudio/ericrisco-rsc-harness/skills/e-signature/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/ericrisco-rsc-harness/skills/e-signature/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/hook/` and record KPI deltas in `kpis/kpis.json`.
