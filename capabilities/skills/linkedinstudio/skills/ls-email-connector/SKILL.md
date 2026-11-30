---
name: ls-email-connector
description: "/linkedinstudio step (draft): Use when wiring server code to send transactional or bulk email via Resend, SendGrid, or Postmark: a provider-agnostic sendEmail() seam, idempotent retries, 100-cap batches with partial failures, transactional-vs-broadcast streams, bounce w"
---
# ls-email-connector
Stage: `ls-stage-draft` | Upstream: `vendor/linkedinstudio/ericrisco-rsc-harness/skills/email-connector/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/ericrisco-rsc-harness/skills/email-connector/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/draft/` and record KPI deltas in `kpis/kpis.json`.
