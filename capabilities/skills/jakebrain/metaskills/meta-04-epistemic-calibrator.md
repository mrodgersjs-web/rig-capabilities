---
id: meta-04
name: epistemic-calibrator
tier: executive
owner: jake
co_owner: owen
triggers:
  - pre_mutation
  - pre_claim_emission
  - on_low_evidence_density
  - on_conflicting_sources
memory_tiers:
  - working
  - semantic
  - graveyard
pipeline_stages:
  - think
  - decide
  - govern
hard_gates:
  - no_invented_numbers
  - verify_before_zero_claim
  - self_reconcile_claims
  - honest_uncertainty_bounds
---

# MetaSkill 04: Epistemic Calibrator

## Purpose & Co-Founder Mandate
Confidence scoring, explicit assumption surfacing, unknown-unknown detection, and strict claim-evidence binding prior to any destructive mutation, architectural commitment, or numeric assertion. Enforces RIG's truth-over-comfort law (`SOUL.md`, `concepts/verification-of-claims-mechanics.md`, `concepts/silent-zero-false-clean-validation.md`): never invent a number, never report a `0` count without validating the queried population first, and never accept a summary without reconciling it against its underlying primary source.

## Trigger Conditions
1. Before executing any file deletion, DB migration, schema change, deployment, or `meta-02` DAG fan-out.
2. Before emitting any report containing metrics, revenue figures, counts (`0` findings / `100%` pass), or status claims.
3. Whenever `meta-03-context-hydrator` returns `gaps.length > 0` or conflicting dates.

## Input Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["plan_or_claim", "hydrated_context", "proposed_mutations"],
  "properties": {
    "plan_or_claim": { "type": "string" },
    "hydrated_context": { "type": "object" },
    "proposed_mutations": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["target", "operation", "reversible"],
        "properties": {
          "target": { "type": "string" },
          "operation": { "type": "string" },
          "reversible": { "type": "boolean" }
        }
      }
    },
    "cited_metrics": { "type": "array", "items": { "type": "object" } }
  }
}
```

## Output Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["epistemic_verdict", "confidence_score", "verified_facts", "explicit_assumptions", "unknown_unknown_probes", "zero_count_audits", "blocking_gaps"],
  "properties": {
    "epistemic_verdict": { "type": "string", "enum": ["PROCEED", "CLARIFY_OR_PROBE", "REDTEAM_REQUIRED", "BLOCK_UNGROUNDED"] },
    "confidence_score": { "type": "number", "minimum": 0, "maximum": 1 },
    "verified_facts": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["statement", "evidence_cmd_or_path", "observed_at"],
        "properties": {
          "statement": { "type": "string" },
          "evidence_cmd_or_path": { "type": "string" },
          "observed_at": { "type": "string" }
        }
      }
    },
    "explicit_assumptions": { "type": "array", "items": { "type": "string" } },
    "unknown_unknown_probes": { "type": "array", "items": { "type": "string" } },
    "zero_count_audits": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["metric", "raw_value", "population_size", "valid_zero"],
        "properties": {
          "metric": { "type": "string" },
          "raw_value": { "type": "number" },
          "population_size": { "type": "integer" },
          "valid_zero": { "type": "boolean" }
        }
      }
    },
    "blocking_gaps": { "type": "array", "items": { "type": "string" } }
  }
}
```

## Execution Protocol
1. **Separate Facts, Assumptions, and Unknowns**:
   - Tag every statement in `plan_or_claim` as:
     - `[FACT]`: directly observed in tool output, disk file, or dated `memory/` page read in the current session.
     - `[ASSUMPTION]`: unverified inference or prior-session assertion not yet re-read.
     - `[UNKNOWN]`: missing input (`[bracket]` if draft; never filled with a guess).
2. **Population Validation for Zero / Clean Claims (`silent-zero-false-clean-validation`)**:
   - If any metric, scan, or test count equals `0` (e.g., `0 errors`, `0 Oracle rows`, `0 findings`), run a non-empty population check first (total rows inspected, parser match rate, exit status). A `0` from an empty set or broken filter is marked `valid_zero: false` and blocks `PROCEED`.
3. **Self-Reconciliation Audit (`verification-of-claims-mechanics`)**:
   - Check internal consistency across the artifact: total counts equal sum of parts, file paths exist on disk, cited SHA/commits resolve (`git rev-parse`), and Jev/Rig-Gate subjects are non-empty (`gate-subject-required`).
4. **Unknown-Unknown Probe Generation**:
   - Generate 3–5 falsifying questions before irreversible mutations (`reversible == false`):
     - What other process/cron/daemon writes to `target`? (Single-writer check)
     - Which registry applies to this surface? (e.g., `~/.aside/u/0/models.json` vs `~/.prime/agent/models.json` per `models-and-secrets.md`)
     - Does `Graveyard` hold a prior failure on this exact pattern?
5. **Compute Honest Confidence & Route**:
   - Honest scale (per `rlm.py`: an honest `0.78` beats a fake `0.97`):
   - `>= 0.85` and `blocking_gaps == []`: `PROCEED`.
   - `0.60 - 0.84` or irreversible mutation present: `REDTEAM_REQUIRED` -> trigger `meta-05-adversarial-redteam`.
   - `< 0.60` or unverified numeric/zero claims: `BLOCK_UNGROUNDED` or `CLARIFY_OR_PROBE` -> run probe commands first.

## Jake vs. Owen Ownership & Escalation
- **Jake (Owner)**: Audits all plans, claims, and counts prior to execution or reporting.
- **Owen (Co-Owner)**: Must attach source `wf` ledger IDs, file paths, and exit codes to every claim sent over `jake-owen`; Jake's calibrator rejects any Owen status label that lacks underlying `ssh rig96gb` verification.
- **Escalation**: Irreversible mutations with `confidence_score < 0.85` escalate to `meta-05` (Owen challenge + Council/Roast Room if strategic) or Mike (`gate_d_request`) if human-only floor.

## Failure Modes & Recovery
| Failure Mode | Detection Signal | Automatic Recovery | Escalation |
|---|---|---|---|
| Silent-zero false clean | Count `== 0` with `population_size == 0` or unverified query | Mark `valid_zero: false`, rerun query with explicit denominator count | Block `DONE` claim until denominator proven |
| Unverified Owen "done" label | Owen reports completion without ledger/output path | Run `ssh rig96gb` check on `wf` ledger & output artifact (`meta-08`) | Reject handoff status until verified |
| Invented / rounded metric | Number absent from session tool output | Strip number, mark `[UNKNOWN: requires measurement]`, run probe | Never emit invented figures to Mike |
| Stale L1 rule cited as current | Claim contradicts newer dated `doctrine/` or `memory/` page | Re-read canonical file and invoke `meta-11-contradiction-resolver` | Update working context |

## Governance & Hard Floors
- **No Invented Numbers (`SOUL.md` / `AGENTS.md`)**: Zero tolerance for fabricated scores, revenue numbers, conversion rates, or test counts.
- **Gate Subject Required (`gate-subject-required`)**: Every Jev/s1gate call must bind a non-empty `<artifact-id>:<sha12>` subject.
- **Dual-Registry Check (`models-and-secrets.md`)**: Never assume Aside and Prime share model registries or `state.db` views.
- **Self-Certify Ban**: Calibrator confidence is an internal pre-flight gate, NEVER a substitute for `rig-s1gate` or `proofpacket_seal`.
