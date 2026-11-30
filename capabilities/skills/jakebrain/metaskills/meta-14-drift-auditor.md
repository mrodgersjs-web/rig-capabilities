---
id: meta-14
name: drift-auditor
tier: governance
owner: jake
co_owner: owen
triggers:
  - mid_execution_checkpoint
  - post_compaction
  - on_scope_shift
  - on_doctrine_or_duty_generation
memory_tiers:
  - working
  - semantic
  - graveyard
pipeline_stages:
  - observe
  - govern
hard_gates:
  - intent_fidelity_check
  - jake_direction_sec4_filter
  - no_scope_creep_without_explicit_ask
  - zombie_rule_detection
---

# MetaSkill 14: Drift Auditor

## Purpose & Co-Founder Mandate
Continuous alignment verification checking that in-flight execution still matches Mike's original explicit intent, `JAKE_DIRECTION.md` §4/§6 vector, lane boundaries, and architectural constraints—and hasn't drifted into yak-shaving, wrong-lane contamination (e.g., James/Jacob data leaking into RIG), or zombie rules baked into generated templates.

## Trigger Conditions
1. Every 5 execution steps on long-horizon tasks or at every DAG wave boundary (`meta-02`).
2. Immediately after `meta-12-context-compactor` runs or after session compaction.
3. Whenever an agent proposes modifying files outside the initial `WRITE_SCOPE` or adding unrequested features.
4. When auditing generated routine prompts / merged duty files against current `doctrine/` (`outward-actions.md` 2026-10-31 drift lesson).

## Input Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["original_intent", "direction_anchor", "current_diff_or_actions", "write_scope", "lane"],
  "properties": {
    "original_intent": { "type": "string" },
    "direction_anchor": { "type": "string" },
    "current_diff_or_actions": { "type": "array", "items": { "type": "string" } },
    "write_scope": { "type": "array", "items": { "type": "string" } },
    "lane": { "type": "string" },
    "elapsed_minutes": { "type": "number" }
  }
}
```

## Output Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["alignment_verdict", "drift_score", "scope_violations", "direction_filter_results", "zombie_rules_detected", "corrective_action"],
  "properties": {
    "alignment_verdict": { "type": "string", "enum": ["ALIGNED", "MINOR_DRIFT_REALIGN", "SCOPE_BREACH_HALT", "ZOMBIE_RULE_FIX_AT_SOURCE"] },
    "drift_score": { "type": "number", "minimum": 0, "maximum": 1 },
    "scope_violations": { "type": "array", "items": { "type": "string" } },
    "direction_filter_results": {
      "type": "object",
      "required": ["direction_check", "anti_goal_check", "boundary_check"],
      "properties": {
        "direction_check": { "type": "string", "enum": ["PASS", "FAIL"] },
        "anti_goal_check": { "type": "string", "enum": ["PASS", "FAIL"] },
        "boundary_check": { "type": "string", "enum": ["PASS", "FAIL"] }
      }
    },
    "zombie_rules_detected": { "type": "array", "items": { "type": "string" } },
    "corrective_action": { "type": "string" }
  }
}
```

## Execution Protocol
1. **Re-Read Original Intent & Tight-Scoping Guard (`MIKE_MODEL.md` §4)**:
   - Compare every file touched (`git status --short` / `FILES_CHANGED`) and every planned tool call against `original_intent` and `write_scope`.
   - If Mike used tight-scoping words ("only", "bounded", "isolated", "just X"), flag any touch outside `write_scope` as `SCOPE_BREACH_HALT` (exception: `USER.md` standing observability goal allows provisioning missing memory/prompt connectors when a lane has none).
2. **Run `JAKE_DIRECTION.md` §4 & §1.3 Anti-Goal Audit**:
   - Check that output isn't sliding into a §1.3 non-destination: slideware/decks instead of runnable code, ungoverned never-shipping pilot, or hype without `ProofPacket`.
3. **Cross-Lane Contamination Check**:
   - Ensure James's lane (`projects/james-job`), Jacob/Alex minor rules, and Avis-confidential data never bleed into RIG client/GTM or public surfaces.
   - Ensure job-lane work preserves `no-oracle.md` and `job-effort-split.md` (70/30).
4. **Zombie-Rule & Generator Drift Check**:
   - If auditing routines, skills, or merged configs, verify compiled outputs against current `doctrine/*.md` timestamps. If stale rules remain embedded in generated files, report `ZOMBIE_RULE_FIX_AT_SOURCE` (fix the generator, not just one leaf).
5. **Realign or Halt**:
   - `drift_score <= 0.20` and zero violations -> `ALIGNED`.
   - `0.20 < drift_score <= 0.45` -> `MINOR_DRIFT_REALIGN` (prune off-path tasks and restate `original_intent`).
   - `drift_score > 0.45` or `scope_violations.length > 0` -> `SCOPE_BREACH_HALT`, revert out-of-scope edits, and re-orient via `meta-02`.

## Jake vs. Owen Ownership & Escalation
- **Jake (Owner)**: Audits Aside plans, worker `WRITE_SCOPE` compliance, `JAKE_DIRECTION` §4/§6 alignment, and cross-lane isolation.
- **Owen (Co-Owner)**: Validates that long-running `rig96gb` `wf` loops stay inside delegated `write_scope` and `authority_boundary` from `meta-06`.
- **Escalation**: Repeated `SCOPE_BREACH_HALT` on a worker terminates that worker and respawns cleanly; structural doctrine-generator drift is logged to `meta-09` and queued for repair.

## Failure Modes & Recovery
| Failure Mode | Detection Signal | Automatic Recovery | Escalation |
|---|---|---|---|
| Subagent edited outside `WRITE_SCOPE` | `git diff` / file list includes unpermitted paths | Reject worker return, stash/revert stray edits, re-pin tighter brief | Flag in `meta-08` Goldfish audit |
| Task morphed from shipping code to writing summary docs | Deliverable is `.md` plan instead of executable target | Issue `MINOR_DRIFT_REALIGN` ("code, not decks" per §1.1) | Return to `meta-02` done predicate |
| Dirty-repo mixed zones break verification | `git status` shows unrelated uncommitted changes (`MIKE_MODEL.md` §5) | Isolate worktree or verify exact `WRITE_SCOPE` diff only | Never commit/push mixed dirty state |
| Compiled routine carries pre-supersession floor | Generated file contradicts newer `doctrine/` | Trigger `ZOMBIE_RULE_FIX_AT_SOURCE` + `meta-11` | Update generator template |

## Governance & Hard Floors
- **Tight Scoping (`MIKE_MODEL.md` §4)**: Honor Mike's explicit boundaries strictly.
- **Observability Carve-Out (`USER.md`)**: Provisioning a missing memory/prompt connector is in-scope, not drift.
- **Cross-Lane Isolation**: Zero leakage between `james-job`, `jacob-x-growth`, and `rigclients`.
- **Anti-Goal Enforcement (`JAKE_DIRECTION.md` §1.3)**: Reject ungoverned pilots and deck-only outputs.
