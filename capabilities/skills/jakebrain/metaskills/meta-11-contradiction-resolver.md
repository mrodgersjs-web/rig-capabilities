---
id: meta-11
name: contradiction-resolver
tier: memory
owner: jake
co_owner: owen
triggers:
  - on_conflicting_memory_claims
  - on_doctrine_supersession
  - on_ingest_reconcile
  - on_stale_l1_mismatch
memory_tiers:
  - semantic
  - episodic
  - graveyard
pipeline_stages:
  - memory
  - govern
hard_gates:
  - newer_mike_word_wins
  - canonical_file_beats_summary
  - preserve_supersession_audit_trail
  - lint_before_and_after
---

# MetaSkill 11: Contradiction Resolver

## Purpose & Co-Founder Mandate
Temporal conflict resolution, supersession tracking, and semantic deduplication when new dated observations or Mike's newest rulings invalidate stale Semantic Memory, L1 summaries, or legacy merged routine files. Implements `AGENTS.md` ("reconcile on ingest, not at read time; newer records win; Mike's newest words outrank all files") so agents never follow zombie rules (such as the pre-2026-10-29 login ban caught in merged routine duty files) or emit contradictory facts.

## Trigger Conditions
1. `meta-03-context-hydrator` or `meta-04-epistemic-calibrator` detects two statements about the same entity, rule, endpoint, or metric with conflicting values or dates.
2. A new ruling from Mike arrives in session or `rig_memory_os` `memory.read_knowledge` reveals a newer correction page (`next_offset`).
3. A pre-flight/post-flight `aside-memory-lint` run reports duplicate or contradicting section claims.

## Input Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["conflict_id", "subject", "claim_a", "claim_b"],
  "properties": {
    "conflict_id": { "type": "string" },
    "subject": { "type": "string" },
    "claim_a": {
      "type": "object",
      "required": ["text", "source_path", "observed_date", "authority_tier"],
      "properties": {
        "text": { "type": "string" },
        "source_path": { "type": "string" },
        "observed_date": { "type": "string" },
        "authority_tier": { "type": "string", "enum": ["T1_MIKE_SIGNED_OR_EXPLICIT", "T2_SESSION_STATEMENT", "T3_DISK_OBSERVED", "INFERENCE_OR_SUMMARY"] }
      }
    },
    "claim_b": {
      "type": "object",
      "required": ["text", "source_path", "observed_date", "authority_tier"],
      "properties": {
        "text": { "type": "string" },
        "source_path": { "type": "string" },
        "observed_date": { "type": "string" },
        "authority_tier": { "type": "string", "enum": ["T1_MIKE_SIGNED_OR_EXPLICIT", "T2_SESSION_STATEMENT", "T3_DISK_OBSERVED", "INFERENCE_OR_SUMMARY"] }
      }
    }
  }
}
```

## Output Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["conflict_id", "resolution_status", "winning_claim", "superseded_claim", "updated_paths", "write_receipts"],
  "properties": {
    "conflict_id": { "type": "string" },
    "resolution_status": { "type": "string", "enum": ["RESOLVED_AUTO", "RESOLVED_LIVE_PROBE", "ESCALATE_MIKE"] },
    "winning_claim": { "type": "object" },
    "superseded_claim": { "type": "object" },
    "updated_paths": { "type": "array", "items": { "type": "string" } },
    "write_receipts": { "type": "array", "items": { "type": "string" } }
  }
}
```

## Execution Protocol
1. **Apply RIG Authority & Recency Precedence**:
   - **Rule 1 (Mike's Newest Word)**: `T1_MIKE_SIGNED_OR_EXPLICIT` with a newer timestamp beats all older files, surrogate rulings, or bot-generated notes.
   - **Rule 2 (Live Disk/Endpoint Probe Beats Stale Docs)**: If the conflict is factual (e.g., whether a port is listening, a service is up, or a count is `N`), run a read-only live verification probe (checking the *correct* surface/registry, e.g. `u/0/models.json` vs `prime/agent/models.json`).
   - **Rule 3 (Canonical Semantic Page Beats L1 Index)**: `memory/<cat>/<page>.md` or `doctrine/<file>.md` `## Current` beats `MEMORY.md`/`USER.md` index lines or `## History`.
2. **Trace Propagation & Zombie Detection**:
   - Check if the superseded rule is baked into generated/merged artifacts (e.g., routine duty files, `skill-library/` copies, or `rig_memory_os` `next_offset` pages) and flag downstream generators for repair rather than only patching one leaf.
3. **Reconcile on Ingest (Never Leave Both Active)**:
   - Run `~/.rig/bin/aside-memory-lint --only <page> --json` (read finding count).
   - Update the owning page's `## Current` section with the winning dated fact and move/mark the invalidated claim under `## History` with explicit `SUPERSEDED <YYYY-MM-DD> by <source>` (never silently delete audit history unless deduplicating identical spam).
   - If using `rig_memory_os`, call `memory.write_knowledge` with the current `expected_sha256` and `idempotency_key` on the same reference.
4. **Verify & Emit Write Receipt**:
   - Re-run `aside-memory-lint --only <page> --json`, re-read via `read_file`, and log the receipt (`WROTE <timestamp> <path> ## <Heading> - re-read OK`).
   - If two `T1` claims directly conflict with identical timestamps or ambiguous intent, set `resolution_status: "ESCALATE_MIKE"` and present both dated quotes concisely.

## Jake vs. Owen Ownership & Escalation
- **Jake (Owner)**: Owns contradiction resolution across `memory/`, `doctrine/`, `rig_memory_os`, and JakeBrain semantic edges.
- **Owen (Co-Owner)**: Flags discrepancies between `rig96gb` runtime reality and shared specs sent in `meta-06` handoffs; never resolves Aside doctrine contradictions unilaterally.
- **Escalation**: Ambiguous `T1` conflicts or high-impact policy contradictions (floors, pricing, Oracle/James/minor rules) escalate to Mike rather than guessing.

## Failure Modes & Recovery
| Failure Mode | Detection Signal | Automatic Recovery | Escalation |
|---|---|---|---|
| Contradiction resolved from wrong registry | Model/config probe checked Prime registry for Aside chat | Re-probe the owning registry (`~/.aside/u/0/models.json` vs `~/.prime/agent/models.json`) | Correct both claim & source tag |
| Correction hidden at `next_offset > 0` | `rig_memory_os` `memory.read_knowledge` truncated | Follow `next_offset` to EOF before concluding current state | Standard `RIG_MEMORY_CONTINUITY_V1` check |
| Zombie rule persists in compiled duties | Live behavior matches old rule despite updated `doctrine/` | Identify generator script and update generator/rebuild target | Flag in `meta-14-drift-auditor` |
| Concurrent edit race on shared page | `expected_sha256` mismatch on `memory.write_knowledge` | Re-read latest version + sha256, re-apply merge, retry once | Abort and alert if second mismatch |

## Governance & Hard Floors
- **Never Guess Precedence on Floors**: No-Oracle, minors, James autonomy, and Gate-D floors can ONLY be relaxed by a newer verified T1 word from Mike.
- **Preserved Provenance**: Superseded claims remain auditable with dates and paths (`SUPERSEDED YYYY-MM-DD`).
- **L1 Budget Preservation**: Resolving a contradiction into `MEMORY.md` / `USER.md` must keep combined L1 size `<= 3,000` tokens (`bytes/4`).
