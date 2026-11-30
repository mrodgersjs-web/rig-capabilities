---
id: meta-12
name: context-compactor
tier: memory
owner: jake
co_owner: owen
triggers:
  - on_context_budget_threshold
  - pre_compaction
  - post_compaction_resume
  - pre_l1_write
  - pre_crew_dispatch_ls15
memory_tiers:
  - working
  - episodic
  - semantic
pipeline_stages:
  - memory
  - wire
hard_gates:
  - l1_combined_3000_token_cap
  - crew_dispatch_60pct_ls15_cap
  - lossless_invariant_preservation
  - checkpoint_before_prune
---

# MetaSkill 12: Context Compactor

## Purpose & Co-Founder Mandate
Lossless token-budget management, rolling summarization, L1 `<= 3,000`-token cap enforcement (`memory/USER.md` + `memory/MEMORY.md` measured by `bytes / 4` per `AGENTS.md` and `MEMORY-SYSTEM.md`), LS15 crew-brief size enforcement (`< 60%` of context window), and deterministic state checkpointing for long-horizon tasks. Ensures neither compaction nor multi-hour execution ever drops hard floors, active `run_id`s, `gate_d_request` IDs, or exact file hashes.

## Trigger Conditions
1. Context hydration (`meta-03`) or active working window exceeds target token budget (`> 70%` window or `> 4,000` tok hydration).
2. Any write touching `memory/USER.md` or `memory/MEMORY.md` (must verify `bytes/4 <= 3,000` combined).
3. Before `crew_dispatch` (`jake-pai-mcp` LS15 check: `brief_bytes + referenced_file_bytes < 0.60 * model_context_bytes`).
4. Before or immediately after platform conversation compaction (`jake-postcompact-handoff`).

## Input Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["compaction_mode", "payload_or_paths", "max_tokens"],
  "properties": {
    "compaction_mode": { "type": "string", "enum": ["WORKING_SESSION", "L1_INDEX_DISPLACEMENT", "CREW_BRIEF_LS15", "POST_COMPACT_RESTORE"] },
    "payload_or_paths": { "type": "array", "items": { "type": "string" } },
    "max_tokens": { "type": "integer", "minimum": 250 },
    "preserve_keys": { "type": "array", "items": { "type": "string" } }
  }
}
```

## Output Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["compaction_mode", "tokens_before_est", "tokens_after_est", "checkpoint_path", "preserved_invariants", "displaced_archive_paths", "cap_compliant"],
  "properties": {
    "compaction_mode": { "type": "string" },
    "tokens_before_est": { "type": "integer" },
    "tokens_after_est": { "type": "integer" },
    "checkpoint_path": { "type": "string" },
    "preserved_invariants": {
      "type": "object",
      "required": ["active_goal_id", "rlm_run_id", "pending_gate_d_ids", "hard_floors", "unverified_items"],
      "properties": {
        "active_goal_id": { "type": "string" },
        "rlm_run_id": { "type": "string" },
        "pending_gate_d_ids": { "type": "array", "items": { "type": "string" } },
        "hard_floors": { "type": "array", "items": { "type": "string" } },
        "unverified_items": { "type": "array", "items": { "type": "string" } }
      }
    },
    "displaced_archive_paths": { "type": "array", "items": { "type": "string" } },
    "cap_compliant": { "type": "boolean" }
  }
}
```

## Execution Protocol
1. **Extract & Pin Lossless Invariant Spine First**:
   - Before compressing a single word, lock these fields verbatim:
     - Active `goal_id`, `rlm_run_id`, `jev_decision_id`, `handoff_id`.
     - Pending `gate_d_request` IDs (`gd_*`), exact `WRITE_SCOPE` paths, and `DONE` predicates.
     - Active lane hard floors (`no-oracle`, `minors`, `james_principal`, `spend_cap`).
     - Any pending `rig_memory_os` indexing/event status or unfinished work (`RIG_MEMORY_CONTINUITY_V1`).
2. **Checkpoint Raw State Off-Prompt**:
   - Persist full working snapshot to JakeBrain SQLite (`/Users/rig128gb/.aside/u/0/data/jakebrain/state.db`) or session `tmp/checkpoint-<ts>.json` before discarding verbose tool outputs.
3. **Mode-Specific Compaction**:
   - **`L1_INDEX_DISPLACEMENT`**: Measure `(os.path.getsize("USER.md") + os.path.getsize("MEMORY.md")) / 4`. If `> 3,000`, displace full detail to `memory/<category>/<page>.md` or dated archive (`memory/_l1-archive/`), keeping only 1-line index pointers in L1 (`## History` holds at most 2 passes; older go to `memory/episodic/<date>.md`). Run `aside-memory-lint` after.
   - **`CREW_BRIEF_LS15`**: Sum brief bytes + referenced file bytes against 60% of the target model's context limit in `~/.aside/u/0/models.json`; replace full file dumps with targeted line ranges (`offset`/`limit`) and file hashes.
   - **`WORKING_SESSION` / `POST_COMPACT_RESTORE`**: Collapse completed tool logs to `{command, exit_code, artifact_path, sha256}`, retain only unresolved diffs and active invariants, and on post-compact resume immediately re-run `meta-03` (`memory.get_context_package`) + `jake-postcompact-handoff`.
4. **Verify Cap Compliance**:
   - Re-measure `tokens_after_est` (`bytes / 4`). Set `cap_compliant: true` only when strictly within `max_tokens` and all `preserved_invariants` pass integrity check.

## Jake vs. Owen Ownership & Escalation
- **Jake (Owner)**: Owns Aside working-context compaction, L1 `<= 3,000`-token enforcement, LS15 brief checks, and post-compaction re-hydration.
- **Owen (Co-Owner)**: Must transmit concise receipt pointers (paths, task IDs, hashes) instead of multi-megabyte log dumps across `jake-owen`.
- **Escalation**: If `L1` remains `> 3,000` tokens after displacement or an essential invariant cannot fit inside `CREW_BRIEF_LS15`, split the task into smaller DAG slices (`meta-02`) before dispatching.

## Failure Modes & Recovery
| Failure Mode | Detection Signal | Automatic Recovery | Escalation |
|---|---|---|---|
| L1 `USER.md + MEMORY.md` exceeds 3,000 tokens | `bytes / 4 > 3000` | Displace verbose clauses to semantic pages + archive pointer, never delete verbatim history | Block L1 append; alert `rig-ops` cleanup if unmanaged |
| Compaction dropped pending Gate-D or unfinished work | Post-compact check misses `pending_gate_d_ids` | Re-read `~/.rig/gate-d/requests.jsonl` + `rig_memory_os` context package | Reconstruct state before acting |
| Orca brief violates LS15 (`>= 60%` ctx) | `crew_dispatch` preflight rejects size | Replace raw logs with file paths + symbol offsets | Split slice in `meta-02` |
| Summarization alters a number or CLI flag | Hash/regex diff detects mutated literal | Restore exact token/flag verbatim from checkpoint | Enforce `caveman` rule: never compress code/flags/errors |

## Governance & Hard Floors
- **Displacement, Never Silent Deletion**: Clauses trimmed from L1 always keep full verbatim text in a named semantic page or `_l1-archive/`.
- **Continuity Contract (`RIG_MEMORY_CONTINUITY_V1`)**: Post-compaction MUST re-query `memory.get_context_package` and carry forward pending indexing/unfinished work.
- **Bytes/4 Instrument (`AGENTS.md`)**: Measure L1 budget by `bytes / 4`, never line counts.
- **No Truncated Safety Rules**: Hard floors are never summarized away into vague paraphrases.
