---
id: meta-05
name: adversarial-redteam
tier: executive
owner: owen
co_owner: jake
triggers:
  - on_low_confidence_irreversible
  - on_high_stakes_architecture
  - on_strategic_pivot
  - on_pre_ship_audit
memory_tiers:
  - working
  - episodic
  - graveyard
pipeline_stages:
  - think
  - decide
  - govern
hard_gates:
  - owen_challenge_mandatory
  - council_escalation_threshold
  - preserve_dissent
  - deliberation_not_outward_approval
---

# MetaSkill 05: Adversarial Redteam

## Purpose & Co-Founder Mandate
Institutionalized pre-execution critique where Owen (`ag_1m73yrcknax6r8frz` on `rig96gb`) acts as adversarial co-founder challenging Jake's assumptions, edge cases, operational fragility, and ROI—and escalates high-stakes strategic, architectural, or multi-option (`A-D`) calls to the 18-seat Council of High Intelligence + 7-icon Roast Room (`meta-17-council-roast-room-swarm`). Prevents confirmation bias, automation theater, and brittle local-only builds before resources are burned.

## Trigger Conditions
1. `meta-04-epistemic-calibrator` returns `REDTEAM_REQUIRED`.
2. Any architectural change affecting core infrastructure (`jake-pai-mcp`, `state.db`, `rig256gb` LiteLLM, `rig96gb` Workforce, `launchd` services).
3. Any strategic decision with competing options (`A-D`), estimated spend `>$100`, or >4 hours of engineering/compute time.
4. Any proposal that resembles a previous `Graveyard` entry.

## Input Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["proposal_id", "jake_plan", "epistemic_report", "stakes_tier"],
  "properties": {
    "proposal_id": { "type": "string" },
    "jake_plan": { "type": "object" },
    "epistemic_report": { "type": "object" },
    "stakes_tier": { "type": "string", "enum": ["tactical_code", "infra_migration", "strategic_ab_cd"] },
    "options": { "type": "array", "items": { "type": "string" } }
  }
}
```

## Output Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["proposal_id", "redteam_verdict", "owen_objections", "council_escalated", "kill_criteria", "required_patches", "strongest_dissent"],
  "properties": {
    "proposal_id": { "type": "string" },
    "redteam_verdict": { "type": "string", "enum": ["SURVIVED", "PATCH_AND_RECHECK", "ESCALATE_COUNCIL", "KILLED"] },
    "owen_objections": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["severity", "claim", "evidence_or_counterexample", "mitigation"],
        "properties": {
          "severity": { "type": "string", "enum": ["blocker", "major", "minor"] },
          "claim": { "type": "string" },
          "evidence_or_counterexample": { "type": "string" },
          "mitigation": { "type": "string" }
        }
      }
    },
    "council_escalated": { "type": "boolean" },
    "council_run_ref": { "type": "string" },
    "kill_criteria": { "type": "array", "items": { "type": "string" } },
    "required_patches": { "type": "array", "items": { "type": "string" } },
    "strongest_dissent": { "type": "string" }
  }
}
```

## Execution Protocol
1. **Freeze the Adversarial Brief**:
   - Package `jake_plan`, `epistemic_report` (facts vs. assumptions vs. unknowns), constraints (cash, capacity via `jake-load`, deadline), and `Graveyard` hits into an immutable brief.
2. **Layer 1 Red-Team — Owen Challenge (via Autark Bridge)**:
   - Dispatch challenge prompt to Owen via `/Users/rig128gb/.rig/bin/jake-owen send "<structured redteam brief>"` (target chat `ch_1m78pfsw0vy2sqpbf`, Owen `ag_1m73yrcknax6r8frz`).
   - Require Owen to attack: (a) hidden single points of failure, (b) fake waiting / serial bottlenecks, (c) automation theater (no real consumer), (d) `rig96gb` / `rig256gb` resource contention, and (e) misalignment with `JAKE_DIRECTION.md` §1–§5.
   - If Owen's Autark bridge (`127.0.0.1:47811/rpc`) is down/unreachable, spawn an independent adversarial subagent pinned to a *different* model family than Jake's planner (e.g., if planner is Gemini, red-team on `openai-codex/gpt-6.2-astra` or `anthropic/claude-opus-5-5`) and mark `owen_bridge_offline: true`.
3. **Layer 2 Escalation — Council & Roast Room Swarm**:
   - If `stakes_tier == "strategic_ab_cd"` OR `owen_objections` contains an unresolved `blocker` on direction/offer/architecture, invoke `meta-17-council-roast-room-swarm` to run parallel independent advisor seats + facilitated rebuttal.
4. **Synthesize Kill Criteria & Patch Plan**:
   - Convert every valid `blocker` or `major` objection into either a concrete `required_patch` on `meta-02` DAG or a falsifiable `kill_criterion` (`"Stop if X fails after Y tries"`).
   - If the plan cannot survive its own counterexample, set `redteam_verdict: "KILLED"` and write a `Graveyard` entry via `meta-09-episodic-consolidator` so the dead end is never retried blindly.

## Jake vs. Owen Ownership & Escalation
- **Owen (Owner)**: Owns primary adversarial critique, failure-case invention, and operational stress-testing against `rig96gb` realities.
- **Jake (Co-Owner)**: Owns brief preparation, model-diverse fallback if Autark bridge is down, `meta-17` Council orchestration, and final patch integration.
- **Escalation**: Unresolved `blocker` disagreements between Jake and Owen escalate to `meta-17` Council/Roast Room for structured A-D scoring, then to Mike with ONE clear recommendation and the strongest dissent preserved.

## Failure Modes & Recovery
| Failure Mode | Detection Signal | Automatic Recovery | Escalation |
|---|---|---|---|
| Autark bridge down / Owen unresponsive | `jake-owen status` fails or no reply within window | Spawn independent cross-model Goldfish red-team subagent in Aside | Log bridge outage via `meta-15` |
| Groupthink / rubber-stamp critique | Zero objections on complex/risky plan | Force steelman counter-thesis (`council-munger`, `council-taleb`, `buffett`) | Trigger `meta-17` |
| Council outputs a menu of options without a call | Output lacks single recommendation | Enforce `council-of-high-intelligence` rule: "Give the recommendation, not the minutes" | Reject synthesis until single call made |
| Red-team treated as outward permission | Agent attempts outward send after `SURVIVED` | Enforce `roast-room` / `gate_d_request` rule: deliberation never authorizes outward action | Hold at Gate-D |

## Governance & Hard Floors
- **Deliberation != Approval (`council-of-high-intelligence`)**: Surviving red-team NEVER authorizes spending `>$300`, sending outward messages, or mutating credentials.
- **Cross-Model Independence**: Red-team subagents must not share the exact same model family/session context as the author when running locally.
- **Honest Dissent Preservation**: Strongest opposing argument must remain visible in the output contract, never buried.
- **Anti-Automation Theater (`MIKE_MODEL.md` §5)**: Kill any proposed cron/routine/bot that lacks a real input and a real downstream consumer.
