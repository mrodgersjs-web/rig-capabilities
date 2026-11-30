# Stage 04 Playbook: Iterative Execution, Code/System Synthesis & MCP Action Bus (Steps 37–52)

## Stage Metadata
- **Stage ID**: `STAGE-04`
- **Step Range**: `Step 37` through `Step 52`
- **Primary Owner**: `Owen` & `Jake+Owen` (Parallel Swarm Coordinator)
- **MetaSkills Covered**: `meta-11`, `meta-12`, `meta-13`
- **Input Contract**: `/tmp/jakebrain-packets/DelegationContract.json` via `jake_to_owen_queue` (`CKPT-S3-036`)
- **Exit Boundary Checkpoint**: `CKPT-S4-052`
- **Exit Handoff Contract**: `workflows/handoff-schemas.json#/$defs/StageBoundaryCheckpoint` (Read-Only Verification Freeze)

---

## Operational SOP Runbook (Steps 37–52)

### Step 37: Owen Contract Dequeue & Lease Verification
- **Owner**: `Owen` | **MetaSkill**: `meta-11` | **Legacy `jb-*`**: `jb-act-caller-client`, `jb-wire-mcp-status`
- **Preconditions**: `CKPT-S3-036` committed; envelope waiting in `jake_to_owen_queue`.
- **Exact Command / MCP Invocation**:
  ```bash
  ~/.rig/bin/jake-owen dequeue --queue jake_to_owen_queue --verify-hmac --verify-lease --json
  ```
- **Inputs / Outputs**:
  - Input: `OwenBridgeEnvelope.json` from `jake_to_owen_queue`
  - Output: `state.db::active_executions[CKPT-037]`
- **Failure Recovery**: If HMAC signature check fails or TTL expired, route envelope to `owen_dead_letter_queue` and halt execution.

### Step 38: AST & Repository Structural Mapping
- **Owner**: `Owen` | **MetaSkill**: `meta-11` | **Legacy `jb-*`**: `jb-wire-mcp-source`, `jb-wire-owners`
- **Preconditions**: `CKPT-037` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/ast_repo_mapper.py \
    --worktree "/tmp/worktrees/$PLAN_ID" \
    --allowed-globs "$ALLOWED_GLOBS_JSON" \
    --owners ~/rig-builds/jake-brain-v20/OWNERS.md \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Worktree files inside `allowed_globs`
  - Output: `state.db::ast_maps[CKPT-038]`
- **Failure Recovery**: Abort immediately if any target symbol resolves to a file outside `allowed_globs`.

### Step 39: Content Ingest & Rig28gb Scrape Execution (Domain Lane A)
- **Owner**: `Owen` | **MetaSkill**: `meta-13` | **Legacy `jb-*`**: `jb-content-scrape-plan`, `jb-content-ingest-card`, `jb-build-scrape28-digest`
- **Preconditions**: `CKPT-038` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/content_ingest_runner.py \
    --scrape-plan \
    --write-ingest-card \
    --build-scrape28-digest /tmp/jakebrain-scrape28-out \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Rig28gb scrape plan, content source metadata
  - Output: Ingest card, `/tmp/jakebrain-scrape28-out/digest.json`, `state.db::content_ingest_runs[CKPT-039]`
- **Failure Recovery**: Quarantine any source failing `INGEST-CONTRACT-v1` validation; keep prior digest intact.

### Step 40: Coach James & Behavioral Grounding Synthesis (Domain Lane B)
- **Owner**: `Owen` | **MetaSkill**: `meta-13` | **Legacy `jb-*`**: `jb-coach-coach-read`, `jb-coach-bx-ground`, `jb-coach-coach-draft`, `jb-coach-coach-cite`
- **Preconditions**: `CKPT-039` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/coach_synthesis_runner.py \
    --read-sibling-scripts \
    --ground-with-bxskill \
    --draft-script \
    --verify-all-citations \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Coach James scripts in sibling app, `/bxskill` behavioral laws
  - Output: Grounded, fully cited Coach draft in `state.db::coach_synthesis[CKPT-040]`
- **Failure Recovery**: Reject any draft line lacking an explicit behavioral citation (`jb-coach-coach-cite`).

### Step 41: Brain Program & Intel Module Dry-Run Synthesis (Domain Lane C)
- **Owner**: `Owen` | **MetaSkill**: `meta-13` | **Legacy `jb-*`**: `jb-build-programs-dryrun`, `jb-build-intel-modules`, `jb-build-shadow-cycle`
- **Preconditions**: `CKPT-040` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/build_checks_runner.py \
    --programs-dryrun \
    --intel-modules-test \
    --shadow-cycle-replay \
    --worktree "/tmp/worktrees/$PLAN_ID" \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Brain programs, local intel modules, historical cycle fixtures
  - Output: `state.db::build_dryruns[CKPT-041]`
- **Failure Recovery**: If shadow cycle replay diverges from expected state, halt and route diff to Stage 6 Step 66.

### Step 42: Typed `jake-pai-mcp` Tool Bus Execution (25 Tools)
- **Owner**: `Owen` | **MetaSkill**: `meta-11` | **Legacy `jb-*`**: `jb-wire-mcp-status`, `jb-act-caller-client`
- **Preconditions**: `CKPT-041` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/mcp_action_bus.py \
    --contract /tmp/jakebrain-packets/DelegationContract.json \
    --enforce-tool-allowlist \
    --validate-json-rpc-schemas \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `allowed_mcp_tools` invocations and typed parameters
  - Output: `state.db::mcp_call_ledger[CKPT-042]`
- **Failure Recovery**: Any tool call outside `allowed_mcp_tools` is blocked at the bus; transient transport drops trigger 1 retry before Stage 6 escalation.

### Step 43: Atomic Code & Artifact Mutation Inside Write Scope
- **Owner**: `Owen` | **MetaSkill**: `meta-11` | **Legacy `jb-*`**: `jb-decide-card-write`
- **Preconditions**: `CKPT-042` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/atomic_writer.py \
    --worktree "/tmp/worktrees/$PLAN_ID" \
    --card ~/rig-builds/jake-brain-v20/cards/CARD-active.md \
    --allowed-globs "$ALLOWED_GLOBS_JSON" \
    --forbidden-globs "$FORBIDDEN_GLOBS_JSON" \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Target file patches and full artifact bodies (zero placeholders)
  - Output: Mutated files in worktree, `state.db::file_mutations[CKPT-043]`
- **Failure Recovery**: All writes use `.tmp` + `fsync` + `os.replace()`. Any attempt to write outside `allowed_globs` aborts immediately.

### Step 44: Parallel `/swarm` Worker Dispatch (Disjoint Slices)
- **Owner**: `Jake+Owen` | **MetaSkill**: `meta-12` | **Legacy `jb-*`**: `jb-act-board-queue`, `jb-decide-jev-route`
- **Preconditions**: `CKPT-043` committed; `swarm_slices` defined in `DelegationContract`.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/swarm_dispatcher.py \
    --contract /tmp/jakebrain-packets/DelegationContract.json \
    --enforce-model-pins \
    --block-fallback-downgrade \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `DelegationContract.swarm_slices`
  - Output: Per-slice execution receipts in `state.db::swarm_dispatches[CKPT-044]`
- **Failure Recovery**: If a slice's pinned model is unavailable, mark that slice `BLOCKED` rather than silently downgrading to a fallback model.

### Step 45: Swarm Slice Collection & Conflict-Free Merge Verification
- **Owner**: `Owen` | **MetaSkill**: `meta-12` | **Legacy `jb-*`**: `jb-verify-verify-py`
- **Preconditions**: All dispatched swarm slices returned terminal status.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/swarm_collector.py \
    --dispatches CKPT-044 \
    --verify-disjoint-git-status \
    --run-verify-py \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Slice outputs and worktree git status
  - Output: `state.db::swarm_merges[CKPT-045]`
- **Failure Recovery**: If any slice touched a file outside its `disjoint_paths`, revert that slice's diff and re-execute under strict chroot/glob filter.

### Step 46: Collector Log & Runtime Telemetry Stream Check
- **Owner**: `Owen` | **MetaSkill**: `meta-11` | **Legacy `jb-*`**: `jb-observe-collect-log`, `jb-observe-status-md`
- **Preconditions**: `CKPT-045` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/inspect_collect_log.py \
    --log ~/rig-builds/jake-brain-v20/logs/collector.log \
    --status-md ~/rig-builds/jake-brain-v20/STATUS.md \
    --fail-on-traceback \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `collector.log`, `STATUS.md`
  - Output: `state.db::collector_stream_check[CKPT-046]`
- **Failure Recovery**: New runtime errors in `collector.log` route directly to Stage 6 Step 66.

### Step 47: Intermediate SQLite `state.db` Checkpoint & WAL Flush
- **Owner**: `Owen` | **MetaSkill**: `meta-11` | **Legacy `jb-*`**: `jb-memory-episode-idempotency`
- **Preconditions**: `CKPT-046` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  sqlite3 ~/rig-builds/jake-brain-v20/state.db "PRAGMA busy_timeout=5000; PRAGMA wal_checkpoint(PASSIVE);"
  ```
- **Inputs / Outputs**:
  - Input: Active WAL frames in `state.db-wal`
  - Output: `state.db::wal_flushes[CKPT-047]`
- **Failure Recovery**: Retry after 500ms if a concurrent reader briefly holds a snapshot.

### Step 48: BAMA Agent CLI & JSON Contract Compliance Check
- **Owner**: `Owen` | **MetaSkill**: `meta-11` | **Legacy `jb-*`**: `jb-build-programs-dryrun`
- **Preconditions**: `CKPT-047` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  /Users/rig128gb/Developer/bama/skills/code/agent-cli/scripts/check-agent-cli.sh
  ~/.local/bin/bama audit-cli --cli rig-gate --json
  ```
- **Inputs / Outputs**:
  - Input: Modified CLI/MCP entrypoints
  - Output: `state.db::bama_cli_audit[CKPT-048]`
- **Failure Recovery**: Repair any CLI verb failing `--json` output or `0/1/2/3/4` exit code contract.

### Step 49: Idempotency Replay Probe (Double-Run Invariance)
- **Owner**: `Owen` | **MetaSkill**: `meta-11` | **Legacy `jb-*`**: `jb-memory-episode-idempotency`, `jb-build-shadow-cycle`
- **Preconditions**: `CKPT-048` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/idempotency_probe.py \
    --worktree "/tmp/worktrees/$PLAN_ID" \
    --replay-key "$IDEMPOTENCY_KEY" \
    --assert-zero-delta \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Current worktree and `state.db` row counts/hashes
  - Output: `state.db::idempotency_proofs[CKPT-049]`
- **Failure Recovery**: If re-running with identical `idempotency_key` changes file hashes or row counts, patch the upsert key logic and re-run Step 43.

### Step 50: In-Flight Resource & Cycle Budget Audit
- **Owner**: `Owen` | **MetaSkill**: `meta-11` | **Legacy `jb-*`**: `jb-observe-cycles`
- **Preconditions**: `CKPT-049` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/budget_watchdog.py \
    --contract /tmp/jakebrain-packets/DelegationContract.json \
    --check-cycles-cap 48 \
    --check-stale-turns 3 \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Turn counter, wall clock timer, 24h cycle counter
  - Output: `state.db::budget_audit[CKPT-050]`
- **Failure Recovery**: Pause execution after 3 stale turns (`goal-no-progress`) or invoke `goal-budget-wrapup` if budget ceiling is reached.

### Step 51: Pre-Verification Artifact Inventory & Hashing
- **Owner**: `Owen` | **MetaSkill**: `meta-11` | **Legacy `jb-*`**: `jb-verify-evidence-file`
- **Preconditions**: `CKPT-050` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/hash_artifacts.py \
    --worktree "/tmp/worktrees/$PLAN_ID" \
    --required-artifacts "$REQUIRED_ARTIFACTS_JSON" \
    --out ~/rig-builds/jake-brain-v20/evidence/stage4-manifest.json
  ```
- **Inputs / Outputs**:
  - Input: All target deliverables on disk
  - Output: `~/rig-builds/jake-brain-v20/evidence/stage4-manifest.json`, `state.db::artifact_manifests[CKPT-051]`
- **Failure Recovery**: If any required artifact is missing or 0 bytes, return to Step 43.

### Step 52: Execution Freeze & Stage 4 Boundary Gate (`CKPT-S4-052`)
- **Owner**: `Owen` | **MetaSkill**: `meta-11` | **Legacy `jb-*`**: `jb-wire-mcp-status`
- **Preconditions**: Steps 37–51 completed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/lease_manager.py --transition-mode READ_ONLY_VERIFICATION --lease-id "$LEASE_ID" --json
  python3 ~/rig-builds/jake-brain-v20/scripts/seal_stage_boundary.py \
    --stage 4 \
    --checkpoint-id CKPT-S4-052 \
    --schema /Users/rig128gb/.aside/u/0/skills/user/jakebrain/workflows/handoff-schemas.json \
    --def-name StageBoundaryCheckpoint \
    --out /tmp/jakebrain-packets/CKPT-S4-052.json
  ```
- **Inputs / Outputs**:
  - Input: `stage4-manifest.json`, `LEASE_ID`
  - Output: `/tmp/jakebrain-packets/CKPT-S4-052.json`, `state.db::checkpoints[CKPT-S4-052]`
- **Failure Recovery**: Do not enter Stage 5 until writer lease is locked in `READ_ONLY_VERIFICATION` mode.

---

## Stage 4 Boundary Verification Checklist (`CKPT-S4-052`)
- [ ] `CKPT-S4-052.json` validates against `handoff-schemas.json#/$defs/StageBoundaryCheckpoint`
- [ ] Every file in `required_artifacts` exists, is non-empty, and has its SHA-256 recorded in `artifact_hashes`
- [ ] Zero file touches exist outside `write_scope_lock.allowed_globs`
- [ ] Double-run idempotency probe (`CKPT-049`) verified zero state drift
- [ ] Single-writer lease transitioned to `READ_ONLY_VERIFICATION`
