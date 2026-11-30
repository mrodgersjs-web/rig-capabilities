# Stage 01 Playbook: Intake, Intent Parsing & Memory Hydration (Steps 01–12)

## Stage Metadata
- **Stage ID**: `STAGE-01`
- **Step Range**: `Step 01` through `Step 12`
- **Primary Owner**: `Jake` (with `Jake+Owen` sensory forage probes at Steps 04–05)
- **MetaSkills Covered**: `meta-01`, `meta-02`, `meta-03`, `meta-04`, `meta-05`
- **Input Trigger**: Raw user/routine/RPC signal envelope arriving from `aside_chat`, `telegram`, `orca_terminal`, `routine_cron`, `autark_rpc`, or `voice_orb`
- **Exit Boundary Checkpoint**: `CKPT-S1-012`
- **Exit Handoff Contract**: `workflows/handoff-schemas.json#/$defs/IntentPacket`

---

## Operational SOP Runbook (Steps 01–12)

### Step 01: Codex-Parity Session Boot & Identity Greeting
- **Owner**: `Jake` | **MetaSkill**: `meta-01` | **Legacy `jb-*`**: `jb-govern-brief-rules`, `jb-think-brief-read`
- **Preconditions**: Session process started; `/Users/rig128gb/.jake/JAKE_PAI_SUBSTRATE.md` readable on disk.
- **Exact Command / MCP Invocation**:
  ```bash
  ~/.rig/bin/jake-greet --session-init --substrate /Users/rig128gb/.jake/JAKE_PAI_SUBSTRATE.md --brief ~/rig-builds/jake-brain-v20/BRIEF.md --json > /tmp/jake-boot-receipt.json
  ```
  Plus MCP call: `mcp__jake-pai__jake_bootstrap({ "account": "u0", "enforce_hard_floors": true })`
- **Inputs / Outputs**:
  - Input: `/Users/rig128gb/.jake/JAKE_PAI_SUBSTRATE.md`, `~/rig-builds/jake-brain-v20/BRIEF.md`
  - Output: `/tmp/jake-boot-receipt.json`, `state.db::sessions[CKPT-001]`
- **Failure Recovery**: If `jake_bootstrap` returns non-zero or substrate hash is missing, abort with exit code `2` (`EXIT_SUBSTRATE_UNAVAILABLE`) and append event to `ISSUES.jsonl`.

### Step 02: Dynamic Context Package & Spec Hydration
- **Owner**: `Jake` | **MetaSkill**: `meta-01` | **Legacy `jb-*`**: `jb-think-spec-read`, `jb-observe-status-md`
- **Preconditions**: `CKPT-001` committed in `state.db`.
- **Exact Command / MCP Invocation**:
  ```bash
  ~/.rig/bin/jake-load --context-budget 3000 --status-file ~/rig-builds/jake-brain-v20/STATUS.md --spec-file ~/rig-builds/jake-brain-v20/SPEC.md --json
  ```
  Plus RIG Memory OS call: `memory.get_context_package({ "task_hint": "<raw_signal_preview>", "max_tokens": 2500 })`
- **Inputs / Outputs**:
  - Input: `STATUS.md`, `SPEC.md`, RIG Memory OS context package
  - Output: `state.db::context_packages[CKPT-002]`
- **Failure Recovery**: On RIG Memory OS timeout, log `MEMORY_OS_PENDING_REFRESH` in `STATUS.md` and retry once after 1500ms; never fall back to unauthenticated stores.

### Step 03: Raw Signal Extraction & Intent Classification
- **Owner**: `Jake` | **MetaSkill**: `meta-01` | **Legacy `jb-*`**: `jb-think-brain-ask`
- **Preconditions**: `CKPT-002` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  /Users/rig128gb/.rig/bin/skill-surface route "$RAW_SIGNAL"
  ```
  Plus MCP call: `mcp__jake-pai__brain_ask({ "question": "$RAW_SIGNAL", "k": 10, "agent": "jake" })`
- **Inputs / Outputs**:
  - Input: `$RAW_SIGNAL` string and channel metadata
  - Output: `state.db::intent_drafts[CKPT-003]` containing `domain_lane`, `primary_objective`, `deliverable_type`, `urgency_slot`, `is_outward_facing`
- **Failure Recovery**: If `skill-surface route` returns no classifier match, run `/Users/rig128gb/.rig/bin/skill-surface find "$KEYWORDS"` and mark routing provenance in `intent_drafts`.

### Step 04: Sensory Forage Collector & Egress Audit
- **Owner**: `Jake+Owen` | **MetaSkill**: `meta-02` | **Legacy `jb-*`**: `jb-sense-forage-status`, `jb-sense-forage-records`, `jb-sense-forage-allowlist`, `jb-sense-forage-egress`
- **Preconditions**: `CKPT-003` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/forage_ctl.py \
    --status \
    --records-limit 25 \
    --verify-allowlist \
    --verify-egress \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Forage collector SQLite/JSONL spool, personal-lane allowlist policy, egress terms manifest
  - Output: `state.db::forage_audit[CKPT-004]`
- **Failure Recovery**: Any record failing `jb-sense-forage-allowlist` or `jb-sense-forage-egress` is moved to `forage_quarantine.jsonl` and excluded from Stage 1 hydration.

### Step 05: OmniScout & Recall Ingest Queue Depth Probe
- **Owner**: `Jake+Owen` | **MetaSkill**: `meta-02` | **Legacy `jb-*`**: `jb-sense-omniscout-topics`, `jb-sense-omniscout-out`, `jb-sense-recall-queue`, `jb-memory-ingest-contract`
- **Preconditions**: `CKPT-004` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/omniscout_bridge.py \
    --propose-topics \
    --read-out \
    --recall-queue-depth \
    --validate-contract ~/rig-builds/jake-brain-v20/contracts/INGEST-CONTRACT-v1.json \
    --json
  ```
- **Inputs / Outputs**:
  - Input: rig28gb OmniScout output directory, Recall queue status, `INGEST-CONTRACT-v1.json`
  - Output: `state.db::ingest_probe[CKPT-005]`
- **Failure Recovery**: If Recall queue depth `> 500` or contract check fails, throttle non-urgent forage ingestion and record backpressure state.

### Step 06: Episodic & Live Memory Page Hydration
- **Owner**: `Jake` | **MetaSkill**: `meta-03` | **Legacy `jb-*`**: `jb-memory-aside-memory-read`, `jb-memory-live-page-read`, `jb-learn-episodic-read`, `jb-learn-history-page`
- **Preconditions**: `CKPT-005` committed; `domain_lane` resolved.
- **Exact Command / MCP Invocation**:
  Invoke RIG Memory OS `memory.read_knowledge` across:
  1. `/Users/rig128gb/.aside/u/0/memory/<lane_page>.md` (`jb-memory-aside-memory-read`)
  2. `~/rig-builds/jake-brain-v20/LIVE.md` (`jb-memory-live-page-read` — strictly read-only)
  3. `/Users/rig128gb/.aside/u/0/memory/episodic/$(date +%Y-%m-%d).md` (`jb-learn-episodic-read`)
  4. `~/rig-builds/jake-brain-v20/HISTORY.md` (`jb-learn-history-page`)
- **Inputs / Outputs**:
  - Input: Memory page references and pagination offsets
  - Output: `state.db::episodic_hydration[CKPT-006]` (preserving `sha256` content hashes)
- **Failure Recovery**: Follow `next_offset` until full correction history is read; never write to `LIVE.md`.

### Step 07: Semantic Graph, Recall Cards & GBrain Deep Lookup
- **Owner**: `Jake` | **MetaSkill**: `meta-03` | **Legacy `jb-*`**: `jb-memory-recall-query`, `jb-content-recall-features`, `jb-learn-research-read`
- **Preconditions**: `CKPT-006` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/recall_query.py \
    --query "$PRIMARY_OBJECTIVE" \
    --include-features-note \
    --include-research-logs \
    --top-k 15 \
    --json
  ```
  Plus MCP call: `mcp__jake-pai__gbrain_query({ "query": "$PRIMARY_OBJECTIVE", "limit": 15 })`
- **Inputs / Outputs**:
  - Input: Recall corpus, Recall features note, prior research logs, GBrain graph
  - Output: `state.db::semantic_hydration[CKPT-007]`
- **Failure Recovery**: If GBrain primary handle is busy, query read-only FTS5 replica with a 2000ms timeout.

### Step 08: Memory Pre-Flight Lint & Ceiling Verification
- **Owner**: `Jake` | **MetaSkill**: `meta-03` | **Legacy `jb-*`**: `jb-memory-memory-lint`, `jb-memory-history-ceiling`, `jb-memory-episode-idempotency`
- **Preconditions**: `CKPT-007` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  ~/.rig/bin/aside-memory-lint --only "$LANE_PAGE" --json
  python3 ~/rig-builds/jake-brain-v20/scripts/check_memory_ceiling.py --verify-l1-cap 3000 --verify-episode-idempotency --json
  ```
- **Inputs / Outputs**:
  - Input: Target semantic page, `MEMORY.md`, `USER.md`, episodic log hashes
  - Output: `state.db::memory_preflight[CKPT-008]`
- **Failure Recovery**: Inspect `finding_count` in JSON output (never trust exit code 0 alone). If `finding_count > 0`, schedule pre-write remediation before Stage 7.

### Step 09: Graveyard Anti-Pattern Lookup
- **Owner**: `Jake` | **MetaSkill**: `meta-04` | **Legacy `jb-*`**: `jb-observe-issues`, `jb-learn-soak-read`
- **Preconditions**: `CKPT-008` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  sqlite3 -json ~/rig-builds/jake-brain-v20/state.db \
    "SELECT tombstone_id, failed_pattern, avoidance_directive FROM graveyard_tombstones WHERE graveyard_tombstones MATCH '$PRIMARY_OBJECTIVE' LIMIT 10;"
  python3 ~/rig-builds/jake-brain-v20/scripts/issues_soak_reader.py --issues ~/rig-builds/jake-brain-v20/ISSUES.jsonl --soak ~/rig-builds/jake-brain-v20/SOAK.jsonl --json
  ```
- **Inputs / Outputs**:
  - Input: `state.db::graveyard_tombstones`, `ISSUES.jsonl`, `SOAK.jsonl`
  - Output: `state.db::graveyard_matches[CKPT-009]`
- **Failure Recovery**: Any exact match with a `PERMANENT_BLOCK` tombstone appends a mandatory constraint into `IntentPacket.graveyard_warnings`.

### Step 10: Learned Heuristics Injection
- **Owner**: `Jake` | **MetaSkill**: `meta-04` | **Legacy `jb-*`**: `jb-think-salience`, `jb-think-gap-plan`
- **Preconditions**: `CKPT-009` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/inject_heuristics.py \
    --heuristics /Users/rig128gb/.aside/u/0/skills/user/jakebrain/rules/learned-heuristics.json \
    --gap-plan ~/rig-builds/jake-brain-v20/GAP-PLAN.md \
    --rank-salience \
    --min-confidence 0.75 \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `rules/learned-heuristics.json`, `GAP-PLAN.md`, recent forage deltas
  - Output: `state.db::injected_heuristics[CKPT-010]`
- **Failure Recovery**: If `learned-heuristics.json` is malformed, load `learned-heuristics.json.bak` and flag for Stage 7 `self_learner.py` rebuild.

### Step 11: Hard-Floor Governance & Constraint Locking
- **Owner**: `Jake` | **MetaSkill**: `meta-05` | **Legacy `jb-*`**: `jb-govern-outward-check`, `jb-govern-minors-floor`, `jb-govern-secrets`, `jb-govern-banned-words`
- **Preconditions**: `CKPT-010` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/hard_floor_gate.py \
    --check-outward \
    --check-minors-and-james \
    --check-no-oracle \
    --check-secrets-keychain-only \
    --check-banned-words \
    --input-intent-draft CKPT-003 \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `CKPT-003` intent draft and hydrated context
  - Output: `state.db::hard_floor_locks[CKPT-011]`
- **Failure Recovery**: If any floor fails (`no_oracle_enforced == false`, minor PII exposure, raw secret in prompt, or unapproved outward action), immediately abort pipeline with `HARD_FLOOR_VETO`.

### Step 12: Repo State Snapshot & Stage 1 Boundary Gate (`CKPT-S1-012`)
- **Owner**: `Jake` | **MetaSkill**: `meta-05` | **Legacy `jb-*`**: `jb-wire-owners`
- **Preconditions**: Steps 01–11 completed and persisted in `state.db`.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/seal_stage_boundary.py \
    --stage 1 \
    --checkpoint-id CKPT-S1-012 \
    --owners-file ~/rig-builds/jake-brain-v20/OWNERS.md \
    --schema /Users/rig128gb/.aside/u/0/skills/user/jakebrain/workflows/handoff-schemas.json \
    --def-name IntentPacket \
    --out /tmp/jakebrain-packets/IntentPacket.json
  ```
- **Inputs / Outputs**:
  - Input: `OWNERS.md`, `git status --porcelain`, `git rev-parse HEAD`, checkpoints `CKPT-001..CKPT-011`
  - Output: `/tmp/jakebrain-packets/IntentPacket.json`, `state.db::checkpoints[CKPT-S1-012]`
- **Failure Recovery**: If `IntentPacket.json` fails Draft 2020-12 schema validation, roll back Stage 1 checkpoint transaction and re-execute the failing hydration step.

---

## Stage 1 Boundary Verification Checklist (`CKPT-S1-012`)
- [ ] `IntentPacket.json` validates cleanly against `handoff-schemas.json#/$defs/IntentPacket`
- [ ] `checkpoint_id == "CKPT-S1-012"` persisted in `state.db`
- [ ] All 6 boolean locks in `hard_floor_locks` evaluate to `true` (or `outward_gate_d_armed` set appropriately)
- [ ] `aside-memory-lint` pre-flight `finding_count` recorded
- [ ] `repo_snapshot.git_head_sha` matches live repository `HEAD`
