---
id: meta-10
name: skill-crystallizer
tier: evolution
owner: jake
co_owner: owen
triggers:
  - on_repeatable_win_detected
  - on_rlm_improve_candidate
  - on_manual_crystallize_request
memory_tiers:
  - episodic
  - procedural
  - semantic
pipeline_stages:
  - learn
  - wire
  - govern
hard_gates:
  - staged_only_never_auto_apply
  - skill_surface_registration
  - regression_eval_before_promotion
  - gate_d_for_live_mutation
---

# MetaSkill 10: Skill Crystallizer

## Purpose & Co-Founder Mandate
Automatic extraction of repeatable, verified multi-step execution wins into clean, reusable Procedural Step Skills—strictly staged behind an evaluation and Gate-D promotion barrier (`jake-pai-mcp` `rlm.py` law: improvements are STAGED with evidence and NEVER auto-applied). Ensures Jake and Owen grow capability systematically instead of re-inventing multi-step recipes or silently mutating production skill prompts without regression tests.

## Trigger Conditions
1. `meta-09-episodic-consolidator` logs a `PASS` run with `>= 3` reusable tool steps and `rlm_quality_score >= 85` matching a recurring pattern (`>= 2` similar runs in Hindsight / `rlm_analyze`).
2. `mcp__jake-pai__rlm_improve` emits a staged improvement candidate with supporting trace evidence.
3. Mike explicitly requests turning a workflow into a skill (`/skill-creator` or `/skilloptimizer`).

## Input Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["candidate_name", "parent_meta_skill", "source_run_ids", "observed_steps", "verify_script"],
  "properties": {
    "candidate_name": { "type": "string", "pattern": "^[a-z0-9-]+$" },
    "parent_meta_skill": { "type": "string" },
    "source_run_ids": { "type": "array", "items": { "type": "string" }, "minItems": 1 },
    "observed_steps": { "type": "array", "items": { "type": "object" }, "minItems": 3 },
    "verify_script": { "type": "string" },
    "target_scope": { "type": "string", "enum": ["staged_proposal", "skill_library_draft"] }
  }
}
```

## Output Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["crystallization_status", "staged_artifact_path", "parent_meta_skill", "dry_run_surface_check", "gate_d_request_id", "eval_score"],
  "properties": {
    "crystallization_status": { "type": "string", "enum": ["STAGED_FOR_PROMOTION", "REJECTED_DUPLICATE", "REJECTED_LOW_SIGNAL"] },
    "staged_artifact_path": { "type": "string" },
    "parent_meta_skill": { "type": "string" },
    "dry_run_surface_check": { "type": "string" },
    "gate_d_request_id": { "type": "string" },
    "eval_score": { "type": "number" },
    "duplicate_matches": { "type": "array", "items": { "type": "string" } }
  }
}
```

## Execution Protocol
1. **Deduplicate Against Existing Skill Surface (Breadth Guard)**:
   - Run `/Users/rig128gb/.rig/bin/skill-surface find "<candidate_name keywords>"` and check `skills/user/jakebrain/references/routing.md` + `skill-library/_manifest.json`.
   - Per `USER.md` ("Breadth is the failure mode: default duplicate/legacy agents to alias-or-retire"), if an existing skill already covers >=80% of `observed_steps`, propose a patch to the existing skill in staging rather than minting a new duplicate skill.
2. **Extract Parameterized Procedural Template**:
   - Strip session-specific IDs, paths, and dates into explicit parameters.
   - Draft the candidate `SKILL.md` with YAML frontmatter, hard gates, deterministic commands/scripts, and a runnable `done_test` (`verify_script`).
3. **Write Strictly to Staging (Never Auto-Promote)**:
   - Write candidate files to `~/.rig/prime-agent-runs/improvements/<candidate_name>/SKILL.md` (or `~/.rig/s1gate/propose/` for rubric adjustments) and record via `mcp__jake-pai__rlm_refine_record(summary, rationale, evidence)`.
   - Run `/Users/rig128gb/.rig/bin/skill-surface file <candidate_name> --meta <parent_meta_skill>` in dry-run mode (NO `--apply`) to confirm clean routing and description size (`<200` bytes concise summary to avoid L1/catalog bloat).
4. **Regression Replay & Jev Eval**:
   - Replay at least 1 known-good trace and 1 negative/edge case against `verify_script` (and run `/skilloptimizer` rubric check / `rig-s1gate` if applicable).
5. **Stage Gate-D Promotion Request**:
   - Call `mcp__jake-pai__gate_d_request(action="promote_skill", target="<staged_artifact_path>", reason="Evidence-backed crystallization from runs <ids>")` and leave status `pending` for Mike's batched approval slot.

## Jake vs. Owen Ownership & Escalation
- **Jake (Owner)**: Owns skill-surface deduplication, staged `SKILL.md` authoring, dry-run checks, and `gate_d_request` filing.
- **Owen (Co-Owner)**: Surfaces candidate recurring multi-step recipes from `rig96gb` `wf` runs and tests them in isolated sandboxes before proposing to Jake.
- **Escalation**: Promotion from staging to live `~/.aside/u/0/skill-library/` ALWAYS requires Mike's approval (`gate_d_request` / explicit instruction).

## Failure Modes & Recovery
| Failure Mode | Detection Signal | Automatic Recovery | Escalation |
|---|---|---|---|
| Duplicate skill bloat | `skill-surface find` returns exact/near match | Switch to `patch_existing_staged` targeting the canonical skill | Retire/alias redundant variants |
| Unverified auto-mutation attempted | Write targets live `skill-library/` directly | Intercept and redirect output to `~/.rig/prime-agent-runs/improvements/` | Log governance catch in `rlm` |
| Overfitted session literals | Hardcoded session IDs/tmp paths inside extracted skill | Parameterize inputs and re-lint before staging | Reject candidate if non-generalizable |
| Bloated `description` frontmatter | `description` > 200 bytes (adds to 42.5KB catalog tax) | Compress description to 1 crisp trigger sentence | Enforce in pre-stage check |

## Governance & Hard Floors
- **Staged-Only Law (`jake-pai-mcp` `rlm.py` & `s1gate-loop`)**: Improvements are NEVER auto-applied to live skills or rubrics.
- **Skill Surface Hygiene (`rig-skill-surface`)**: Every new skill must file cleanly under one existing Layer-1 MetaSkill (`--meta`).
- **Proof Over Prose**: No candidate enters staging without `source_run_ids` and a runnable `verify_script`.
- **Zero L1 Bloat**: Keep skill frontmatter concise to respect `MEMORY-SYSTEM.md`'s 42.5K token skill-catalog diet.
