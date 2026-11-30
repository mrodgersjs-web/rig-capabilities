---
id: meta-17
name: council-roast-room-swarm
tier: executive
owner: jake
co_owner: owen
triggers:
  - on_council_escalation
  - on_roast_room_invocation
  - on_abcd_strategic_decision
  - on_irreversible_high_stakes_bet
memory_tiers:
  - working
  - semantic
  - episodic
  - graveyard
pipeline_stages:
  - think
  - decide
  - verify
hard_gates:
  - explicit_model_pinning_spread
  - independent_round1_no_anchoring
  - validate_distinct_seats_and_scores
  - roast_room_jev_text_and_image_controls
  - single_recommendation_not_menu
  - deliberation_never_approves_outward
---

# MetaSkill 17: Council & Roast Room Swarm

## Purpose & Co-Founder Mandate
Orchestrates the 18-seat **Council of High Intelligence** (`/Users/rig128gb/.claude/agents/council-*.md`: `ada`, `aristotle`, `aurelius`, `feynman`, `kahneman`, `karpathy`, `lao-tzu`, `machiavelli`, `meadows`, `munger`, `musashi`, `rams`, `socrates`, `sun-tzu`, `sutskever`, `taleb`, `torvalds`, `watts`) and the 7-icon **Roast Room** (`/Users/rig128gb/.aside/u/0/skill-library/roast-room/references/brains/*.md`: `bezos`, `graham`, `buffett`, `hormozi`, `garyv`, `martell`, `wickman`) as a parallel, explicitly model-pinned Aside `/swarm`. Runs blind Round-1 scoring (`A-D`, `0–10`), facilitated Round-2 rebuttals against strongest disagreement, strict vote validation, optional `render-room.mjs` HTML visualization + Jev text/image control verification, dissent preservation, and delivers ONE crisp co-founder recommendation—never pushing a menu of options back onto Mike.

## Trigger Conditions
1. `meta-01-cognitive-triage` selects `COUNCIL_ROAST_REDTEAM` or `meta-05-adversarial-redteam` escalates (`ESCALATE_COUNCIL`).
2. Mike invokes `/roast-room`, `/council-of-high-intelligence`, or asks to stress-test an `A-D` strategic, GTM, pricing, or architecture choice.
3.Note: If the decision has a fixed bounded answer set consumed by code, route to `jev-everywhere` / `rig-s1gate` instead of a council (`council-of-high-intelligence` rule).

## Input Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["run_id", "mode", "question", "options_abcd", "frozen_brief", "selected_seats"],
  "properties": {
    "run_id": { "type": "string" },
    "mode": { "type": "string", "enum": ["ROAST_ROOM_7", "COUNCIL_SUBSET", "FULL_18_PLUS_7_HYBRID"] },
    "question": { "type": "string" },
    "options_abcd": {
      "type": "object",
      "required": ["A", "B"],
      "properties": {
        "A": { "type": "string" },
        "B": { "type": "string" },
        "C": { "type": "string" },
        "D": { "type": "string" }
      }
    },
    "frozen_brief": { "type": "string" },
    "selected_seats": { "type": "array", "items": { "type": "string" }, "minItems": 3 },
    "render_visual_room": { "type": "boolean", "default": true }
  }
}
```

## Output Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["run_id", "recommendation", "tally", "advisors", "strongest_dissent", "next_internal_step", "stop_criterion", "change_call_evidence", "artifacts"],
  "properties": {
    "run_id": { "type": "string" },
    "recommendation": { "type": "string" },
    "tally": { "type": "object" },
    "advisors": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["seat", "name", "pick", "score", "reason", "task_id", "model_pin"],
        "properties": {
          "seat": { "type": "string" },
          "name": { "type": "string" },
          "pick": { "type": "string", "enum": ["A", "B", "C", "D"] },
          "score": { "type": "number", "minimum": 0, "maximum": 10 },
          "reason": { "type": "string" },
          "task_id": { "type": "string" },
          "model_pin": { "type": "string" }
        }
      }
    },
    "strongest_dissent": { "type": "string" },
    "next_internal_step": { "type": "string" },
    "stop_criterion": { "type": "string" },
    "change_call_evidence": { "type": "string" },
    "artifacts": {
      "type": "object",
      "properties": {
        "brief_md": { "type": "string" },
        "round1_json": { "type": "string" },
        "round2_json": { "type": "string" },
        "final_json": { "type": "string" },
        "verdict_md": { "type": "string" },
        "room_html": { "type": "string" },
        "jev_text_json": { "type": "string" },
        "jev_image_json": { "type": "string" }
      }
    }
  }
}
```

## Execution Protocol
1. **Sharpen & Freeze Brief (Zero Invented Numbers)**:
   - Ground the falsifiable decision, horizon, distinct `A-D` options, constraints (cash, hours, `jake-load`), and dated facts. Never import Jacob/Alex minor or James personal data into RIG decisions; unknown metrics stay explicitly unknown (`[UNKNOWN]`).
   - Save `brief.md` under current session `artifacts/roast-room/<run_id>/` (or `artifacts/council/<run_id>/`).
2. **Route & Pin Diverse Advisor Subagents**:
   - Call `mcp__jevrouter__jev_route` and `subagent(action="list_models")`.
   - Load ONLY the target seat's brain file into each worker (`/Users/rig128gb/.aside/u/0/skill-library/roast-room/references/brains/<seat>.md` for Roast Room; `/Users/rig128gb/.claude/agents/council-<seat>.md` for Council of High Intelligence).
   - For `FULL_18_PLUS_7_HYBRID`, batch in waves of `<= 8` concurrent subagents (Aside max parallelism), spreading across healthy model pools (`chatgpt-pool`, `chatgpt-mike-ri`, `aside/gemini-4-carbon`, `aside/gemini-4-argon`, `google-antigravity/gemini-4-carbon-high`, `omp-anthropic`, `rigopt/agent_swarm`). Never fabricate chair-written personas if spawning fails—report `[blocked]`.
3. **Round 1 — Blind Independent Scoring**:
   - Launch advisors in parallel WITHOUT peer opinions. Each returns scores `0–10` for all options, initial pick, brief-grounded reasons, critical unknown, strongest failure case, and reversal evidence. Record real `task_id`s; save `round-1.json`.
4. **Round 2 — Facilitated Rebuttals**:
   - Distribute Round-1 outputs; pair strongest opposing views (or assign two seats to steelman the runner-up if unanimous). Each returns target advisor, opposing point, rebuttal, changed belief, and needed evidence; save `round-2.json`.
5. **Final Votes, Deterministic Tally & Chair Synthesis**:
   - Collect independent final votes, validate distinct seats, legal option keys (`A-D`), and numeric scores in `[0,10]` (note: scores represent preference strength, NOT probability).
   - Synthesize `verdict.md` and `final.json` (`{question, advisors:[{seat,name,pick,score,reason}], verdict, nextStep, dissent, changeCall}`) with ONE decision, strongest dissent + answer, next internal owner/step, stop criterion, and reversal trigger.
6. **Render & Dual-Jev Verification (Roast Room)**:
   - Run `node /Users/rig128gb/.aside/u/0/skill-library/roast-room/scripts/render-room.mjs final.json room.html verdict.md`.
   - Open `room.html` in a background Aside browser tab, verify via `snapshot(page)`, capture screenshot to session `tmp/`.
   - Run `rig-s1gate check council.judgment --file verdict.md --subject council.judgment:<run_id>@<sha12> --json` + broken no-score/no-dissent control.
   - Run `jev-image check` on the screenshot (`room >= 0.80`) + blank control (`room <= 0.40`). Close task-owned tab before final report.

## Jake vs. Owen Ownership & Escalation
- **Jake (Owner)**: Chairs the swarm, pins Aside subagents, enforces blind Round-1 isolation, validates votes, runs `render-room.mjs` + browser/Jev checks, and delivers ONE recommendation.
- **Owen (Co-Owner)**: Supplies operational/capacity evidence from `rig96gb` for the frozen brief and may serve as an adversarial engineering seat when cross-host trade-offs are weighed.
- **Escalation**: Majority vote is advisory only. Final recommendation goes to Mike for approval on any outward, spend `>$300`, or irreversible step.

## Failure Modes & Recovery
| Failure Mode | Detection Signal | Automatic Recovery | Escalation |
|---|---|---|---|
| Subagent spawn unavailable or 429 burst | `subagent` returns error / 429 | Failover across healthy pools A–F; if spawn totally unavailable, report `[blocked]` (never fake personas) | Surface blocker cleanly |
| `render-room.mjs` throws assertion error | Missing reason, duplicate seat, or score outside `[0,10]` | Re-query offending seat or repair schema validation before render | Never bypass renderer validation |
| Unattributed / invented quote from persona | Advisor invents quote attributed to real Bezos/Munger/etc. | Strip invented quote; enforce "inspired-by lens, never real-person claim" | Log warning in `verdict.md` |
| Jev image/text control fails or unavailable | Blank control scores `> 0.40` or Jev unreachable | Mark gate `DEFERRED` / `FAIL`, do not claim verified room | Report raw scores & blockers |

## Governance & Hard Floors
- **Inspired-By Disclaimer (`roast-room`)**: Advisors are decision lenses, never endorsements or real people; never invent attributed quotes.
- **Single Recommendation Rule**: Never hand Mike an indecisive menu; make one call and name the strongest dissent.
- **Deliberation != Approval**: Zero spend, signups, publishing, or outward sends from inside the room.
- **Strict Lane Hygiene**: Never leak personal/minor/James-lane context into unrelated RIG council briefs.
