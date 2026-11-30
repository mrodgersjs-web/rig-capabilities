# Stage 07 Playbook: Memory Consolidation, Graveyard Logging & Skill Compilation (Steps 77–86)

## Stage Metadata
- **Stage ID**: `STAGE-07`
- **Step Range**: `Step 77` through `Step 86`
- **Primary Owner**: `Jake` & `Jake+Owen`
- **MetaSkills Covered**: `meta-04`, `meta-17`
- **Input Contract**: `/tmp/jakebrain-packets/VerificationProofPacket.json` (`CKPT-S5-065`) & `/tmp/jakebrain-packets/CKPT-S6-076.json`
- **Exit Boundary Checkpoint**: `CKPT-S7-086`
- **Exit Handoff Contract**: `workflows/handoff-schemas.json#/$defs/ConsolidationPacket`

---

## Operational SOP Runbook (Steps 77–86)

### Step 77: Run-to-Lesson Distillation
- **Owner**: `Jake` | **MetaSkill**: `meta-17` | **Legacy `jb-*`**: `jb-learn-lessons`, `jb-learn-retro`
- **Preconditions**: `CKPT-S6-076` verified.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/distill_lesson.py \
    --proof /tmp/jakebrain-packets/VerificationProofPacket.json \
    --fault-ledger CKPT-075 \
    --update-weekly-retro ~/rig-builds/jake-brain-v20/RETRO.md \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `VerificationProofPacket.json`, `CKPT-075`
  - Output: Dated one-line lesson and updated `RETRO.md` in `state.db::distilled_lessons[CKPT-077]`
- **Failure Recovery**: Reject vague summaries; require `[YYYY-MM-DD] <artifact/command>: <concrete rule>` format.

### Step 78: Episodic Memory Write with Cryptographic Receipt
- **Owner**: `Jake` | **MetaSkill**: `meta-17` | **Legacy `jb-*`**: `jb-memory-episode-idempotency`, `jb-learn-episodic-read`
- **Preconditions**: `CKPT-077` committed.
- **Exact Command / MCP Invocation**:
  Invoke RIG Memory OS `memory.write_knowledge`:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/write_episodic_memory.py \
    --target "/Users/rig128gb/.aside/u/0/memory/episodic/$(date +%Y-%m-%d).md" \
    --expected-sha256 "$PRE_READ_EPISODIC_SHA256" \
    --idempotency-key "EP-${CONTRACT_ID}" \
    --lesson-from CKPT-077 \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `memory/episodic/<YYYY-MM-DD>.md`, `expected_sha256`, `idempotency_key`
  - Output: Write receipt (`new_sha256`) in `state.db::episodic_receipts[CKPT-078]`
- **Failure Recovery**: Never claim saved before `new_sha256` receipt returns (`MEMORY-SYSTEM.md`); on CAS hash conflict, re-read file and re-apply append.

### Step 79: Graveyard Dead-End & Anti-Pattern Upsert
- **Owner**: `Jake+Owen` | **MetaSkill**: `meta-04` | **Legacy `jb-*`**: `jb-observe-issues`, `jb-learn-history-page`
- **Preconditions**: `CKPT-078` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/graveyard_upsert.py \
    --state-db ~/rig-builds/jake-brain-v20/state.db \
    --fault-resolutions CKPT-075 \
    --history-page ~/rig-builds/jake-brain-v20/HISTORY.md \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Failed hypotheses and fault signatures from `CKPT-075`
  - Output: New tombstones in `state.db::graveyard_tombstones`, `HISTORY.md` update, `state.db::graveyard_upserts[CKPT-079]`
- **Failure Recovery**: Rebuild FTS5 index on `graveyard_tombstones` if insertion reports index desync.

### Step 80: Semantic Knowledge Graph & GBrain Upsert
- **Owner**: `Jake` | **MetaSkill**: `meta-17` | **Legacy `jb-*`**: `jb-memory-aside-memory-read`, `jb-wire-bridge-plan`
- **Preconditions**: `CKPT-079` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/semantic_bridge_upsert.py \
    --bridge-plan CKPT-020 \
    --semantic-page "/Users/rig128gb/.aside/u/0/memory/$LANE_PAGE.md" \
    --upsert-gbrain \
    --forbid-l1-append \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Verified facts from `VerificationProofPacket`, bridge plan
  - Output: Updated semantic page and GBrain nodes/edges in `state.db::semantic_upserts[CKPT-080]`
- **Failure Recovery**: Enforce L1 cap policy: detail goes exclusively to semantic pages (`projects/*`, `concepts/*`, `agent/*`), never appended to `MEMORY.md` or `USER.md`.

### Step 81: Semantic Contradiction Resolution & Temporal Supersession
- **Owner**: `Jake` | **MetaSkill**: `meta-17` | **Legacy `jb-*`**: `jb-content-consensus`, `jb-memory-history-ceiling`
- **Preconditions**: `CKPT-080` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/reconcile_contradictions.py \
    --semantic-page "/Users/rig128gb/.aside/u/0/memory/$LANE_PAGE.md" \
    --check-history-ceiling \
    --archive-superseded-verbatim \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Modified semantic page
  - Output: `state.db::contradiction_resolutions[CKPT-081]`
- **Failure Recovery**: Reconcile on ingest, not at read time. Any superseded claim keeps its full verbatim text in the dated archive with an explicit path pointer.

### Step 82: Post-Write `aside-memory-lint` Verification
- **Owner**: `Jake` | **MetaSkill**: `meta-17` | **Legacy `jb-*`**: `jb-memory-memory-lint`
- **Preconditions**: `CKPT-081` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  ~/.rig/bin/aside-memory-lint --only "$LANE_PAGE" --json
  python3 -c 'import os; b=os.path.getsize("/Users/rig128gb/.aside/u/0/memory/MEMORY.md")+os.path.getsize("/Users/rig128gb/.aside/u/0/memory/USER.md"); assert b//4 <= 3000, f"L1 over cap: {b//4} tokens"'
  ```
- **Inputs / Outputs**:
  - Input: Modified semantic page, `MEMORY.md`, `USER.md`
  - Output: `state.db::post_write_lint[CKPT-082]` (`finding_count_after == 0`)
- **Failure Recovery**: If `finding_count > 0`, repair structural/date lint findings immediately and re-run `aside-memory-lint` until `finding_count == 0`.

### Step 83: `self_learner.py` Heuristic Extraction to `rules/learned-heuristics.json`
- **Owner**: `Owen` | **MetaSkill**: `meta-17` | **Legacy `jb-*`**: `jb-learn-lessons`, `jb-think-salience`
- **Preconditions**: `CKPT-082` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/self_learner.py \
    --input-checkpoint CKPT-S6-076 \
    --distilled-lesson CKPT-077 \
    --output /Users/rig128gb/.aside/u/0/skills/user/jakebrain/rules/learned-heuristics.json \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Run telemetry, lesson `CKPT-077`, existing `rules/learned-heuristics.json`
  - Output: Updated `/Users/rig128gb/.aside/u/0/skills/user/jakebrain/rules/learned-heuristics.json`, `state.db::learned_heuristics_runs[CKPT-083]`
- **Failure Recovery**: Atomic write with `.bak` copy; revert if output JSON fails schema validation.

### Step 84: Procedural `SKILL.md` Evolution & Staged Diff Generation
- **Owner**: `Jake+Owen` | **MetaSkill**: `meta-17` | **Legacy `jb-*`**: `jb-think-gap-plan`, `jb-decide-card-write`
- **Preconditions**: `CKPT-083` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  mkdir -p /tmp/jakebrain-staged-skill-diffs
  python3 ~/rig-builds/jake-brain-v20/scripts/stage_skill_evolution.py \
    --gap-plan ~/rig-builds/jake-brain-v20/GAP-PLAN.md \
    --heuristics /Users/rig128gb/.aside/u/0/skills/user/jakebrain/rules/learned-heuristics.json \
    --staged-patch-out "/tmp/jakebrain-staged-skill-diffs/${PLAN_ID}.patch" \
    --auto-apply false \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `GAP-PLAN.md`, `learned-heuristics.json`
  - Output: Staged diff `/tmp/jakebrain-staged-skill-diffs/${PLAN_ID}.patch` (`auto_applied_to_production: false`), `state.db::staged_skill_diffs[CKPT-084]`
- **Failure Recovery**: Never auto-mutate production `SKILL.md` files during consolidation; stage patch for a dedicated verification-gated run.

### Step 85: Context Window Pruning & SQLite WAL `TRUNCATE` Checkpoint
- **Owner**: `Owen` | **MetaSkill**: `meta-17` | **Legacy `jb-*`**: `jb-memory-history-ceiling`, `jb-memory-live-page-read`
- **Preconditions**: `CKPT-084` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  sqlite3 ~/rig-builds/jake-brain-v20/state.db "PRAGMA busy_timeout=5000; PRAGMA wal_checkpoint(TRUNCATE); PRAGMA optimize;"
  python3 ~/rig-builds/jake-brain-v20/scripts/verify_live_page_untouched.py --live-page ~/rig-builds/jake-brain-v20/LIVE.md --json
  ```
- **Inputs / Outputs**:
  - Input: `state.db-wal`, `LIVE.md`
  - Output: `state.db::wal_truncate[CKPT-085]` (`busy_frames == 0`)
- **Failure Recovery**: Close any lingering reader connections if `busy_frames > 0` and repeat `PRAGMA wal_checkpoint(TRUNCATE);`.

### Step 86: ConsolidationPacket Assembly & Stage 7 Boundary Gate (`CKPT-S7-086`)
- **Owner**: `Jake+Owen` | **MetaSkill**: `meta-17` | **Legacy `jb-*`**: `jb-memory-memory-lint`
- **Preconditions**: Steps 77–85 completed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/seal_stage_boundary.py \
    --stage 7 \
    --checkpoint-id CKPT-S7-086 \
    --schema /Users/rig128gb/.aside/u/0/skills/user/jakebrain/workflows/handoff-schemas.json \
    --def-name ConsolidationPacket \
    --out /tmp/jakebrain-packets/ConsolidationPacket.json
  ```
- **Inputs / Outputs**:
  - Input: Checkpoints `CKPT-077..CKPT-085`
  - Output: `/tmp/jakebrain-packets/ConsolidationPacket.json`, `state.db::checkpoints[CKPT-S7-086]`
- **Failure Recovery**: Block Stage 8 sign-off if `memory_lint_audit.finding_count_after != 0` or `episodic_write_receipt` is absent.

---

## Stage 7 Boundary Verification Checklist (`CKPT-S7-086`)
- [ ] `ConsolidationPacket.json` validates against `handoff-schemas.json#/$defs/ConsolidationPacket`
- [ ] `episodic_write_receipt.new_sha256` verified on disk
- [ ] `memory_lint_audit.finding_count_after == 0` and `l1_token_budget_estimate <= 3000`
- [ ] `rules/learned-heuristics.json` updated by `self_learner.py`
- [ ] `skill_evolution_diff.auto_applied_to_production == false` and SQLite WAL truncated cleanly
