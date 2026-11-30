# Stage 08 Playbook: Executive Sign-Off, Telemetry Emit & Always-On Daemon Reset (Steps 87–95)

## Stage Metadata
- **Stage ID**: `STAGE-08`
- **Step Range**: `Step 87` through `Step 95`
- **Primary Owner**: `Jake` & `Jake+Owen`
- **MetaSkills Covered**: `meta-05`, `meta-09`, `meta-10`, `meta-18`
- **Input Contract**: `/tmp/jakebrain-packets/VerificationProofPacket.json` (`CKPT-S5-065`) & `/tmp/jakebrain-packets/ConsolidationPacket.json` (`CKPT-S7-086`)
- **Exit Boundary Checkpoint**: `CKPT-S8-095`
- **Exit Handoff Contract**: `workflows/handoff-schemas.json#/$defs/StageBoundaryCheckpoint` & `FinalExecutiveReport.md`

---

## Operational SOP Runbook (Steps 87–95)

### Step 87: Jake Co-Founder Executive QA & Deliverable Read-Back
- **Owner**: `Jake` | **MetaSkill**: `meta-18` | **Legacy `jb-*`**: `jb-act-ceo-consult`, `jb-decide-kpi-read`
- **Preconditions**: `CKPT-S7-086` verified.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/executive_qa_readback.py \
    --intent /tmp/jakebrain-packets/IntentPacket.json \
    --proof /tmp/jakebrain-packets/VerificationProofPacket.json \
    --consolidation /tmp/jakebrain-packets/ConsolidationPacket.json \
    --read-kpis \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `IntentPacket.json`, `VerificationProofPacket.json`, `ConsolidationPacket.json`, live deliverables
  - Output: Executive sign-off verdict in `state.db::executive_qa[CKPT-087]`
- **Failure Recovery**: Apply the Soul co-founder bar ("candor over flattery — 'this doesn't earn its place' is an acceptable answer"). If any deliverable is weak or ungrounded, reject sign-off and re-enter Stage 4.

### Step 88: Gate-D Outward Hold & Draft Packet Verification
- **Owner**: `Jake` | **MetaSkill**: `meta-05` | **Legacy `jb-*`**: `jb-govern-outward-check`, `jb-govern-minors-floor`, `jb-govern-banned-words`
- **Preconditions**: `CKPT-087` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/gate_d_hold_verifier.py \
    --proof /tmp/jakebrain-packets/VerificationProofPacket.json \
    --confirm-draft-only \
    --check-minors-floor \
    --check-banned-words \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Final deliverables and outbound draft queues
  - Output: `state.db::gate_d_verifications[CKPT-088]`
- **Failure Recovery**: Confirm zero unapproved outward sends occurred and any outward artifact is parked in a Gate-D draft packet awaiting Mike's exact-text approval.

### Step 89: Clean Git Worktree Merge & Isolation Teardown
- **Owner**: `Owen` | **MetaSkill**: `meta-09` | **Legacy `jb-*`**: `jb-wire-owners`, `jb-build-deploy-preflight`
- **Preconditions**: `CKPT-088` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/teardown_worktree.py \
    --worktree "/tmp/worktrees/$PLAN_ID" \
    --branch "owen/$PLAN_ID" \
    --release-lease "$LEASE_ID" \
    --verify-clean-git-status \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Isolated worktree `/tmp/worktrees/$PLAN_ID` and `LEASE_ID`
  - Output: Released writer lease, cleaned worktree, `state.db::worktree_teardowns[CKPT-089]`
- **Failure Recovery**: Retain rollback tag `jakebrain-rollback-$PLAN_ID` for 7 days; if main repository `git status --porcelain` has unexpected untracked artifacts, quarantine them to `/tmp/jakebrain-quarantine/`.

### Step 90: Owen-to-Jake Telemetry Flush (`owen_to_jake_telemetry`)
- **Owner**: `Owen` | **MetaSkill**: `meta-10` | **Legacy `jb-*`**: `jb-act-caller-client`, `jb-observe-cycles`
- **Preconditions**: `CKPT-089` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  ~/.rig/bin/jake-owen telemetry-emit \
    --queue owen_to_jake_telemetry \
    --contract-id "$CONTRACT_ID" \
    --proof-id "$PROOF_ID" \
    --consolidation-id "$CONSOLIDATION_ID" \
    --increment-cycle-count \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Run duration, token/tool metrics, model pins, verification proof hash
  - Output: `OwenBridgeEnvelope` committed to `owen_to_jake_telemetry`, `state.db::telemetry_flushes[CKPT-090]`
- **Failure Recovery**: Spool to `/tmp/owen-telemetry-spool.jsonl` on transient queue lock and flush on daemon heartbeat.

### Step 91: Mission Ledger Completion & Routa Board Card Closure
- **Owner**: `Jake` | **MetaSkill**: `meta-18` | **Legacy `jb-*`**: `jb-act-mission-ledger`, `jb-act-board-queue`
- **Preconditions**: `CKPT-090` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/mission_ctl.py \
    --close-mission "$MISSION_ID" \
    --proof-hash "$PROOFPACKET_SEAL_HASH" \
    --ledger ~/rig-builds/jake-brain-v20/MISSIONS.jsonl \
    --close-board-card \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `MISSION_ID`, `PROOFPACKET_SEAL_HASH`, `MISSIONS.jsonl`
  - Output: Closed mission ledger entry and Routa board card receipt in `state.db::mission_closures[CKPT-091]`
- **Failure Recovery**: Refuse to mark board card `DONE` if `PROOFPACKET_SEAL_HASH` is missing.

### Step 92: `STATUS.md` & Operational Health Ledger Refresh
- **Owner**: `Jake+Owen` | **MetaSkill**: `meta-18` | **Legacy `jb-*`**: `jb-observe-status-md`, `jb-observe-issues`, `jb-observe-collect-log`
- **Preconditions**: `CKPT-091` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/refresh_status_md.py \
    --status-md ~/rig-builds/jake-brain-v20/STATUS.md \
    --issues-file ~/rig-builds/jake-brain-v20/ISSUES.jsonl \
    --collector-log ~/rig-builds/jake-brain-v20/logs/collector.log \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `STATUS.md`, `ISSUES.jsonl`, `collector.log`
  - Output: Updated `STATUS.md` health table, `state.db::status_refreshes[CKPT-092]`
- **Failure Recovery**: Never overwrite `LIVE.md` (`jb-memory-live-page-read`); only update `STATUS.md` through the single-writer status script.

### Step 93: Session Teardown (`jake-session-end`)
- **Owner**: `Jake` | **MetaSkill**: `meta-18` | **Legacy `jb-*`**: `jb-act-nudge`, `jb-learn-soak-read`
- **Preconditions**: `CKPT-092` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  ~/.rig/bin/jake-session-end \
    --session-id "$SESSION_ID" \
    --proof-hash "$PROOFPACKET_SEAL_HASH" \
    --soak-file ~/rig-builds/jake-brain-v20/SOAK.jsonl \
    --check-nudge-readonly \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `SESSION_ID`, `PROOFPACKET_SEAL_HASH`, `SOAK.jsonl`
  - Output: Session close receipt in `state.db::session_ends[CKPT-093]`
- **Failure Recovery**: Reap any orphaned subprocesses in the session process group and close temporary file descriptors.

### Step 94: Always-On Daemon Heartbeat & Watcher Reset
- **Owner**: `Jake+Owen` | **MetaSkill**: `meta-18` | **Legacy `jb-*`**: `jb-observe-watcher`, `jb-wire-mcp-status`, `jb-sense-forage-status`
- **Preconditions**: `CKPT-093` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/daemon_heartbeat.py \
    --pulse \
    --verify-watcher \
    --verify-mcp-online \
    --verify-forage-idle \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Watcher daemon, `jake-pai-mcp`, forage collector state
  - Output: `state.db::daemon_heartbeats[CKPT-094]`
- **Failure Recovery**: If heartbeat probe detects MCP or watcher drift, trigger supervised recycle before marking daemon `IDLE_READY`.

### Step 95: Next-Task Queue Readiness & Stage 8 Boundary Gate (`CKPT-S8-095`)
- **Owner**: `Jake+Owen` | **MetaSkill**: `meta-18` | **Legacy `jb-*`**: `jb-sense-recall-queue`, `jb-think-orient-rotation`
- **Preconditions**: Steps 87–94 completed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/seal_stage_boundary.py \
    --stage 8 \
    --checkpoint-id CKPT-S8-095 \
    --poll-next-task \
    --schema /Users/rig128gb/.aside/u/0/skills/user/jakebrain/workflows/handoff-schemas.json \
    --def-name StageBoundaryCheckpoint \
    --out /tmp/jakebrain-packets/CKPT-S8-095.json
  ```
- **Inputs / Outputs**:
  - Input: Checkpoints `CKPT-087..CKPT-094`, queue depth probes (`jb-sense-recall-queue`, `jb-think-orient-rotation`)
  - Output: `/tmp/jakebrain-packets/CKPT-S8-095.json`, `state.db::checkpoints[CKPT-S8-095]`, `FinalExecutiveReport.md`
- **Failure Recovery**: Hold daemon in `DRAINING` state if `CKPT-S8-095` fails schema validation or SQLite commit.

---

## Stage 8 Boundary Verification Checklist (`CKPT-S8-095`)
- [ ] `CKPT-S8-095.json` validates against `handoff-schemas.json#/$defs/StageBoundaryCheckpoint`
- [ ] Co-founder executive QA (`CKPT-087`) and Gate-D outward hold (`CKPT-088`) passed
- [ ] Single-writer lease released and isolated worktree removed cleanly
- [ ] `owen_to_jake_telemetry` envelope emitted and `MISSIONS.jsonl` closed with `proofpacket_seal_hash`
- [ ] `jake-session-end` exited `0` and always-on daemon heartbeat reset to `IDLE_READY`
