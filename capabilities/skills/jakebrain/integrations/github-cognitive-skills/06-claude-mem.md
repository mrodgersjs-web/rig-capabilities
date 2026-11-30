---
adapter_id: claude-mem
repo: thedotmack/claude-mem
url: https://github.com/thedotmack/claude-mem
cognitive_layer: cross_session_compression
mapped_metaskills:
  - meta-02
  - meta-03
  - meta-09
mapped_stages:
  - memory
  - think
  - learn
jake_owen_role: jake_and_owen_session_bridge
callable_verb: compress-session-context
---

# 06. Claude-Mem Adapter (`thedotmack/claude-mem`)

## Architectural Pattern Absorbed

Codifies the cross-session context capture and 3-level progressive disclosure compression pattern from `thedotmack/claude-mem`. Long agent runs accumulate hundreds of observations that blow past L1 context budgets (`<= 3,000` tokens across `USER.md` + `MEMORY.md`). This adapter prioritizes observations, strips quarantined items, and emits three compact disclosure tiers: an ultra-short `L1_index`, a budget-capped `L2_compact_brief`, and `L3_full_ids` pointers for on-demand expansion.

Key local behaviors implemented:
- Priority-sorted observation packing bounded strictly by `token_budget` (estimated at `bytes / 4`, matching RIG's L1 budget instrument).
- Integrated `nmem-immune` filtering so poisoned observations are dropped before compression rather than baked into session summaries.
- Deterministic `estimated_l2_tokens` reporting so callers can verify compliance with context caps before injecting text into a prompt.

## JakeBrain Integration Map

- **4-Tier Memory Bus**:
  - **Working**: Compresses active session scratchpads into budget-safe working summaries.
  - **Episodic**: Packages session highlights for end-of-session handoffs and daily episodic rollups.
- **MetaSkills (`meta-01`..`meta-18`)**:
  - `meta-02` (Memory Bus & Ingest): Keeps memory indexes compact under RIG's byte-cap rules.
  - `meta-03` (Context Packaging & Continuity): Produces startup and post-compaction progressive disclosure briefs.
  - `meta-09` (Swarm & Multi-Lane Context): Trims subagent outputs before returning to the parent coordinator.
- **95-Step Stages**: Wires into **Memory** (`jb-memory-history-ceiling`, `jb-memory-aside-memory-read`), **Think** (`jb-think-brief-read`), and **Learn** (`jb-learn-lessons`).
- **Council / Roast-Room & Owen Bridge**: Used whenever Jake hands a compact brief to Owen over Autark chat or summarizes Owen's multi-hour build run for Mike's daily touchpoint.

## Input / Output Contract (JSON)

### Input Payload
```json
{
  "token_budget": 200,
  "observations": [
    {"priority": 0.95, "text": "Phase 5 integrates 22 GitHub cognitive adapters locally."},
    {"priority": 0.70, "text": "All handlers run on Python 3 stdlib SQLite + JSONL."}
  ]
}
```

### Output Payload
```json
{
  "total_observations": 2,
  "dropped_or_quarantined": 0,
  "token_budget": 200,
  "estimated_l2_tokens": 35,
  "disclosure_layers": {
    "L1_index": [
      "[obs_1 p=0.95] Phase 5 integrates 22 GitHub cognitive adapters locally.",
      "[obs_2 p=0.7] All handlers run on Python 3 stdlib SQLite + JSONL."
    ],
    "L2_compact_brief": [
      "obs_1: Phase 5 integrates 22 GitHub cognitive adapters locally.",
      "obs_2: All handlers run on Python 3 stdlib SQLite + JSONL."
    ],
    "L3_full_ids": ["obs_1", "obs_2"]
  }
}
```

## Callable Local Execution

```bash
/usr/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py \
  --invoke claude-mem \
  --payload '{"token_budget":150,"observations":[{"priority":0.9,"text":"Verify SQLite FTS5 index"},{"priority":0.6,"text":"Archive stale logs"}]}' \
  --json
```

## Safety & Governance Boundary

- **nmem-immune Defense**: Every observation is checked via `screen_nmem_immune` before entering `L1_index` or `L2_compact_brief`, preventing compressed prompt injections from surviving across sessions.
- **Gate-D Inward-Only Boundary**: Pure local text compression and budget enforcement; performs no external transmission.
- **No Silent Data Destruction**: Retains `L3_full_ids` references and reports `dropped_or_quarantined` explicitly so nothing vanishes silently.
