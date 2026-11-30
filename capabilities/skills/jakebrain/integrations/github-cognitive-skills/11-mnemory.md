---
adapter_id: mnemory
repo: fpytloun/mnemory
url: https://github.com/fpytloun/mnemory
cognitive_layer: fact_dedup_and_reconciliation
mapped_metaskills:
  - meta-02
  - meta-12
  - meta-16
mapped_stages:
  - memory
  - verify
  - content
jake_owen_role: jake_truth_keeper
callable_verb: reconcile-facts
---

# 11. Mnemory Adapter (`fpytloun/mnemory`)

## Architectural Pattern Absorbed

Codifies the automated fact extraction, canonical deduplication, and contradiction-resolution loop from `fpytloun/mnemory`. RIG's memory doctrine mandates reconciling contradictions on ingest rather than at read time ("every durable claim carries an absolute date; reconcile on ingest, not at read time"). This adapter hashes `(subject, predicate)` into a canonical `fact_key` in SQLite `semantic_facts`, silently deduplicates identical values, and resolves conflicting claims deterministically by newer `observed_at` timestamp (tie-breaking on confidence).

Key local behaviors implemented:
- Exact canonical deduplication via `content_hash` so repeated ingestion of the same fact never bloats SQLite.
- Explicit contradiction log (`contradictions_resolved`) showing `old_value`, `new_value`, and the resolution rule applied (`newer_or_higher_confidence_wins` vs `existing_record_retained`).
- Pre-ingest `nmem-immune` screening so poisoned external assertions cannot overwrite verified canonical facts.

## JakeBrain Integration Map

- **4-Tier Memory Bus**:
  - **Semantic**: Primary canonical fact reconciliation table (`semantic_facts`) protecting JakeBrain against conflicting state claims.
- **MetaSkills (`meta-01`..`meta-18`)**:
  - `meta-02` (Memory Bus & Ingest): Deduplicates and reconciles facts on write.
  - `meta-12` (Verification & Evidence): Audits claim consistency across dates and sources.
  - `meta-16` (Content & Research Ingest): Normalizes structured claims extracted from Omniscout, Recall, or consensus digests.
- **95-Step Stages**: Wires into **Memory** (`jb-memory-ingest-contract`, `jb-memory-memory-lint`), **Verify** (`jb-verify-verify-py`), and **Content Ingest** (`jb-content-consensus`).
- **Council / Roast-Room & Owen Bridge**: Serves as Jake's truth keeper whenever multiple routines or hosts report differing numbers (e.g., routine interval updates or port reassignments), returning an explicit reconciliation diff before Council decisions.

## Input / Output Contract (JSON)

### Input Payload
```json
{
  "facts": [
    {
      "subject": "AutarkBridge",
      "predicate": "interval_minutes",
      "object": "20",
      "source": "old_note",
      "observed_at": "2026-11-12T16:00:00Z",
      "confidence": 0.9
    },
    {
      "subject": "AutarkBridge",
      "predicate": "interval_minutes",
      "object": "30",
      "source": "updated_routine",
      "observed_at": "2026-11-13T19:52:00Z",
      "confidence": 0.95
    }
  ]
}
```

### Output Payload
```json
{
  "inserted": 1,
  "deduplicated": 0,
  "contradictions_resolved": [
    {
      "fact_key": "8e7d6c5b4a3f2e1d",
      "subject": "AutarkBridge",
      "predicate": "interval_minutes",
      "old_value": "20",
      "new_value": "30",
      "resolution": "newer_or_higher_confidence_wins"
    }
  ],
  "quarantined": 0,
  "total_canonical_facts": 1
}
```

## Callable Local Execution

```bash
/usr/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py \
  --invoke mnemory \
  --payload '{"facts":[{"subject":"rig96gb","predicate":"role","object":"owen_workforce_host","source":"bridge_doc","observed_at":"2026-11-12T22:00:00Z","confidence":0.95}]}' \
  --json
```

## Safety & Governance Boundary

- **nmem-immune Defense**: Screens `subject`, `predicate`, `object`, and `source` before touching `semantic_facts`; flagged records increment `quarantined` and never supersede existing state.
- **Gate-D Inward-Only Boundary**: Writes only to JakeBrain's local SQLite state. Never edits `memory/USER.md`, `memory/MEMORY.md`, or RIG Memory OS directly without the proper write-receipt workflow.
- **Dated Provenance**: Requires `observed_at` timestamps (defaulting to UTC ISO-8601 when omitted) so stale claims never silently beat newer verified evidence.
