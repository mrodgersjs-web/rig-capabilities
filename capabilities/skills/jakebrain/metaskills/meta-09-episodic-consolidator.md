---
id: meta-09
name: episodic-consolidator
tier: memory
owner: jake
co_owner: owen
triggers:
  - post_task_completion
  - post_task_failure
  - on_session_close
  - on_graveyard_dead_end
memory_tiers:
  - working
  - episodic
  - semantic
  - graveyard
pipeline_stages:
  - memory
  - learn
hard_gates:
  - write_receipt_mandatory
  - aside_memory_lint_preflight_postflight
  - single_writer_per_page
  - never_append_history_to_l1
---

# MetaSkill 09: Episodic Consolidator

## Purpose & Co-Founder Mandate
Post-task distillation of raw execution transcripts, command receipts, and failures into compact episodic records, `Graveyard` dead-ends (failed approaches we must never repeat), and durable Semantic Graph edges—with mandatory write receipts. Enforces `MEMORY-SYSTEM.md`'s "no remembering without a receipt" law: a lesson is not learned until it is written to the owning page, its absolute path and heading are printed, and the written region is re-read via `read_file` to verify persistence.

## Trigger Conditions
1. Every task reaching terminal state (`VERIFIED_COMPLETE`, `KILLED`, or `BLOCKED`) after `meta-08` or `meta-05`.
2. Session close (`jake-session-end` / `meta-18` teardown hook).
3. Any failed experiment, `rigrescue` fault root cause, or `meta-05` killed proposal (writes to `Graveyard`).

## Input Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["run_id", "task_summary", "outcome", "evidence_refs", "lessons", "dead_ends"],
  "properties": {
    "run_id": { "type": "string" },
    "task_summary": { "type": "string" },
    "outcome": { "type": "string", "enum": ["PASS", "FAIL", "BLOCKED", "KILLED"] },
    "evidence_refs": { "type": "array", "items": { "type": "string" } },
    "lessons": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["claim", "owning_page", "category", "observed_date"],
        "properties": {
          "claim": { "type": "string" },
          "owning_page": { "type": "string" },
          "category": { "type": "string", "enum": ["projects", "concepts", "agent", "people", "users", "doctrine", "social", "sites"] },
          "observed_date": { "type": "string" }
        }
      }
    },
    "dead_ends": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["pattern", "why_it_failed", "fix_or_avoidance"],
        "properties": {
          "pattern": { "type": "string" },
          "why_it_failed": { "type": "string" },
          "fix_or_avoidance": { "type": "string" }
        }
      }
    },
    "rlm_quality_score": { "type": "number", "minimum": 0, "maximum": 100 }
  }
}
```

## Output Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["consolidated_at", "write_receipts", "graveyard_entries_added", "rlm_run_sealed", "lint_findings_after"],
  "properties": {
    "consolidated_at": { "type": "string", "format": "date-time" },
    "write_receipts": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["target", "heading", "status", "reread_verified", "receipt_line"],
        "properties": {
          "target": { "type": "string" },
          "heading": { "type": "string" },
          "status": { "type": "string", "enum": ["WROTE", "SKIPPED_NO_CHANGE", "FAILED"] },
          "reread_verified": { "type": "boolean" },
          "receipt_line": { "type": "string" }
        }
      }
    },
    "graveyard_entries_added": { "type": "integer" },
    "rlm_run_sealed": { "type": "boolean" },
    "lint_findings_after": { "type": "integer" }
  }
}
```

## Execution Protocol
1. **Seal RLM Execution Trace**:
   - Call `mcp__jake-pai__rlm_run_finish(run_id, quality_score, improvement_opportunities)` using an honest `0–100` score backed by `meta-08` evidence.
2. **Persist Episodic & Graveyard Records in JakeBrain + Hindsight**:
   - Write compact episode summary and every `dead_ends` record into JakeBrain runtime via `/Users/rig128gb/.rig/bin/jakebrain record-episode` / `record-graveyard` (SQLite `/Users/rig128gb/.aside/u/0/data/jakebrain/state.db`) with idempotency key (`run_id`).
   - Post bulk episodic trace to Hindsight (`http://192.168.68.53:8890`, bank `jake`) so raw logs stay out of L1 prompts.
3. **Update Owning Semantic Pages (Linted & Re-Read)**:
   - For each durable lesson (`lessons[]`):
     - Never write durable history into `memory/USER.md` or `memory/MEMORY.md` `## History` (L1 is an index only, `<= 3,000` combined tokens).
     - Run pre-flight lint: `~/.rig/bin/aside-memory-lint --only <page> --json` and inspect the **finding count** (never rely on exit code alone).
     - Read the target region first, edit with exact `observed_date`, and verify the edit landed in the intended section (not below an unrelated `## History` divider).
     - Run post-flight lint and re-read the edited region with `read_file`.
     - Emit exact receipt: `WROTE <YYYY-MM-DD HH:MM TZ> <path> ## <Heading> - re-read OK`.
4. **Update RIG Memory OS (When Explicit User Correction / Durable Rule)**:
   - Call `rig_memory_os` `memory.write_knowledge` with `reference`, `expected_sha256`, and `idempotency_key`; wait for write receipt before claiming saved.
5. **Check Crystallization Eligibility**:
   - If the run represents a repeatable multi-step win (`>= 3` steps, `outcome == "PASS"`), trigger `meta-10-skill-crystallizer` candidate extraction.

## Jake vs. Owen Ownership & Escalation
- **Jake (Owner)**: Owns Aside semantic page writes, `aside-memory-lint`, `rig_memory_os` writes, `rlm_run_finish`, and Hindsight episodic ingestion.
- **Owen (Co-Owner)**: Supplies structured post-run failure logs and `wf` execution durations to Jake for consolidation; Owen never directly edits Aside's L1 `MEMORY.md` / `USER.md`.
- **Escalation**: If `aside-memory-lint` finding count increases after a write or `reread_verified == false`, revert/fix the edit immediately before closing the turn.

## Failure Modes & Recovery
| Failure Mode | Detection Signal | Automatic Recovery | Escalation |
|---|---|---|---|
| `aside-memory-lint` returns exit 0 with >0 findings | JSON `findings` array non-empty despite exit 0 | Inspect JSON `findings` count directly; fix structural issue (e.g., missing date, broken heading) | Refuse to close until delta `<= 0` |
| Edit landed under wrong heading in long file | Re-read shows text after `## History` instead of `## Current` | Revert and apply targeted edit anchored to exact section header | Verify with `read_file` |
| Duplicate episode appended on retry | Same `run_id` written twice | Enforce `run_id` idempotency key in JakeBrain SQLite and `memory.write_knowledge` | Deduplicate before emit |
| Claimed "saved" while `rig_memory_os` pending | Write call errored or returned pending | Report `pending/unavailable` accurately; retry next turn | Never emit false receipt |

## Governance & Hard Floors
- **No Memory Without a Receipt (`MEMORY-SYSTEM.md`)**: Every durable write must print path + heading + re-read verification.
- **L1 Cap Protection**: Never append dreaming/episode logs to `USER.md` or `MEMORY.md`.
- **Absolute Dates Required**: Every consolidated fact carries an explicit `YYYY-MM-DD` date.
- **Secret Scrubbing**: Strip any credentials, bearer tokens, or private minor/Avis strings before writing episodic or Hindsight logs.
