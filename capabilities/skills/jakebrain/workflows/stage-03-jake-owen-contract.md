# Stage 03 Playbook: Jake-to-Owen Contract & Workspace Provisioning (Steps 25–36)

## Stage Metadata
- **Stage ID**: `STAGE-03`
- **Step Range**: `Step 25` through `Step 36`
- **Primary Owner**: `Owen` & `Jake+Owen`
- **MetaSkills Covered**: `meta-09`, `meta-10`, `meta-12`
- **Input Contract**: `/tmp/jakebrain-packets/ExecutivePlanPacket.json` (`CKPT-S2-024`)
- **Exit Boundary Checkpoint**: `CKPT-S3-036`
- **Exit Handoff Contract**: `workflows/handoff-schemas.json#/$defs/DelegationContract` wrapped in `#/$defs/OwenBridgeEnvelope`

---

## Operational SOP Runbook (Steps 25–36)

### Step 25: Git Worktree Isolation Provisioning
- **Owner**: `Owen` | **MetaSkill**: `meta-09` | **Legacy `jb-*`**: `jb-wire-owners`
- **Preconditions**: `CKPT-S2-024` verified; `rollback_anchor` exists.
- **Exact Command / MCP Invocation**:
  ```bash
  git worktree prune
  mkdir -p /tmp/worktrees
  git worktree add -b "owen/$PLAN_ID" "/tmp/worktrees/$PLAN_ID" "$BASE_COMMIT_SHA"
  python3 ~/rig-builds/jake-brain-v20/scripts/check_owners.py --owners ~/rig-builds/jake-brain-v20/OWNERS.md --worktree "/tmp/worktrees/$PLAN_ID" --json
  ```
- **Inputs / Outputs**:
  - Input: `BASE_COMMIT_SHA` from `ExecutivePlanPacket`, `OWNERS.md`
  - Output: Isolated git worktree at `/tmp/worktrees/$PLAN_ID`, `state.db::worktrees[CKPT-025]`
- **Failure Recovery**: If branch `owen/$PLAN_ID` already exists from an aborted run, delete stale branch `git branch -D "owen/$PLAN_ID"` after verifying no active lease holds it.

### Step 26: Runtime Environment & Launchd Plist Audit
- **Owner**: `Owen` | **MetaSkill**: `meta-09` | **Legacy `jb-*`**: `jb-wire-collector-plist`, `jb-wire-view-pull`
- **Preconditions**: `CKPT-025` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  plutil -lint ~/rig-builds/jake-brain-v20/launchd/com.rig.jakebrain.collector.plist.template
  bash -n ~/rig-builds/jake-brain-v20/scripts/view_pull.sh
  ```
- **Inputs / Outputs**:
  - Input: Collector plist template (inspected only, never loaded via `launchctl load`), `view_pull.sh`
  - Output: `state.db::env_audit[CKPT-026]`
- **Failure Recovery**: If `plutil -lint` or `bash -n` fails, halt provisioning with `ENV_PREFLIGHT_FAILED`.

### Step 27: `jake-pai-mcp` Server Health & Contract Inspection
- **Owner**: `Jake+Owen` | **MetaSkill**: `meta-10` | **Legacy `jb-*`**: `jb-wire-mcp-status`, `jb-wire-mcp-source`
- **Preconditions**: `CKPT-026` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/mcp_health_probe.py \
    --server jake-pai-mcp \
    --source ~/rig-builds/jake-brain-v20/mcp/server.py \
    --expect-tool-count 25 \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `jake-pai-mcp` stdio/HTTP endpoint and `mcp/server.py` source
  - Output: `state.db::mcp_health[CKPT-027]`
- **Failure Recovery**: If tool count `< 25` or server ping fails, restart `jake-pai-mcp` worker and re-probe once.

### Step 28: `~/.rig/bin/jake-owen` Bridge & Caller-Client Ping
- **Owner**: `Jake+Owen` | **MetaSkill**: `meta-10` | **Legacy `jb-*`**: `jb-act-caller-client`
- **Preconditions**: `CKPT-027` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  ~/.rig/bin/jake-owen ping --queue jake_to_owen_queue --max-latency-ms 250 --json
  python3 ~/rig-builds/jake-brain-v20/scripts/caller_client_test.py --ping --json
  ```
- **Inputs / Outputs**:
  - Input: Local Autark RPC socket and `state.db` queue tables
  - Output: `state.db::bridge_ping[CKPT-028]`
- **Failure Recovery**: On RPC socket timeout, verify Owen worker daemon status and switch to SQLite WAL queue transport mode.

### Step 29: LiteLLM Gateway & Model Provider Probe
- **Owner**: `Owen` | **MetaSkill**: `meta-09` | **Legacy `jb-*`**: `jb-decide-jev-route`
- **Preconditions**: `CKPT-028` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/provider_probe_first.py \
    --gateway http://127.0.0.1:18770/v1 \
    --model-pin "$PRIMARY_MODEL_PIN" \
    --jev-decision-id "$JEV_DECISION_ID" \
    --max-tokens 16 \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `PRIMARY_MODEL_PIN` from `ExecutivePlanPacket`
  - Output: `state.db::provider_probes[CKPT-029]`
- **Failure Recovery**: Enforce `provider-probe-first`: if the model server returns 502/503/timeout, halt with `DEFERRED_PROVIDER_OUTAGE` rather than misattributing failures to code or gates.

### Step 30: Deterministic Dependency & Lockfile Verification
- **Owner**: `Owen` | **MetaSkill**: `meta-09` | **Legacy `jb-*`**: `jb-build-deploy-preflight`
- **Preconditions**: `CKPT-029` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/deploy_preflight.py \
    --worktree "/tmp/worktrees/$PLAN_ID" \
    --dry-run \
    --verify-lockfiles \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Lockfiles inside `/tmp/worktrees/$PLAN_ID`
  - Output: `state.db::dependency_locks[CKPT-030]` with `dependency_lock_sha256`
- **Failure Recovery**: Never pass `--yes` to deploy scripts (`jb-build-deploy-preflight`); abort if lockfile hash differs from baseline commit.

### Step 31: Write-Scope Lock & Single-Writer Lease Acquisition
- **Owner**: `Jake+Owen` | **MetaSkill**: `meta-10` | **Legacy `jb-*`**: `jb-wire-owners`
- **Preconditions**: `CKPT-030` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/lease_manager.py \
    --acquire \
    --plan-id "$PLAN_ID" \
    --allowed-globs "$ALLOWED_GLOBS_JSON" \
    --forbidden-globs "$FORBIDDEN_GLOBS_JSON" \
    --ttl-seconds 1800 \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `allowed_globs`, `forbidden_globs`, `state.db::writer_leases`
  - Output: `single_writer_lease_id` in `state.db::writer_leases[CKPT-031]`
- **Failure Recovery**: If an active non-expired lease overlaps with `allowed_globs`, block contract issuance until the lease releases.

### Step 32: MCP Tool Allowlist & Sandbox Policy Binding
- **Owner**: `Jake` | **MetaSkill**: `meta-10` | **Legacy `jb-*`**: `jb-govern-outward-check`, `jb-wire-mcp-source`
- **Preconditions**: `CKPT-031` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/bind_tool_allowlist.py \
    --mcp-source ~/rig-builds/jake-brain-v20/mcp/server.py \
    --inward-only \
    --block-destructive \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `mcp/server.py` tool definitions, governance rules
  - Output: `state.db::tool_allowlists[CKPT-032]`
- **Failure Recovery**: Strip any outward or unapproved tool from `allowed_mcp_tools` before contract signing.

### Step 33: Swarm Slice Partitioning & Disjoint Path Matrix
- **Owner**: `Jake` | **MetaSkill**: `meta-12` | **Legacy `jb-*`**: `jb-act-board-queue`
- **Preconditions**: `CKPT-032` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/partition_swarm_slices.py \
    --dag CKPT-020 \
    --model-pins CKPT-021 \
    --verify-disjoint \
    --prepare-board-cards \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Execution DAG (`CKPT-020`) and model pins (`CKPT-021`)
  - Output: `state.db::swarm_partitions[CKPT-033]`
- **Failure Recovery**: If any two slices share a writable file path, fail partitioning and merge the colliding nodes into one sequential slice.

### Step 34: Pre-Work Done-Test Baseline Red Check
- **Owner**: `Owen` | **MetaSkill**: `meta-09` | **Legacy `jb-*`**: `jb-verify-verify-py`
- **Preconditions**: `CKPT-033` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/verify.py --pre-work-baseline --worktree "/tmp/worktrees/$PLAN_ID" --done-test "$DONE_TEST_CMD" --json
  ```
- **Inputs / Outputs**:
  - Input: Unmodified worktree `/tmp/worktrees/$PLAN_ID`, `$DONE_TEST_CMD`
  - Output: `state.db::baseline_red_proof[CKPT-034]`
- **Failure Recovery**: A done-test for a new feature/fix must fail prior to implementation (or establish the pre-change baseline metric); if it passes vacuously on an empty state, strengthen the assertion.

### Step 35: DelegationContract Cryptographic Signing
- **Owner**: `Jake` | **MetaSkill**: `meta-10` | **Legacy `jb-*`**: `jb-govern-secrets`
- **Preconditions**: `CKPT-034` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/sign_delegation_contract.py \
    --plan /tmp/jakebrain-packets/ExecutivePlanPacket.json \
    --lease CKPT-031 \
    --scan-secrets-keychain-only \
    --schema /Users/rig128gb/.aside/u/0/skills/user/jakebrain/workflows/handoff-schemas.json \
    --out /tmp/jakebrain-packets/DelegationContract.json
  ```
- **Inputs / Outputs**:
  - Input: `ExecutivePlanPacket.json`, checkpoints `CKPT-025..CKPT-034`
  - Output: `/tmp/jakebrain-packets/DelegationContract.json`, `state.db::contracts[CKPT-035]`
- **Failure Recovery**: If secret scan detects any raw secret or schema check fails, abort signing and purge temporary file.

### Step 36: `jake_to_owen_queue` Enqueue & Stage 3 Boundary Gate (`CKPT-S3-036`)
- **Owner**: `Jake+Owen` | **MetaSkill**: `meta-10` | **Legacy `jb-*`**: `jb-act-board-queue`, `jb-act-caller-client`
- **Preconditions**: `DelegationContract.json` signed and validated.
- **Exact Command / MCP Invocation**:
  ```bash
  ~/.rig/bin/jake-owen enqueue \
    --queue jake_to_owen_queue \
    --contract /tmp/jakebrain-packets/DelegationContract.json \
    --envelope-out /tmp/jakebrain-packets/OwenBridgeEnvelope.json \
    --checkpoint-id CKPT-S3-036 \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `/tmp/jakebrain-packets/DelegationContract.json`
  - Output: `/tmp/jakebrain-packets/OwenBridgeEnvelope.json`, `state.db::checkpoints[CKPT-S3-036]`
- **Failure Recovery**: If enqueue fails or Owen does not ACK receipt, release `single_writer_lease_id` and remove worktree.

---

## Stage 3 Boundary Verification Checklist (`CKPT-S3-036`)
- [ ] `DelegationContract.json` validates against `handoff-schemas.json#/$defs/DelegationContract`
- [ ] `OwenBridgeEnvelope.json` validates against `handoff-schemas.json#/$defs/OwenBridgeEnvelope`
- [ ] Isolated git worktree `/tmp/worktrees/$PLAN_ID` exists and matches `base_commit_sha`
- [ ] `jake_pai_mcp_online == true` and `jake_owen_bin_online == true`
- [ ] `single_writer_lease_id` locked with zero path overlap across `swarm_slices`
