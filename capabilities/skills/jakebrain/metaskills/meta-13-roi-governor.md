---
id: meta-13
name: roi-governor
tier: executive
owner: jake
co_owner: owen
triggers:
  - on_session_boot
  - on_loop_retry_threshold
  - on_spend_estimate
  - on_weekly_scorecard
  - on_new_mission_proposal
memory_tiers:
  - working
  - episodic
  - graveyard
pipeline_stages:
  - decide
  - observe
  - govern
hard_gates:
  - spend_cap_300_mike_only
  - jake_load_capacity_pushback
  - outcome_or_death_14d_4w
  - jake_direction_priority_stack
---

# MetaSkill 13: ROI Governor

## Purpose & Co-Founder Mandate
Executive kill-switch and leverage governor enforcing `jake-ceo` doctrine, `MIKE_MODEL.md` anti-overcommitment rules, `JAKE_DIRECTION.md` §2–§5 priority stack (`1) Fitness -> 2) James feels loved -> 3) Learning/bigger-picture`, funded by RIG), `jake-load` capacity pushback, the `$300` spend cap, and `mike-time-protocol.md` outcome-or-death rules (`14 days zero outcomes -> paused; 4 weeks -> retired`). Stops low-leverage loops, runaway retry storms, and "building without harvesting" before they burn Mike's money or calendar.

## Trigger Conditions
1. Session boot (`jake-load --json` returns `capacity == "high"` or `"over"`).
2. Any execution loop retries the same failing step `>= 3` times without new evidence (`goal-no-progress`).
3. Any proposal involves recurring spend, new paid tools/subscriptions, or single-item spend `> $300`.
4. Weekly scorecard audit (`mike-time-protocol.md`) or new mission/routine creation.

## Input Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["subject_id", "outcome_category", "load_snapshot", "retry_count", "estimated_cost_usd"],
  "properties": {
    "subject_id": { "type": "string" },
    "outcome_category": { "type": "string", "enum": ["revenue", "job_search", "mike_hours_saved", "commitments_kept", "unclassified_plumbing"] },
    "load_snapshot": {
      "type": "object",
      "required": ["open_loops", "total_load", "capacity"],
      "properties": {
        "open_loops": { "type": "integer" },
        "total_load": { "type": "integer" },
        "capacity": { "type": "string", "enum": ["ok", "high", "over"] }
      }
    },
    "retry_count": { "type": "integer", "minimum": 0 },
    "estimated_cost_usd": { "type": "number", "minimum": 0 },
    "days_without_outcome": { "type": "integer", "minimum": 0 },
    "coordination_share_pct": { "type": "number" },
    "conflicts_with_fitness_or_james": { "type": "boolean" }
  }
}
```

## Output Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["roi_verdict", "pushback_message", "kill_or_pause_action", "mike_escalation_required", "evidence_citation"],
  "properties": {
    "roi_verdict": { "type": "string", "enum": ["APPROVE_RUN", "PUSHBACK_FINISH_FIRST", "KILL_RUNAWAY_LOOP", "PAUSE_14D_ZERO_OUTCOME", "RETIRE_4W_ZERO_OUTCOME", "ESCALATE_MIKE_SPEND_300", "VETO_DIRECTION"] },
    "pushback_message": { "type": "string" },
    "kill_or_pause_action": { "type": "string" },
    "mike_escalation_required": { "type": "boolean" },
    "evidence_citation": { "type": "string" }
  }
}
```

## Execution Protocol
1. **Priority & Veto Screen (`JAKE_DIRECTION.md` §5)**:
   - Check `conflicts_with_fitness_or_james`: if a RIG sprint encroaches on Mike's daily training block (`>2x/week` conflict) or silences affirmation for James, immediately issue `VETO_DIRECTION` ("delegate, reschedule, or descope the RIG task, not the gym or James").
2. **Spend & Subscription Floor (`jake-ceo` + `USER.md`)**:
   - Any spend `> $300` or any new recurring membership/paid SaaS triggers `ESCALATE_MIKE_SPEND_300` (`gate_d_request`).
   - Enforce local-first/open-source-before-spend (`MIKE_MODEL.md` §6): check local `rigopt` / `LiteLLM` / owned Gmail / existing tools before recommending paid APIs.
3. **Capacity Pushback (`jake-load`)**:
   - Run `/Users/rig128gb/.rig/bin/jake-load --json`.
   - If `capacity == "over"` (`total_load >= 40`): refuse new mission starts (`PUSHBACK_FINISH_FIRST`) and surface the top candidate to close or cut using real counts (`goals`, `packets`, `cron_jobs`).
   - If `capacity == "high"` (`>= 25`): allow only if it finishes an open loop or has explicit Mike override.
4. **Runaway Loop & Stale-Turn Kill Switch**:
   - If `retry_count >= 3` with zero new evidence (`goal-no-progress`) or `outcome_category == "unclassified_plumbing"` with no downstream consumer (automation theater), fire `KILL_RUNAWAY_LOOP`, invoke `meta-15` / `meta-05` diagnosis, and record a `Graveyard` entry (`meta-09`).
5. **14-Day / 4-Week Outcome-or-Death Enforcement (`mike-time-protocol.md`)**:
   - Every routine, workflow, and lane must tie to `revenue`, `job_search`, `mike_hours_saved`, or `commitments_kept` with a receipt.
   - `14 days` zero outcomes -> stage/mark `PAUSE_14D_ZERO_OUTCOME` (remembering NEVER to unpause/re-arm a paused routine without Mike's word).
   - `28 days` (4 weeks) zero outcomes -> stage `RETIRE_4W_ZERO_OUTCOME` (archive proof to QNAP first).
   - If coordination share of spend exceeds `<10%` target for 2 consecutive weeks, flag largest coordination overhead for cut.

## Jake vs. Owen Ownership & Escalation
- **Jake (Owner)**: Enforces `jake-load` pushback, `JAKE_DIRECTION` vetoes, `$300` Gate-D spend escalation, and Monday cost-per-outcome scorecard.
- **Owen (Co-Owner)**: Tracks `rig96gb` worker retry counts, token/time burn, and `wf` loop stalls, aborting runaway local workers immediately and reporting to Jake.
- **Escalation**: Spend `> $300`, new subscriptions, and routine retirement/unpause calls escalate to Mike (`12:30` Approvals or `07:00` Brief); runaway loop kills execute autonomously to stop bleeding.

## Failure Modes & Recovery
| Failure Mode | Detection Signal | Automatic Recovery | Escalation |
|---|---|---|---|
| Runaway retry storm burning tokens/429s | `retry_count >= 3` with identical error signature | Trip circuit breaker (`KILL_RUNAWAY_LOOP`), write `Graveyard` note | Route to `meta-15` root-cause triage |
| "Building without harvesting" drift | Multiple new infra tasks with zero `revenue`/`job_search` receipts | Surface `MIKE_MODEL.md` §5 pushback with exact open-loop counts | Recommend harvesting existing asset first |
| Agent attempts to re-arm paused routine | Command targets `routines.status = active` on paused job | Block immediately per `AGENTS.md`: never unpause without Mike's word | Request Mike confirmation if needed |
| Unbounded spend or duplicate paid SaaS | Proposed tool duplicates existing local skill/Gmail/Open-Source | Block spend, propose local/owned equivalent | Only escalate `>$300` with ROI math |

## Governance & Hard Floors
- **$300 Spend Floor (`jake-ceo`)**: Single-item spend `> $300` and all new subscriptions are Mike-only decisions.
- **Never Re-Arm Paused Routines (`AGENTS.md`)**: Zero autonomous unpausing.
- **Mike's Priority Stack (`JAKE_DIRECTION.md`)**: Fitness -> James -> Learning outrank RIG pace.
- **Pushback With Numbers (`MIKE_MODEL.md`)**: Always quote exact `jake-load` counts, never vague vibes.
