---
name: ls-chatbot
description: "/linkedinstudio step (loop): Use when a support or sales bot on a live website must behave: persona/system prompt, grounding so it cannot invent prices or policy, jailbreak and injection defense, the human handoff, launch metrics and kill switch. NOT the agent loop or "
---
# ls-chatbot
Stage: `ls-stage-loop` | Upstream: `vendor/linkedinstudio/ericrisco-rsc-harness/skills/chatbot/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/ericrisco-rsc-harness/skills/chatbot/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/loop/` and record KPI deltas in `kpis/kpis.json`.
