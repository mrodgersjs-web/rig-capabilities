# Stage 06 Playbook: Autonomous Fault Recovery & Self-Healing Loop (Steps 66–76)

## Stage Metadata
- **Stage ID**: `STAGE-06`
- **Step Range**: `Step 66` through `Step 76`
- **Primary Owner**: `Owen` & `Jake+Owen`
- **MetaSkills Covered**: `meta-16`
- **Input Trigger**: Any failed check from Stage 4 (`Steps 37–52`) or Stage 5 (`Steps 53–65`), OR zero-fault pass-through verification from `CKPT-S5-065`
- **Exit Boundary Checkpoint**: `CKPT-S6-076`
- **Exit Handoff Contract**: `workflows/handoff-schemas.json#/$defs/StageBoundaryCheckpoint`

---

## Operational SOP Runbook (Steps 66–76)

### Step 66: Fault Telemetry, Stderr & Exit-Code Capture
- **Owner**: `Owen` | **MetaSkill**: `meta-16` | **Legacy `jb-*`**: `jb-observe-collect-log`, `jb-observe-issues`
- **Preconditions**: Entered on Stage 4/5 fault or post-Stage 5 pass-through check.
- **Exact Command / MCP Invocation**:
  ```bash
  mkdir -p "/tmp/jakebrain-faults/$CONTRACT_ID"
  python3 ~/rig-builds/jake-brain-v20/scripts/capture_fault_context.py \
    --contract-id "$CONTRACT_ID" \
    --collector-log ~/rig-builds/jake-brain-v20/logs/collector.log \
    --issues-file ~/rig-builds/jake-brain-v20/ISSUES.jsonl \
    --out-dir "/tmp/jakebrain-faults/$CONTRACT_ID" \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Step exit code, `stderr`, `stdout`, `collector.log`, `ISSUES.jsonl`
  - Output: `/tmp/jakebrain-faults/$CONTRACT_ID/fault_context.json`, `state.db::fault_captures[CKPT-066]`
- **Failure Recovery**: If zero faults occurred (`CKPT-S5-065` is `PASS`), record `fault_count: 0` and fast-path audit through Steps 73–76.

### Step 67: `rigrescue` Deterministic Failure Signature Classification
- **Owner**: `Owen` | **MetaSkill**: `meta-16` | **Legacy `jb-*`**: `jb-observe-status-md`
- **Preconditions**: `CKPT-066` committed with `fault_count > 0`.
- **Exact Command / MCP Invocation**:
  ```bash
  ~/.rig/bin/rigrescue classify \
    --log "/tmp/jakebrain-faults/$CONTRACT_ID/stderr.log" \
    --status-md ~/rig-builds/jake-brain-v20/STATUS.md \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Raw `stderr.log` and `STATUS.md`
  - Output: Deterministic signature (`PROVIDER_OUTAGE`, `SYNTAX_ERROR`, `SCHEMA_DRIFT`, `LOCK_CONTENTION`, `ASSERTION_FAILURE`, `MCP_TRANSPORT_DROP`) in `state.db::fault_signatures[CKPT-067]`
- **Failure Recovery**: If signature is `PROVIDER_OUTAGE`, run `provider-probe-first` and defer immediately—never patch code for a model server outage.

### Step 68: Circuit Breaker & Retry Budget Evaluation
- **Owner**: `Jake+Owen` | **MetaSkill**: `meta-16` | **Legacy `jb-*`**: `jb-observe-cycles`
- **Preconditions**: `CKPT-067` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/circuit_breaker.py \
    --contract-id "$CONTRACT_ID" \
    --signature CKPT-067 \
    --max-retries 3 \
    --max-cycles-24h 48 \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Fault signature, retry counter in `state.db::circuit_breakers`, 24h cycle count
  - Output: `state.db::circuit_breaker_state[CKPT-068]` (`CLOSED`, `HALF_OPEN`, or `OPEN`)
- **Failure Recovery**: When `retry_count >= 3`, trip breaker to `OPEN` and jump directly to Step 72 (Automatic Rollback) and `goal-blocked`.

### Step 69: Root-Cause Hypothesis Generation & Graveyard Cross-Check
- **Owner**: `Jake+Owen` | **MetaSkill**: `meta-16` | **Legacy `jb-*`**: `jb-think-brain-ask`, `jb-learn-research-read`
- **Preconditions**: Circuit breaker is `CLOSED` or `HALF_OPEN`.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/generate_repair_hypothesis.py \
    --fault-signature CKPT-067 \
    --goldfish-findings CKPT-060 \
    --check-graveyard \
    --check-research-logs \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Fault signature, Goldfish findings, Graveyard tombstones, research logs
  - Output: Falsifiable repair hypothesis in `state.db::repair_hypotheses[CKPT-069]`
- **Failure Recovery**: Reject any repair hypothesis that repeats a prior attempt in the current session or matches a Graveyard tombstone.

### Step 70: Isolated Ephemeral Patch Synthesis
- **Owner**: `Owen` | **MetaSkill**: `meta-16` | **Legacy `jb-*`**: `jb-decide-card-write`
- **Preconditions**: `CKPT-069` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  cd "/tmp/worktrees/$PLAN_ID" && git checkout -B "owen/${PLAN_ID}-heal-${ATTEMPT}"
  python3 ~/rig-builds/jake-brain-v20/scripts/apply_healing_patch.py \
    --worktree "/tmp/worktrees/$PLAN_ID" \
    --hypothesis CKPT-069 \
    --allowed-globs "$ALLOWED_GLOBS_JSON" \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Repair hypothesis `CKPT-069`
  - Output: Ephemeral healing branch and diff in `state.db::healing_patches[CKPT-070]`
- **Failure Recovery**: Never weaken or edit the done-test during healing ("no agent edits its own judge").

### Step 71: Sandbox Regression & Fix Verification Run
- **Owner**: `Owen` | **MetaSkill**: `meta-16` | **Legacy `jb-*`**: `jb-verify-verify-py`, `jb-verify-math-fixtures`
- **Preconditions**: `CKPT-070` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/verify.py --full --worktree "/tmp/worktrees/$PLAN_ID" --done-test "$DONE_TEST_CMD" --json
  python3 ~/rig-builds/jake-brain-v20/scripts/check_math_fixtures.py --json
  ```
- **Inputs / Outputs**:
  - Input: Patched ephemeral branch
  - Output: `state.db::healing_test_runs[CKPT-071]`
- **Failure Recovery**: If green, fast-forward merge `owen/${PLAN_ID}-heal-${ATTEMPT}` into `owen/$PLAN_ID` and return to Stage 5 Step 56 for Goldfish + Jev `s1gate` re-sealing. If red, proceed immediately to Step 72.

### Step 72: Automatic Git Worktree & State Rollback on Regression
- **Owner**: `Owen` | **MetaSkill**: `meta-16` | **Legacy `jb-*`**: `jb-build-deploy-preflight`
- **Preconditions**: Triggered when Step 71 fails or Step 68 trips the circuit breaker (`OPEN`).
- **Exact Command / MCP Invocation**:
  ```bash
  cd "/tmp/worktrees/$PLAN_ID" && git reset --hard "jakebrain-rollback-$PLAN_ID" && git clean -fd
  python3 ~/rig-builds/jake-brain-v20/scripts/deploy_preflight.py --worktree "/tmp/worktrees/$PLAN_ID" --dry-run --json
  ```
- **Inputs / Outputs**:
  - Input: `jakebrain-rollback-$PLAN_ID` tag and `/tmp/jakebrain-backups/$PLAN_ID.tar.zst`
  - Output: Clean rolled-back worktree, `state.db::rollback_executions[CKPT-072]`
- **Failure Recovery**: If git worktree is corrupted, destroy `/tmp/worktrees/$PLAN_ID` and restore `state.db` from `.tar.zst` archive.

### Step 73: Dead-Letter Queue (`owen_dead_letter_queue`) Inspection & Replay
- **Owner**: `Owen` | **MetaSkill**: `meta-16` | **Legacy `jb-*`**: `jb-act-caller-client`
- **Preconditions**: Executed on both healing and pass-through runs.
- **Exact Command / MCP Invocation**:
  ```bash
  ~/.rig/bin/jake-owen dlq-replay \
    --queue owen_dead_letter_queue \
    --verify-idempotency \
    --max-items 20 \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `owen_dead_letter_queue` rows in `state.db`
  - Output: `state.db::dlq_replays[CKPT-073]`
- **Failure Recovery**: Archive unrecoverable poison envelopes to `dlq_tombstones.jsonl` and remove from active queue.

### Step 74: `jake-pai-mcp` & Bridge Daemon Supervised Restart Recovery
- **Owner**: `Owen` | **MetaSkill**: `meta-16` | **Legacy `jb-*`**: `jb-wire-mcp-status`, `jb-observe-watcher`
- **Preconditions**: `CKPT-073` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/mcp_supervisor.py \
    --check-and-heal \
    --server jake-pai-mcp \
    --verify-watcher \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `jake-pai-mcp` PID and watcher status
  - Output: `state.db::mcp_recoveries[CKPT-074]`
- **Failure Recovery**: If MCP server fails 2 consecutive restart probes, write degraded reason to `STATUS.md`.

### Step 75: Fault Resolution Ledger & Failure Artifact Archival
- **Owner**: `Jake+Owen` | **MetaSkill**: `meta-16` | **Legacy `jb-*`**: `jb-observe-issues`, `jb-learn-soak-read`
- **Preconditions**: `CKPT-074` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/log_fault_resolution.py \
    --contract-id "$CONTRACT_ID" \
    --issues-file ~/rig-builds/jake-brain-v20/ISSUES.jsonl \
    --soak-file ~/rig-builds/jake-brain-v20/SOAK.jsonl \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Checkpoints `CKPT-066..CKPT-074`
  - Output: Updated `ISSUES.jsonl` and `SOAK.jsonl`, `state.db::fault_resolutions[CKPT-075]`
- **Failure Recovery**: Tag any unresolved or rolled-back fault signature for mandatory Graveyard tombstone creation in Stage 7 Step 79.

### Step 76: Healer Convergence & Stage 6 Boundary Gate (`CKPT-S6-076`)
- **Owner**: `Jake+Owen` | **MetaSkill**: `meta-16` | **Legacy `jb-*`**: `jb-verify-judge-done`
- **Preconditions**: Steps 66–75 completed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/seal_stage_boundary.py \
    --stage 6 \
    --checkpoint-id CKPT-S6-076 \
    --schema /Users/rig128gb/.aside/u/0/skills/user/jakebrain/workflows/handoff-schemas.json \
    --def-name StageBoundaryCheckpoint \
    --out /tmp/jakebrain-packets/CKPT-S6-076.json
  ```
- **Inputs / Outputs**:
  - Input: `CKPT-066..CKPT-075`, current `VerificationProofPacket.json`
  - Output: `/tmp/jakebrain-packets/CKPT-S6-076.json`, `state.db::checkpoints[CKPT-S6-076]`
- **Failure Recovery**: Block transition to Stage 7 if the worktree is in an unverified intermediate state.

---

## Stage 6 Boundary Verification Checklist (`CKPT-S6-076`)
- [ ] `CKPT-S6-076.json` validates against `handoff-schemas.json#/$defs/StageBoundaryCheckpoint`
- [ ] `owen_dead_letter_queue` has `0` stuck uninspected envelopes
- [ ] `jake-pai-mcp` and watcher daemon confirmed online
- [ ] Worktree state is deterministically either `SEALED_GREEN` (with a valid `VerificationProofPacket`) or `ROLLED_BACK_CLEAN`
- [ ] All encountered fault signatures logged to `ISSUES.jsonl` for Stage 7 Graveyard upsert
