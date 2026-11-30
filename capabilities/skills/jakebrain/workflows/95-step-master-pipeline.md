# JakeBrain v20 — 95-Step Master Deterministic Execution Pipeline

## 1. Architecture Overview & Operational Invariants

The **JakeBrain v20 95-Step Master Pipeline** is the authoritative, crash-resumable standard operating procedure (SOP) governing how **Jake** (Co-Founder & Executive Architect), **Owen** (Autark Principal Engineer & Execution Engine), the **Council of High Intelligence + Roast Room** (18-Seat Advisory Board + 7-Icon Adversarial Red-Team Swarm), and the **Goldfish Verifier** (Zero-Context Independent Auditor) collaborate from initial intent intake to daemon reset.

### Core Execution Invariants
1. **Zero Silent Downgrades**: Model pins established via `mcp__jevrouter__jev_route` in Stage 2 are immutable for the run. Any provider failure triggers `provider-probe-first` diagnostics or returns `BLOCKED`/`DEFERRED`—never an unapproved model fallback.
2. **Evidence Through a Separate Tool Path**: No step or actor may self-certify completion. Owen builds; Goldfish-Verifier and hosted Jev (`rig-s1gate`) judge on an independent tool path (`done-claim-verification`).
3. **8 Stage Boundary Gates**: Execution halts at Steps `12`, `24`, `36`, `52`, `65`, `76`, `86`, and `95` until a schema-validated packet (`handoff-schemas.json`) and SQLite WAL checkpoint receipt (`CKPT-S1-012` .. `CKPT-S8-095`) are written to `state.db`.
4. **100% Legacy Preservation**: All 73 legacy `jb-*` step skills across the 13 v20 capability domains are preserved, mapped, and executable both standalone and inside their assigned pipeline steps.

### 18 MetaSkill Routing Matrix (`meta-01` .. `meta-18`)
| MetaSkill ID | Domain Name | Primary Owner | Pipeline Stages |
|---|---|---|---|
| `meta-01` | Codex-Parity Session Boot & Identity Hydration | `Jake` | Stage 1 |
| `meta-02` | Sensory Forage & OmniScout Signal Ingestion | `Jake+Owen` | Stage 1, Stage 4 |
| `meta-03` | Multi-Tier Memory Retrieval (Episodic/Semantic/Recall/GBrain) | `Jake` | Stage 1 |
| `meta-04` | Graveyard Anti-Pattern & Heuristic Pre-Flight | `Jake` | Stage 1, Stage 7 |
| `meta-05` | Hard-Floor Governance & Constraint Locking | `Jake` | Stage 1, Stage 5, Stage 8 |
| `meta-06` | Executive ROI, Salience & Move-Quality Scoring | `Jake` | Stage 2 |
| `meta-07` | Council of High Intelligence (18 Seats) & Roast Room (7 Icons) | `Council-Swarm` | Stage 2 |
| `meta-08` | DAG Synthesis, JevRouter Pinning & Rollback Anchoring | `Jake` | Stage 2 |
| `meta-09` | Git Worktree Isolation & Environment Provisioning | `Owen` | Stage 3 |
| `meta-10` | Jake-to-Owen RPC Bridge & Delegation Contract Signing | `Jake+Owen` | Stage 3, Stage 8 |
| `meta-11` | Iterative Code/System Synthesis & MCP Action Bus | `Owen` | Stage 4 |
| `meta-12` | Parallel `/swarm` Disjoint-Scope Orchestration | `Jake+Owen` | Stage 4 |
| `meta-13` | Domain Synthesis (Content Ingest, Coach James, Build Checks) | `Owen` | Stage 4 |
| `meta-14` | Static, Unit, Math Fixture & Runtime Smoke Verification | `Owen` | Stage 5 |
| `meta-15` | Zero-Context Goldfish Audit, Jev `s1gate` & E2E Proof Sealing | `Goldfish-Verifier` | Stage 5 |
| `meta-16` | `rigrescue` Fault Triage, Circuit Breaker & Self-Healing Loop | `Owen` | Stage 6 |
| `meta-17` | Memory Consolidation, `self_learner.py` & Staged Skill Diffing | `Jake+Owen` | Stage 7 |
| `meta-18` | Co-Founder Sign-Off, Telemetry Flush & Daemon Heartbeat Reset | `Jake+Owen` | Stage 8 |

---

## 2. Stage 1 (Steps 01–12): Intake, Intent Parsing & Memory Hydration
**Playbook**: `workflows/stage-01-intake-hydration.md` | **Boundary Gate**: `CKPT-S1-012` (`IntentPacket`)

### Step 01: Codex-Parity Session Boot & Identity Greeting
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-01`
- **Legacy `jb-*` Mapping**: `jb-govern-brief-rules`, `jb-think-brief-read`
- **Action & Exact Tool/CLI Binding**: Invoke `~/.rig/bin/jake-greet --session-init --json` and `mcp__jake-pai__jake_bootstrap` to initialize the session ledger, verify canonical identity against `/Users/rig128gb/.jake/JAKE_PAI_SUBSTRATE.md`, and load `~/rig-builds/jake-brain-v20/BRIEF.md` hard rules.
- **Output/Checkpoint Artifact**: `state.db::sessions[CKPT-001]` + `/tmp/jake-boot-receipt.json`
- **Failure/Rollback Path**: If `jake_bootstrap` or substrate read fails, abort session initialization immediately with `EXIT_SUBSTRATE_UNAVAILABLE (2)` and log to `ISSUES.jsonl`.

### Step 02: Dynamic Context Package & Spec Hydration
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-01`
- **Legacy `jb-*` Mapping**: `jb-think-spec-read`, `jb-observe-status-md`
- **Action & Exact Tool/CLI Binding**: Run `~/.rig/bin/jake-load --context-budget 3000 --json`, call `memory.get_context_package` via RIG Memory OS MCP, and inspect `STATUS.md` (`jb-observe-status-md`) plus the architecture specification (`jb-think-spec-read`).
- **Output/Checkpoint Artifact**: `state.db::context_packages[CKPT-002]`
- **Failure/Rollback Path**: On RIG Memory OS timeout, report `MEMORY_OS_PENDING_REFRESH`, set degraded flag in `STATUS.md`, and retry once before halting.

### Step 03: Raw Signal Extraction & Intent Classification
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-01`
- **Legacy `jb-*` Mapping**: `jb-think-brain-ask`
- **Action & Exact Tool/CLI Binding**: Parse incoming prompt/event envelope using `/Users/rig128gb/.rig/bin/skill-surface route "<raw_signal>"` and `mcp__jake-pai__brain_ask` (`jb-think-brain-ask`) with `k=10, agent="jake"` to classify domain lane, deliverable type, and Mike-Time urgency slot.
- **Output/Checkpoint Artifact**: `state.db::intent_drafts[CKPT-003]`
- **Failure/Rollback Path**: If signal classification confidence `< 0.70`, route to `/Users/rig128gb/.rig/bin/skill-surface find` and tag uncertainty explicitly in `intent_drafts`.

### Step 04: Sensory Forage Collector & Egress Audit
- **Owner**: `Jake+Owen`
- **MetaSkill ID**: `meta-02`
- **Legacy `jb-*` Mapping**: `jb-sense-forage-status`, `jb-sense-forage-records`, `jb-sense-forage-allowlist`, `jb-sense-forage-egress`
- **Action & Exact Tool/CLI Binding**: Execute `python3 ~/rig-builds/jake-brain-v20/scripts/forage_ctl.py --status --records-limit 25 --verify-allowlist --verify-egress --json` to read collector counts (`jb-sense-forage-status`), list newest records (`jb-sense-forage-records`), enforce the personal-lane allowlist floor (`jb-sense-forage-allowlist`), and confirm egress terms (`jb-sense-forage-egress`).
- **Output/Checkpoint Artifact**: `state.db::forage_audit[CKPT-004]`
- **Failure/Rollback Path**: Quarantine any forage record failing allowlist or egress validation into `forage_quarantine.jsonl` and exclude from hydration.

### Step 05: OmniScout & Recall Ingest Queue Depth Probe
- **Owner**: `Jake+Owen`
- **MetaSkill ID**: `meta-02`
- **Legacy `jb-*` Mapping**: `jb-sense-omniscout-topics`, `jb-sense-omniscout-out`, `jb-sense-recall-queue`, `jb-memory-ingest-contract`
- **Action & Exact Tool/CLI Binding**: Query rig28gb OmniScout output (`jb-sense-omniscout-out`), refresh candidate topic proposals (`jb-sense-omniscout-topics`), measure Recall queue backlog (`jb-sense-recall-queue`), and validate incoming items against `INGEST-CONTRACT-v1` (`jb-memory-ingest-contract`).
- **Output/Checkpoint Artifact**: `state.db::ingest_probe[CKPT-005]`
- **Failure/Rollback Path**: If Recall queue depth exceeds 500 unindexed items or violates `INGEST-CONTRACT-v1`, pause new non-critical forage admission and log backpressure alert.

### Step 06: Episodic & Live Memory Page Hydration
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-03`
- **Legacy `jb-*` Mapping**: `jb-memory-aside-memory-read`, `jb-memory-live-page-read`, `jb-learn-episodic-read`, `jb-learn-history-page`
- **Action & Exact Tool/CLI Binding**: Invoke `memory.read_knowledge` to load the domain lane page (`jb-memory-aside-memory-read`), read the machine-written live status page read-only (`jb-memory-live-page-read`), pull today's episodic ledger (`jb-learn-episodic-read`), and read the brain history page (`jb-learn-history-page`).
- **Output/Checkpoint Artifact**: `state.db::episodic_hydration[CKPT-006]`
- **Failure/Rollback Path**: Follow `next_offset` pagination on truncated pages; never mutate machine-written live pages during read hydration.

### Step 07: Semantic Graph, Recall Cards & GBrain Deep Lookup
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-03`
- **Legacy `jb-*` Mapping**: `jb-memory-recall-query`, `jb-content-recall-features`, `jb-learn-research-read`
- **Action & Exact Tool/CLI Binding**: Query Recall knowledge base (`jb-memory-recall-query`), check Recall feature notes (`jb-content-recall-features`), inspect prior research logs (`jb-learn-research-read`), and execute `mcp__jake-pai__gbrain_query` across semantic entities matching the parsed intent.
- **Output/Checkpoint Artifact**: `state.db::semantic_hydration[CKPT-007]`
- **Failure/Rollback Path**: If GBrain index is locked by a concurrent checkpoint, fall back to SQLite FTS5 read-only snapshot replica.

### Step 08: Memory Pre-Flight Lint & Ceiling Verification
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-03`
- **Legacy `jb-*` Mapping**: `jb-memory-memory-lint`, `jb-memory-history-ceiling`, `jb-memory-episode-idempotency`
- **Action & Exact Tool/CLI Binding**: Run `~/.rig/bin/aside-memory-lint --only <lane_page> --json` (`jb-memory-memory-lint`) inspecting `finding_count` (never exit code alone), verify L1 + history byte ceiling (`jb-memory-history-ceiling`), and check episode hash idempotency (`jb-memory-episode-idempotency`).
- **Output/Checkpoint Artifact**: `state.db::memory_preflight[CKPT-008]`
- **Failure/Rollback Path**: If `finding_count > 0` or L1 token estimate `> 3000`, schedule mandatory L1 displacement trim before Stage 7 writes.

### Step 09: Graveyard Anti-Pattern Lookup
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-04`
- **Legacy `jb-*` Mapping**: `jb-observe-issues`, `jb-learn-soak-read`
- **Action & Exact Tool/CLI Binding**: Query `state.db::graveyard_tombstones` and `ISSUES.jsonl` (`jb-observe-issues`) plus prior soak test records (`jb-learn-soak-read`) using cosine/keyword similarity against the proposed task objective to surface past dead-ends and regressions.
- **Output/Checkpoint Artifact**: `state.db::graveyard_matches[CKPT-009]`
- **Failure/Rollback Path**: If the proposed approach exactly matches a `PERMANENT_BLOCK` tombstone in the Graveyard, halt the path and inject the recorded avoidance directive.

### Step 10: Learned Heuristics Injection
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-04`
- **Legacy `jb-*` Mapping**: `jb-think-salience`, `jb-think-gap-plan`
- **Action & Exact Tool/CLI Binding**: Load active rules from `/Users/rig128gb/.aside/u/0/skills/user/jakebrain/rules/learned-heuristics.json`, rank recent forage shifts by salience (`jb-think-salience`), and merge with the active brain gap plan (`jb-think-gap-plan`).
- **Output/Checkpoint Artifact**: `state.db::injected_heuristics[CKPT-010]`
- **Failure/Rollback Path**: If `learned-heuristics.json` fails JSON schema validation, load the last signed `.bak` snapshot and log a heuristic corruption warning.

### Step 11: Hard-Floor Governance & Constraint Locking
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-05`
- **Legacy `jb-*` Mapping**: `jb-govern-outward-check`, `jb-govern-minors-floor`, `jb-govern-secrets`, `jb-govern-banned-words`
- **Action & Exact Tool/CLI Binding**: Run deterministic policy checks confirming inward-only or Gate-D draft hold (`jb-govern-outward-check`), zero minor/James personal content leakage (`jb-govern-minors-floor`), keychain-only secret references (`jb-govern-secrets`), banned-word exclusion (`jb-govern-banned-words`), and the standing No-Oracle rule (`doctrine/no-oracle.md`).
- **Output/Checkpoint Artifact**: `state.db::hard_floor_locks[CKPT-011]`
- **Failure/Rollback Path**: Any hard-floor violation triggers an immediate `HARD_FLOOR_VETO` abort; never self-waive.

### Step 12: Repo State Snapshot & Stage 1 Boundary Gate (`CKPT-S1-012`)
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-05`
- **Legacy `jb-*` Mapping**: `jb-wire-owners`
- **Action & Exact Tool/CLI Binding**: Inspect code/component ownership via `jb-wire-owners`, capture `git status --porcelain` and `git rev-parse HEAD`, assemble the schema-valid `IntentPacket`, validate against `workflows/handoff-schemas.json#/$defs/IntentPacket`, and commit checkpoint `CKPT-S1-012` to `state.db`.
- **Output/Checkpoint Artifact**: `state.db::checkpoints[CKPT-S1-012]` + `IntentPacket.json`
- **Failure/Rollback Path**: If `IntentPacket` schema validation fails, reject Stage 1 completion and re-run missing hydration steps.

> **STAGE 1 BOUNDARY GATE (`CKPT-S1-012`)**: Verified by `python3 -c 'import json, jsonschema; ...'` against `IntentPacket`. Must confirm `hard_floor_locks` are all `true`, `finding_count` recorded, and `repo_snapshot.git_head_sha` captured before Stage 2 unlocks.

---

## 3. Stage 2 (Steps 13–24): Executive Architecture & Jake-CEO Planning
**Playbook**: `workflows/stage-02-executive-planning.md` | **Boundary Gate**: `CKPT-S2-024` (`ExecutivePlanPacket`)

### Step 13: Orient Rotation & Move-Candidate Enumeration
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-06`
- **Legacy `jb-*` Mapping**: `jb-think-orient-rotation`, `jb-decide-kpi-read`
- **Action & Exact Tool/CLI Binding**: Read current lane KPIs (`jb-decide-kpi-read`) and apply the orient rotation (`jb-think-orient-rotation`) via `mcp__jake-pai__orient_moves` to generate candidate execution architectures grounded in `IntentPacket`.
- **Output/Checkpoint Artifact**: `state.db::candidate_moves[CKPT-013]`
- **Failure/Rollback Path**: If zero candidate moves improve the target lane KPI, halt planning and escalate to `goal-blocked`.

### Step 14: Executive ROI & Move-Quality Card Scoring
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-06`
- **Legacy `jb-*` Mapping**: `jb-decide-move-quality`
- **Action & Exact Tool/CLI Binding**: Score each candidate architecture with the move-quality rubric (`jb-decide-move-quality`) evaluating KPI delta, token cost, latency, and maintenance surface area (enforcing "breadth is the failure mode").
- **Output/Checkpoint Artifact**: `state.db::roi_scores[CKPT-014]`
- **Failure/Rollback Path**: Reject any candidate scoring `< 7.0/10` or classified as `L4_REJECT`; re-orient or prune scope.

### Step 15: Blast-Radius Analysis & HOLD-DEPLOY Verification
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-06`
- **Legacy `jb-*` Mapping**: `jb-decide-hold-check`, `jb-observe-cycles`
- **Action & Exact Tool/CLI Binding**: Check `HOLD-DEPLOY` status and interview-mode freeze flags (`jb-decide-hold-check`), verify 24-hour cycle count is below the 48-cycle cap (`jb-observe-cycles`), and classify file/system blast radius (`FULLY_REVERSIBLE` vs `SNAPSHOT_GUARDED` vs `IRREVERSIBLE_GATED`).
- **Output/Checkpoint Artifact**: `state.db::blast_radius[CKPT-015]`
- **Failure/Rollback Path**: If `HOLD-DEPLOY` is active or cycle count `>= 48`, park the plan in `held_plans` and exit cleanly.

### Step 16: Council of High Intelligence Convening (18 Document-Backed Seats)
- **Owner**: `Council-Swarm`
- **MetaSkill ID**: `meta-07`
- **Legacy `jb-*` Mapping**: `jb-decide-council`
- **Action & Exact Tool/CLI Binding**: Invoke `/council-of-high-intelligence` (`jb-decide-council`) via `mcp__jake-pai__council_convene --seats 18 --require-doc-ids --json`. Enforce the BuildPartner rule: every council seat MUST load an explicit doctrine/corpus `backing_doc_id` (no doc ID behind it = no seat).
- **Output/Checkpoint Artifact**: `state.db::council_deliberation[CKPT-016]`
- **Failure/Rollback Path**: Drop any seat lacking a verified `backing_doc_id`; if quorum `< 12` valid seats, re-hydrate corpus index and retry.

### Step 17: Roast Room Adversarial Red-Team Swarm (7 Icons)
- **Owner**: `Council-Swarm`
- **MetaSkill ID**: `meta-07`
- **Legacy `jb-*` Mapping**: `jb-act-ceo-consult`
- **Action & Exact Tool/CLI Binding**: Convene the 7-Icon Roast Room adversarial swarm (`mcp__jake-pai__roast_room_attack --icons 7 --json`) and run the CEO brain consult probe (`jb-act-ceo-consult`) to attack assumptions, edge cases, silent failure modes, and security/governance gaps in the top candidate plan.
- **Output/Checkpoint Artifact**: `state.db::roast_attacks[CKPT-017]`
- **Failure/Rollback Path**: If any Roast Icon uncovers an unmitigated fatal flaw (`HARD_FLOOR`, data loss, or lock contention), mark verdict `AMEND_REQUIRED`.

### Step 18: Adversarial Synthesis & CouncilRoastVerdict Sealing
- **Owner**: `Council-Swarm`
- **MetaSkill ID**: `meta-07`
- **Legacy `jb-*` Mapping**: `jb-content-consensus`
- **Action & Exact Tool/CLI Binding**: Reconcile the 18 Council seat votes and 7 Roast Room attack vectors against consensus evidence (`jb-content-consensus`), compute composite score, and emit a schema-valid `CouncilRoastVerdict` JSON packet.
- **Output/Checkpoint Artifact**: `state.db::verdicts[CKPT-018]` + `CouncilRoastVerdict.json`
- **Failure/Rollback Path**: If `gate_decision == "BLOCK"`, abort pipeline and log blocking objections; if `AMEND_REQUIRED`, fold `mandatory_amendments` into Step 19.

### Step 19: CARD-n Change Proposal & Done-Test Specification
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-08`
- **Legacy `jb-*` Mapping**: `jb-decide-card-write`
- **Action & Exact Tool/CLI Binding**: Author the formal `CARD-n` change proposal (`jb-decide-card-write`) incorporating all mandatory amendments from `CouncilRoastVerdict`, specifying exact diff bounds, deterministic `done_test` command (which must fail before work and exit 0 after), and rollback procedure.
- **Output/Checkpoint Artifact**: `state.db::change_cards[CKPT-019]`
- **Failure/Rollback Path**: Reject any `CARD-n` lacking an executable `done_test` command.

### Step 20: Execution DAG Construction & Parallel Dependency Proof
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-08`
- **Legacy `jb-*` Mapping**: `jb-wire-bridge-plan`
- **Action & Exact Tool/CLI Binding**: Construct the execution Directed Acyclic Graph (DAG) and memory bridge plan (`jb-wire-bridge-plan`). Enforce the BuildPartner **No Fake Waiting** rule: name every node's real input; nodes that do not consume another node's output are marked parallel with disjoint write scopes.
- **Output/Checkpoint Artifact**: `state.db::execution_dags[CKPT-020]`
- **Failure/Rollback Path**: If topological sort detects a cycle or overlapping write globs between parallel siblings, repartition the DAG before proceeding.

### Step 21: JevRouter Capability & Model Pinning
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-08`
- **Legacy `jb-*` Mapping**: `jb-decide-jev-route`
- **Action & Exact Tool/CLI Binding**: Call `mcp__jevrouter__jev_route` (`jb-decide-jev-route`) for every DAG node and swarm worker slice, recording the returned `decision_id`, explicit `model_pin`, and `fallback: BLOCKED (do not silently downgrade)` policy.
- **Output/Checkpoint Artifact**: `state.db::model_pins[CKPT-021]`
- **Failure/Rollback Path**: If `jev_route` is unreachable, run `provider-probe-first` against LiteLLM (`127.0.0.1:18770`) and return `DEFERRED`—never self-assign an unrouted fallback model.

### Step 22: Mission Registration & Ledger Append
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-08`
- **Legacy `jb-*` Mapping**: `jb-act-mission-add`, `jb-act-mission-ledger`
- **Action & Exact Tool/CLI Binding**: Register the mission and its runnable `done_test` (`jb-act-mission-add`) and append the immutable mission start record to the mission ledger (`jb-act-mission-ledger`).
- **Output/Checkpoint Artifact**: `state.db::missions[CKPT-022]`
- **Failure/Rollback Path**: On ledger lock contention, back off with exponential jitter (250ms, 500ms, 1000ms) and verify single-writer lease.

### Step 23: Pre-Execution Rollback Anchor Creation
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-08`
- **Legacy `jb-*` Mapping**: `jb-observe-watcher`
- **Action & Exact Tool/CLI Binding**: Inspect watcher workflow state (`jb-observe-watcher`), create a signed git tag/stash anchor (`git tag -f jakebrain-rollback-<plan_id>`) and tar.zst backup of targeted state files under `/tmp/jakebrain-backups/<plan_id>.tar.zst`.
- **Output/Checkpoint Artifact**: `state.db::rollback_anchors[CKPT-023]`
- **Failure/Rollback Path**: If backup archive creation or SHA-256 verification fails, halt before Stage 3 provisioning.

### Step 24: ExecutivePlanPacket Assembly & Stage 2 Boundary Gate (`CKPT-S2-024`)
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-08`
- **Legacy `jb-*` Mapping**: `jb-act-nudge`
- **Action & Exact Tool/CLI Binding**: Check the nudge log without re-arming paused jobs (`jb-act-nudge`), serialize `ExecutivePlanPacket.json`, validate against `workflows/handoff-schemas.json#/$defs/ExecutivePlanPacket`, and commit `CKPT-S2-024` to `state.db`.
- **Output/Checkpoint Artifact**: `state.db::checkpoints[CKPT-S2-024]` + `ExecutivePlanPacket.json`
- **Failure/Rollback Path**: If `ExecutivePlanPacket` fails schema validation or lacks a `PASS` `CouncilRoastVerdict`, block transition to Stage 3.

> **STAGE 2 BOUNDARY GATE (`CKPT-S2-024`)**: Verified against `ExecutivePlanPacket` schema. Must confirm `jev_decision_id` is non-empty, `silent_downgrade_blocked == true`, `CouncilRoastVerdict.gate_decision == "PASS"`, and `rollback_anchor` exists on disk.

---

## 4. Stage 3 (Steps 25–36): Jake-to-Owen Contract & Workspace Provisioning
**Playbook**: `workflows/stage-03-jake-owen-contract.md` | **Boundary Gate**: `CKPT-S3-036` (`DelegationContract`)

### Step 25: Git Worktree Isolation Provisioning
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-09`
- **Legacy `jb-*` Mapping**: `jb-wire-owners`
- **Action & Exact Tool/CLI Binding**: Create an isolated git worktree for Owen's execution lane via `git worktree add -b owen/<plan_id> /tmp/worktrees/<plan_id> <git_head_sha>` and verify path ownership against `jb-wire-owners`.
- **Output/Checkpoint Artifact**: `state.db::worktrees[CKPT-025]`
- **Failure/Rollback Path**: If worktree path exists or branch is dirty, prune stale worktrees with `git worktree prune` and recreate from clean `git_head_sha`.

### Step 26: Runtime Environment & Launchd Plist Audit
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-09`
- **Legacy `jb-*` Mapping**: `jb-wire-collector-plist`, `jb-wire-view-pull`
- **Action & Exact Tool/CLI Binding**: Audit runtime environment variables, inspect the collector launchd plist template without loading it (`jb-wire-collector-plist`), and verify the view pull script (`jb-wire-view-pull`) permissions and checksums.
- **Output/Checkpoint Artifact**: `state.db::env_audit[CKPT-026]`
- **Failure/Rollback Path**: If a required binary or keychain reference is missing, halt with `ENV_PREFLIGHT_FAILED` before touching code.

### Step 27: `jake-pai-mcp` Server Health & Contract Inspection
- **Owner**: `Jake+Owen`
- **MetaSkill ID**: `meta-10`
- **Legacy `jb-*` Mapping**: `jb-wire-mcp-status`, `jb-wire-mcp-source`
- **Action & Exact Tool/CLI Binding**: Probe `jake-pai-mcp` status (`jb-wire-mcp-status`) and inspect the MCP server source tool contracts (`jb-wire-mcp-source`) to confirm all 25 registered tools match the expected JSON-RPC schema version.
- **Output/Checkpoint Artifact**: `state.db::mcp_health[CKPT-027]`
- **Failure/Rollback Path**: If `jake-pai-mcp` is unresponsive, trigger a supervised stdio restart and re-probe within 5 seconds.

### Step 28: `~/.rig/bin/jake-owen` Bridge & Caller-Client Ping
- **Owner**: `Jake+Owen`
- **MetaSkill ID**: `meta-10`
- **Legacy `jb-*` Mapping**: `jb-act-caller-client`
- **Action & Exact Tool/CLI Binding**: Execute `~/.rig/bin/jake-owen ping --json` and test the caller-side brain client (`jb-act-caller-client`) to verify round-trip latency (`< 250ms`) and SQLite queue write access on `jake_to_owen_queue`.
- **Output/Checkpoint Artifact**: `state.db::bridge_ping[CKPT-028]`
- **Failure/Rollback Path**: If bridge ping fails, check Autark daemon socket and local RPC port; fall back to direct local queue file if RPC socket is recycling.

### Step 29: LiteLLM Gateway & Model Provider Probe
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-09`
- **Legacy `jb-*` Mapping**: `jb-decide-jev-route`
- **Action & Exact Tool/CLI Binding**: Enforce `provider-probe-first`: send a 16-token real completion probe to `http://127.0.0.1:18770/v1/chat/completions` using the pinned `model_pin` from `ExecutivePlanPacket` (`jb-decide-jev-route`).
- **Output/Checkpoint Artifact**: `state.db::provider_probes[CKPT-029]`
- **Failure/Rollback Path**: If provider returns HTTP 5xx or timeout, mark run `DEFERRED_PROVIDER_OUTAGE` immediately rather than misdiagnosing downstream gates.

### Step 30: Deterministic Dependency & Lockfile Verification
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-09`
- **Legacy `jb-*` Mapping**: `jb-build-deploy-preflight`
- **Action & Exact Tool/CLI Binding**: Compute SHA-256 checksums of `uv.lock`, `package-lock.json`, or `Cargo.lock` inside the isolated worktree and run deploy preflight dry-run checks (`jb-build-deploy-preflight`, never `--yes`).
- **Output/Checkpoint Artifact**: `state.db::dependency_locks[CKPT-030]`
- **Failure/Rollback Path**: On lockfile drift or unpinned dependency detection, restore lockfile from `git_head_sha` and forbid network package installs unless explicitly authorized in `CARD-n`.

### Step 31: Write-Scope Lock & Single-Writer Lease Acquisition
- **Owner**: `Jake+Owen`
- **MetaSkill ID**: `meta-10`
- **Legacy `jb-*` Mapping**: `jb-wire-owners`
- **Action & Exact Tool/CLI Binding**: Acquire a single-writer lease in `state.db::writer_leases` binding `allowed_globs` and `forbidden_globs` from `ExecutivePlanPacket` and verifying zero overlap with active sibling leases (`jb-wire-owners`).
- **Output/Checkpoint Artifact**: `state.db::writer_leases[CKPT-031]`
- **Failure/Rollback Path**: If an overlapping lease is held by an active session, wait up to 30s or abort with `WRITE_SCOPE_CONFLICT`.

### Step 32: MCP Tool Allowlist & Sandbox Policy Binding
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-10`
- **Legacy `jb-*` Mapping**: `jb-govern-outward-check`, `jb-wire-mcp-source`
- **Action & Exact Tool/CLI Binding**: Bind the exact subset of allowed `jake-pai-mcp` tools for Owen's contract based on `jb-wire-mcp-source` and confirm all outward/destructive tools are excluded or gated (`jb-govern-outward-check`).
- **Output/Checkpoint Artifact**: `state.db::tool_allowlists[CKPT-032]`
- **Failure/Rollback Path**: Any attempt to bind an unapproved outward tool causes contract assembly to fail closed.

### Step 33: Swarm Slice Partitioning & Disjoint Path Matrix
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-12`
- **Legacy `jb-*` Mapping**: `jb-act-board-queue`
- **Action & Exact Tool/CLI Binding**: Partition multi-slice deliverables into disjoint `swarm_slices` with per-slice `model_pin`, `disjoint_paths`, and `verify_cmd`, preparing board card payloads (`jb-act-board-queue`).
- **Output/Checkpoint Artifact**: `state.db::swarm_partitions[CKPT-033]`
- **Failure/Rollback Path**: Assert `set(slice_a.paths).isdisjoint(set(slice_b.paths))` across all slice pairs; fail immediately if any path overlaps.

### Step 34: Pre-Work Done-Test Baseline Red Check
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-09`
- **Legacy `jb-*` Mapping**: `jb-verify-verify-py`
- **Action & Exact Tool/CLI Binding**: Execute the target `done_test_spec.command` and `jb-verify-verify-py` against the unmodified worktree to prove the test fails today (or measures the baseline pre-change KPI accurately) before Owen writes any changes.
- **Output/Checkpoint Artifact**: `state.db::baseline_red_proof[CKPT-034]`
- **Failure/Rollback Path**: If the done-test passes vacuously before work begins, reject the done-test as tautological and return to Step 19 to strengthen it.

### Step 35: DelegationContract Cryptographic Signing
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-10`
- **Legacy `jb-*` Mapping**: `jb-govern-secrets`
- **Action & Exact Tool/CLI Binding**: Serialize `DelegationContract.json`, verify zero raw secrets (`jb-govern-secrets`), and compute its canonical HMAC/SHA-256 signature (`signature_sha256`).
- **Output/Checkpoint Artifact**: `state.db::contracts[CKPT-035]` + `DelegationContract.json`
- **Failure/Rollback Path**: If signature generation or schema check fails, invalidate contract ID and halt queue publication.

### Step 36: `jake_to_owen_queue` Enqueue & Stage 3 Boundary Gate (`CKPT-S3-036`)
- **Owner**: `Jake+Owen`
- **MetaSkill ID**: `meta-10`
- **Legacy `jb-*` Mapping**: `jb-act-board-queue`, `jb-act-caller-client`
- **Action & Exact Tool/CLI Binding**: Wrap `DelegationContract` in `OwenBridgeEnvelope`, validate against `workflows/handoff-schemas.json#/$defs/OwenBridgeEnvelope`, enqueue to `jake_to_owen_queue` via `~/.rig/bin/jake-owen enqueue --contract DelegationContract.json` and board queue (`jb-act-board-queue`), and record `CKPT-S3-036`.
- **Output/Checkpoint Artifact**: `state.db::checkpoints[CKPT-S3-036]` + `OwenBridgeEnvelope.json`
- **Failure/Rollback Path**: If queue acknowledgment is not received from Owen within 10s, retract lease and release worktree lock.

> **STAGE 3 BOUNDARY GATE (`CKPT-S3-036`)**: Verified against `DelegationContract` and `OwenBridgeEnvelope` schemas. Must confirm worktree exists, `jake_pai_mcp_online == true`, `jake_owen_bin_online == true`, disjoint write globs locked, and `signature_sha256` valid.

---

## 5. Stage 4 (Steps 37–52): Iterative Execution, Code/System Synthesis & MCP Action Bus
**Playbook**: `workflows/stage-04-execution-mcp-bus.md` | **Boundary Gate**: `CKPT-S4-052` (`StageBoundaryCheckpoint`)

### Step 37: Owen Contract Dequeue & Lease Verification
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-11`
- **Legacy `jb-*` Mapping**: `jb-act-caller-client`, `jb-wire-mcp-status`
- **Action & Exact Tool/CLI Binding**: Dequeue `OwenBridgeEnvelope` from `jake_to_owen_queue` via `~/.rig/bin/jake-owen dequeue --verify-hmac --json`, verify `signature_sha256`, and re-confirm active single-writer lease and MCP bus health (`jb-wire-mcp-status`).
- **Output/Checkpoint Artifact**: `state.db::active_executions[CKPT-037]`
- **Failure/Rollback Path**: On HMAC mismatch or expired TTL, move envelope to `owen_dead_letter_queue` and alert Jake.

### Step 38: AST & Repository Structural Mapping
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-11`
- **Legacy `jb-*` Mapping**: `jb-wire-mcp-source`, `jb-wire-owners`
- **Action & Exact Tool/CLI Binding**: Parse target symbols, module imports, and call graphs inside `allowed_globs` using `mcp__jake-pai__code_map` (`jb-wire-mcp-source`, `jb-wire-owners`).
- **Output/Checkpoint Artifact**: `state.db::ast_maps[CKPT-038]`
- **Failure/Rollback Path**: If target files are missing or outside `allowed_globs`, halt execution and request contract amendment.

### Step 39: Content Ingest & Rig28gb Scrape Execution (Domain Lane A)
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-13`
- **Legacy `jb-*` Mapping**: `jb-content-scrape-plan`, `jb-content-ingest-card`, `jb-build-scrape28-digest`
- **Action & Exact Tool/CLI Binding**: When the DAG includes content/corpus ingestion, execute the rig28gb content scrape plan (`jb-content-scrape-plan`), author the source ingest card (`jb-content-ingest-card`), and build/test the scrape28 daily digest in a local output directory (`jb-build-scrape28-digest`).
- **Output/Checkpoint Artifact**: `state.db::content_ingest_runs[CKPT-039]`
- **Failure/Rollback Path**: If any scraped payload fails `INGEST-CONTRACT-v1`, drop the batch and retain the prior digest snapshot.

### Step 40: Coach James & Behavioral Grounding Synthesis (Domain Lane B)
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-13`
- **Legacy `jb-*` Mapping**: `jb-coach-coach-read`, `jb-coach-bx-ground`, `jb-coach-coach-draft`, `jb-coach-coach-cite`
- **Action & Exact Tool/CLI Binding**: When the DAG targets the Coach James / TransformFit lane, read existing Coach James scripts (`jb-coach-coach-read`), ground behavioral claims via `/bxskill` (`jb-coach-bx-ground`), draft the updated script (`jb-coach-coach-draft`), and verify every line cites empirical evidence (`jb-coach-coach-cite`).
- **Output/Checkpoint Artifact**: `state.db::coach_synthesis[CKPT-040]`
- **Failure/Rollback Path**: Strip any uncited behavioral claim; never cross James's personal job-search lane with TransformFit product coaching.

### Step 41: Brain Program & Intel Module Dry-Run Synthesis (Domain Lane C)
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-13`
- **Legacy `jb-*` Mapping**: `jb-build-programs-dryrun`, `jb-build-intel-modules`, `jb-build-shadow-cycle`
- **Action & Exact Tool/CLI Binding**: Execute brain program dry-run builds and their done-tests (`jb-build-programs-dryrun`), run intel build modules on local data (`jb-build-intel-modules`), and replay past cycles through the dry shadow pipeline (`jb-build-shadow-cycle`).
- **Output/Checkpoint Artifact**: `state.db::build_dryruns[CKPT-041]`
- **Failure/Rollback Path**: If shadow cycle replay diverges from golden fixtures, abort mutation and log diff to `shadow_divergence.json`.

### Step 42: Typed `jake-pai-mcp` Tool Bus Execution (25 Tools)
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-11`
- **Legacy `jb-*` Mapping**: `jb-wire-mcp-status`, `jb-act-caller-client`
- **Action & Exact Tool/CLI Binding**: Dispatch required MCP tool invocations across the 25 typed tools exposed by `jake-pai-mcp`, validating every request and response payload against the tool's JSON Schema before persisting state.
- **Output/Checkpoint Artifact**: `state.db::mcp_call_ledger[CKPT-042]`
- **Failure/Rollback Path**: On schema validation error or tool timeout, trigger Stage 6 Step 66 fault capture if retry count exceeds 1.

### Step 43: Atomic Code & Artifact Mutation Inside Write Scope
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-11`
- **Legacy `jb-*` Mapping**: `jb-decide-card-write`
- **Action & Exact Tool/CLI Binding**: Apply atomic file writes and targeted edits strictly inside `write_scope_lock.allowed_globs` following `CARD-n` (`jb-decide-card-write`), writing to temporary `.tmp` siblings and calling `os.replace()` for crash atomicity.
- **Output/Checkpoint Artifact**: `state.db::file_mutations[CKPT-043]`
- **Failure/Rollback Path**: Pre-write hook blocks any path matching `forbidden_globs` and triggers immediate worktree reset if violated.

### Step 44: Parallel `/swarm` Worker Dispatch (Disjoint Slices)
- **Owner**: `Jake+Owen`
- **MetaSkill ID**: `meta-12`
- **Legacy `jb-*` Mapping**: `jb-act-board-queue`, `jb-decide-jev-route`
- **Action & Exact Tool/CLI Binding**: For multi-slice DAGs, dispatch model-pinned parallel swarm workers (`jb-decide-jev-route`, `jb-act-board-queue`) where each worker operates exclusively on its assigned `disjoint_paths` and runs its slice `verify_cmd`.
- **Output/Checkpoint Artifact**: `state.db::swarm_dispatches[CKPT-044]`
- **Failure/Rollback Path**: If any swarm worker attempts to downgrade its pinned model or fails its slice `verify_cmd`, mark that slice `BLOCKED` and isolate its diff.

### Step 45: Swarm Slice Collection & Conflict-Free Merge Verification
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-12`
- **Legacy `jb-*` Mapping**: `jb-verify-verify-py`
- **Action & Exact Tool/CLI Binding**: Collect completed outputs from all parallel swarm slices, verify `git status --porcelain` confirms every modified path belongs to its authoritative slice owner, and run `jb-verify-verify-py` across the merged tree.
- **Output/Checkpoint Artifact**: `state.db::swarm_merges[CKPT-045]`
- **Failure/Rollback Path**: On any unexpected cross-slice file touch, revert the offending slice and re-run sequentially.

### Step 46: Collector Log & Runtime Telemetry Stream Check
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-11`
- **Legacy `jb-*` Mapping**: `jb-observe-collect-log`, `jb-observe-status-md`
- **Action & Exact Tool/CLI Binding**: Inspect the collector log for runtime errors or warnings (`jb-observe-collect-log`) and verify `STATUS.md` reflects healthy execution (`jb-observe-status-md`).
- **Output/Checkpoint Artifact**: `state.db::collector_stream_check[CKPT-046]`
- **Failure/Rollback Path**: If collector log emits new tracebacks during execution, route immediately to Stage 6 fault recovery.

### Step 47: Intermediate SQLite `state.db` Checkpoint & WAL Flush
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-11`
- **Legacy `jb-*` Mapping**: `jb-memory-episode-idempotency`
- **Action & Exact Tool/CLI Binding**: Write intermediate execution state and idempotency keys (`jb-memory-episode-idempotency`) to `state.db` using `PRAGMA wal_checkpoint(PASSIVE);` to guarantee durability across mid-stage crashes.
- **Output/Checkpoint Artifact**: `state.db::wal_flushes[CKPT-047]`
- **Failure/Rollback Path**: If SQLite returns `SQLITE_BUSY`, wait 500ms on busy_timeout and verify no zombie reader holds a lock.

### Step 48: BAMA Agent CLI & JSON Contract Compliance Check
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-11`
- **Legacy `jb-*` Mapping**: `jb-build-programs-dryrun`
- **Action & Exact Tool/CLI Binding**: For any CLI or MCP surface touched, run `/Users/rig128gb/Developer/bama/skills/code/agent-cli/scripts/check-agent-cli.sh` and `bama audit-cli --json` alongside `jb-build-programs-dryrun` to confirm `<cli> <noun> <verb> --json` and exit codes `0..4`.
- **Output/Checkpoint Artifact**: `state.db::bama_cli_audit[CKPT-048]`
- **Failure/Rollback Path**: Fix any missing `--json` flag, non-standard exit code, or unguarded destructive action before advancing.

### Step 49: Idempotency Replay Probe (Double-Run Invariance)
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-11`
- **Legacy `jb-*` Mapping**: `jb-memory-episode-idempotency`, `jb-build-shadow-cycle`
- **Action & Exact Tool/CLI Binding**: Re-run the mutation/ingest step with the same `idempotency_key` (`jb-memory-episode-idempotency`, `jb-build-shadow-cycle`) and assert zero duplicate rows, zero duplicate files, and identical output SHA-256 hashes.
- **Output/Checkpoint Artifact**: `state.db::idempotency_proofs[CKPT-049]`
- **Failure/Rollback Path**: If second run alters state or duplicates records, add unique constraint / upsert guard and re-test.

### Step 50: In-Flight Resource & Cycle Budget Audit
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-11`
- **Legacy `jb-*` Mapping**: `jb-observe-cycles` (`goal-no-progress` guard)
- **Action & Exact Tool/CLI Binding**: Check elapsed turns, wall-clock seconds, and 24h cycle count (`jb-observe-cycles`) against `DelegationContract.budget_guardrails`, verifying positive KPI progress on every turn.
- **Output/Checkpoint Artifact**: `state.db::budget_audit[CKPT-050]`
- **Failure/Rollback Path**: After 3 consecutive turns with no new evidence, pause execution and invoke `goal-unstick` or `goal-budget-wrapup`.

### Step 51: Pre-Verification Artifact Inventory & Hashing
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-11`
- **Legacy `jb-*` Mapping**: `jb-verify-evidence-file`
- **Action & Exact Tool/CLI Binding**: Enumerate all created/modified files, compute byte counts and SHA-256 digests, and stage the manifest in the wire evidence directory (`jb-verify-evidence-file`).
- **Output/Checkpoint Artifact**: `state.db::artifact_manifests[CKPT-051]`
- **Failure/Rollback Path**: If any required artifact in `done_test_spec.required_artifacts` is zero bytes or missing, return to Step 43.

### Step 52: Execution Freeze & Stage 4 Boundary Gate (`CKPT-S4-052`)
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-11`
- **Legacy `jb-*` Mapping**: `jb-wire-mcp-status`
- **Action & Exact Tool/CLI Binding**: Transition writer lease to `READ_ONLY_VERIFICATION`, emit `StageBoundaryCheckpoint` (`CKPT-S4-052`), validate against `workflows/handoff-schemas.json#/$defs/StageBoundaryCheckpoint`, and hand off to Stage 5 verification.
- **Output/Checkpoint Artifact**: `state.db::checkpoints[CKPT-S4-052]`
- **Failure/Rollback Path**: If writer lease fails to transition to read-only, block Stage 5 start to prevent builder mutation during verification.

> **STAGE 4 BOUNDARY GATE (`CKPT-S4-052`)**: Builder mutations are now frozen. Verified by checking `artifact_hashes` non-empty, `idempotency_proofs` green, and writer lease mode set to `READ_ONLY_VERIFICATION`.

---

## 6. Stage 5 (Steps 53–65): Empirical Verification, Testing & Adversarial Audit
**Playbook**: `workflows/stage-05-verification-redteam.md` | **Boundary Gate**: `CKPT-S5-065` (`VerificationProofPacket`)

### Step 53: Static Analysis, Syntax & Schema Validation
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-14`
- **Legacy `jb-*` Mapping**: `jb-verify-verify-py`
- **Action & Exact Tool/CLI Binding**: Run `python3 ~/rig-builds/jake-brain-v20/scripts/verify.py --static --json` (`jb-verify-verify-py`), `ruff check`, `mypy`, or `jsonschema` validators across all modified files.
- **Output/Checkpoint Artifact**: `state.db::static_checks[CKPT-053]`
- **Failure/Rollback Path**: Any non-zero lint or type-check exit code routes immediately to Stage 6 Step 66 fault recovery.

### Step 54: Unit, Integration & Math Fixture Verification
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-14`
- **Legacy `jb-*` Mapping**: `jb-verify-math-fixtures`, `jb-build-intel-modules`
- **Action & Exact Tool/CLI Binding**: Execute the unit/integration test suite and verify deterministic mathematical and scoring fixtures against golden results (`jb-verify-math-fixtures`, `jb-build-intel-modules`).
- **Output/Checkpoint Artifact**: `state.db::unit_math_checks[CKPT-054]`
- **Failure/Rollback Path**: On any math fixture drift or unit test failure, capture failing assertion diff and route to Stage 6.

### Step 55: Runtime Smoke Test & Done-Judge Execution
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-14`
- **Legacy `jb-*` Mapping**: `jb-verify-judge-done`, `jb-verify-verify-py`
- **Action & Exact Tool/CLI Binding**: Execute the contract's `done_test_spec.command` alongside the brain done-judge (`jb-verify-judge-done`) and full `verify.py` suite (`jb-verify-verify-py`).
- **Output/Checkpoint Artifact**: `state.db::done_judge_runs[CKPT-055]`
- **Failure/Rollback Path**: If `done_test_spec.command` exits non-zero, mark verification `FAILED` and transition to Stage 6 self-healing loop.

### Step 56: Constraint & Diff Audit Against `IntentPacket`
- **Owner**: `Goldfish-Verifier`
- **MetaSkill ID**: `meta-15`
- **Legacy `jb-*` Mapping**: `jb-govern-brief-rules`, `jb-decide-card-write`
- **Action & Exact Tool/CLI Binding**: Compare `git diff <base_commit_sha>..HEAD` line-by-line against `IntentPacket` and `CARD-n` (`jb-decide-card-write`, `jb-govern-brief-rules`) using a separate tool path (`done-claim-verification`) to confirm zero scope creep, zero placeholder text, and zero truncated blocks.
- **Output/Checkpoint Artifact**: `state.db::diff_audits[CKPT-056]`
- **Failure/Rollback Path**: Any placeholder (`TODO`, `FIXME`, `similar to above`, `...`) or out-of-scope edit rejects the build immediately.

### Step 57: Secret Hygiene, Keychain-Only & Banned-Words Scan
- **Owner**: `Goldfish-Verifier`
- **MetaSkill ID**: `meta-05`
- **Legacy `jb-*` Mapping**: `jb-govern-secrets`, `jb-govern-banned-words`
- **Action & Exact Tool/CLI Binding**: Scan all produced files and logs for raw API keys/tokens (`jb-govern-secrets`—keychain names only) and lint all prose/docs against the Soul banned-word list (`unlock`, `empower`, `synergy`, `leverage`, `disrupt`, `hustle`, `utilize`, `iterate`, `optimize`) via `jb-govern-banned-words`.
- **Output/Checkpoint Artifact**: `state.db::hygiene_scans[CKPT-057]`
- **Failure/Rollback Path**: If any raw secret is detected, scrub immediately, rotate key via `rig-ops`, and block completion; if banned words appear, strip and re-verify.

### Step 58: Hard-Floor Compliance Audit (No-Oracle, Minors, Outward Hold)
- **Owner**: `Goldfish-Verifier`
- **MetaSkill ID**: `meta-05`
- **Legacy `jb-*` Mapping**: `jb-govern-minors-floor`, `jb-govern-outward-check`
- **Action & Exact Tool/CLI Binding**: Audit all artifacts to confirm zero Oracle outreach/mentions in job lanes, strict compliance with the minors and James lane floor (`jb-govern-minors-floor`), and inward-only execution (`jb-govern-outward-check`).
- **Output/Checkpoint Artifact**: `state.db::floor_audits[CKPT-058]`
- **Failure/Rollback Path**: Any floor violation triggers an unwaivable `BLOCK` and rolls back the worktree to `rollback_anchor`.

### Step 59: Population & Silent-Zero Validation
- **Owner**: `Goldfish-Verifier`
- **MetaSkill ID**: `meta-15`
- **Legacy `jb-*` Mapping**: `jb-sense-forage-records`, `jb-observe-issues`
- **Action & Exact Tool/CLI Binding**: Enforce `concepts/silent-zero-false-clean-validation.md`: for every `0` violation count or scan metric reported in Steps 53–58, verify the scanned population size (`N > 0`) so an empty glob or broken regex never passes as a false clean (`jb-sense-forage-records`, `jb-observe-issues`).
- **Output/Checkpoint Artifact**: `state.db::population_validations[CKPT-059]`
- **Failure/Rollback Path**: If scanned population `N == 0`, fail verification with `SILENT_ZERO_POPULATION_ERROR` and fix the target path/selector.

### Step 60: Zero-Context Goldfish Verifier Audit (EGM 0.1.1)
- **Owner**: `Goldfish-Verifier`
- **MetaSkill ID**: `meta-15`
- **Legacy `jb-*` Mapping**: `jb-verify-judge-done`
- **Action & Exact Tool/CLI Binding**: Run a zero-context Goldfish verification pass (`/elephantgoldfish review` / `goal-evaluate` / `jb-verify-judge-done`) that receives ONLY the original `IntentPacket`, the `done_test_spec`, and the final disk artifacts—with zero builder conversation history—to return `MET`, `NOT_MET`, or `IMPOSSIBLE`.
- **Output/Checkpoint Artifact**: `state.db::goldfish_audits[CKPT-060]`
- **Failure/Rollback Path**: If Goldfish returns `NOT_MET`, feed the exact deficit findings into Stage 6 Step 69 for remediation.

### Step 61: Hosted Jev `s1gate` Rubric Evaluation (Subject Required)
- **Owner**: `Goldfish-Verifier`
- **MetaSkill ID**: `meta-15`
- **Legacy `jb-*` Mapping**: `jb-verify-s1gate`
- **Action & Exact Tool/CLI Binding**: Invoke hosted Jev via `~/.local/bin/rig-gate gate --domain rig-gate --subject "<artifact_id>:<sha256>" --json` (`jb-verify-s1gate`), enforcing `gate-subject-required` (non-empty `subject_id_hash`) and reading `label` + `probabilities`.
- **Output/Checkpoint Artifact**: `state.db::jev_s1gate_receipts[CKPT-061]`
- **Failure/Rollback Path**: If hosted Jev is unreachable, return `DEFERRED` (never self-certify); if `label` is `BLOCK` or `ESCALATE`, halt completion and route to Stage 6 or Mike's queue.

### Step 62: UI & HTTP Surface End-to-End Smoke (`rig-e2e`)
- **Owner**: `Goldfish-Verifier`
- **MetaSkill ID**: `meta-15`
- **Legacy `jb-*` Mapping**: `jb-verify-e2e-view`
- **Action & Exact Tool/CLI Binding**: When any UI, view, or HTTP endpoint is touched, execute `~/.rig/bin/rig-e2e smoke <url>` (`jb-verify-e2e-view`) and capture `<suite>/.e2e/report.json` plus exit code `0`.
- **Output/Checkpoint Artifact**: `state.db::e2e_receipts[CKPT-062]`
- **Failure/Rollback Path**: If `rig-e2e` exits non-zero or report is missing, fail verification and route to Stage 6.

### Step 63: Evidence Filing in Wire Evidence Directory
- **Owner**: `Goldfish-Verifier`
- **MetaSkill ID**: `meta-15`
- **Legacy `jb-*` Mapping**: `jb-verify-evidence-file`
- **Action & Exact Tool/CLI Binding**: File all test logs, Jev receipts, Goldfish audit output, and artifact checksums under the canonical wire evidence directory (`jb-verify-evidence-file`).
- **Output/Checkpoint Artifact**: `state.db::evidence_files[CKPT-063]`
- **Failure/Rollback Path**: If evidence file write or read-back verification fails, retry write or abort before sealing.

### Step 64: Cryptographic ProofPacket Sealing (`proofpacket_seal`)
- **Owner**: `Goldfish-Verifier`
- **MetaSkill ID**: `meta-15`
- **Legacy `jb-*` Mapping**: `jb-verify-s1gate`, `jb-verify-evidence-file`
- **Action & Exact Tool/CLI Binding**: Invoke `mcp__jake-pai__proofpacket_seal` over the compiled evidence directory, binding `JEV-TEXT`, `JEV-IMAGE` (where visual), `subject_id_hash`, and artifact SHA-256 digests into an immutable `proofpacket_seal_hash`.
- **Output/Checkpoint Artifact**: `state.db::sealed_proofs[CKPT-064]`
- **Failure/Rollback Path**: Refuse to seal if any required sub-receipt (`static`, `goldfish`, `jev_s1gate`) is missing or unverified.

### Step 65: VerificationProofPacket Emit & Stage 5 Boundary Gate (`CKPT-S5-065`)
- **Owner**: `Goldfish-Verifier`
- **MetaSkill ID**: `meta-15`
- **Legacy `jb-*` Mapping**: `jb-verify-judge-done`
- **Action & Exact Tool/CLI Binding**: Serialize `VerificationProofPacket.json`, validate against `workflows/handoff-schemas.json#/$defs/VerificationProofPacket`, and commit `CKPT-S5-065` to `state.db`.
- **Output/Checkpoint Artifact**: `state.db::checkpoints[CKPT-S5-065]` + `VerificationProofPacket.json`
- **Failure/Rollback Path**: If `VerificationProofPacket` is green (`PASS`), Stage 6 operates in zero-fault pass-through audit mode; if any check failed, Stage 6 executes active self-healing.

> **STAGE 5 BOUNDARY GATE (`CKPT-S5-065`)**: Verified against `VerificationProofPacket` schema. Must confirm `different_tool_path_verified == true`, `goldfish_zero_context_audit.verdict == "MET"`, `jev_s1gate_receipt.label == "PASS"`, and `proofpacket_seal_hash` valid.

---

## 7. Stage 6 (Steps 66–76): Autonomous Fault Recovery & Self-Healing Loop
**Playbook**: `workflows/stage-06-fault-recovery-healer.md` | **Boundary Gate**: `CKPT-S6-076` (`StageBoundaryCheckpoint`)

### Step 66: Fault Telemetry, Stderr & Exit-Code Capture
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-16`
- **Legacy `jb-*` Mapping**: `jb-observe-collect-log`, `jb-observe-issues`
- **Action & Exact Tool/CLI Binding**: Capture full `stderr`, `stdout`, exit codes, and collector log tails (`jb-observe-collect-log`, `jb-observe-issues`) from any failed Stage 4 or Stage 5 step, or confirm zero-fault state if Stage 5 passed cleanly.
- **Output/Checkpoint Artifact**: `state.db::fault_captures[CKPT-066]`
- **Failure/Rollback Path**: Never truncate stack traces; store raw trace blobs under `/tmp/jakebrain-faults/<contract_id>/`.

### Step 67: `rigrescue` Deterministic Failure Signature Classification
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-16`
- **Legacy `jb-*` Mapping**: `jb-observe-status-md`
- **Action & Exact Tool/CLI Binding**: Run `/rigrescue` deterministic signature analyzer (`~/.rig/bin/rigrescue classify --log /tmp/jakebrain-faults/<contract_id>/stderr.log --json`) and cross-check `STATUS.md` degraded reasons (`jb-observe-status-md`) to classify the fault (`PROVIDER_OUTAGE`, `SYNTAX_ERROR`, `SCHEMA_DRIFT`, `LOCK_CONTENTION`, `ASSERTION_FAILURE`, `MCP_TRANSPORT_DROP`).
- **Output/Checkpoint Artifact**: `state.db::fault_signatures[CKPT-067]`
- **Failure/Rollback Path**: If signature is `PROVIDER_OUTAGE`, immediately invoke `provider-probe-first` and defer rather than mutating code.

### Step 68: Circuit Breaker & Retry Budget Evaluation
- **Owner**: `Jake+Owen`
- **MetaSkill ID**: `meta-16`
- **Legacy `jb-*` Mapping**: `jb-observe-cycles`
- **Action & Exact Tool/CLI Binding**: Evaluate `state.db::circuit_breakers` against `DelegationContract.budget_guardrails.circuit_breaker_max_retries` (max 3 attempts per signature) and 24-hour cycle cap (`jb-observe-cycles`).
- **Output/Checkpoint Artifact**: `state.db::circuit_breaker_state[CKPT-068]`
- **Failure/Rollback Path**: If `retry_count >= circuit_breaker_max_retries` (3 failures), trip the circuit breaker (`STATE = OPEN`) and jump directly to Step 72 auto-revert and `goal-blocked`.

### Step 69: Root-Cause Hypothesis Generation & Graveyard Cross-Check
- **Owner**: `Jake+Owen`
- **MetaSkill ID**: `meta-16`
- **Legacy `jb-*` Mapping**: `jb-think-brain-ask`, `jb-learn-research-read`
- **Action & Exact Tool/CLI Binding**: Formulate a falsifiable root-cause repair hypothesis via `jb-think-brain-ask` and prior research logs (`jb-learn-research-read`), checking `state.db::graveyard_tombstones` to ensure the proposed repair has not already failed in an earlier cycle.
- **Output/Checkpoint Artifact**: `state.db::repair_hypotheses[CKPT-069]`
- **Failure/Rollback Path**: If all candidate repair hypotheses collide with Graveyard tombstones, invoke `goal-unstick` to switch strategy or escalate.

### Step 70: Isolated Ephemeral Patch Synthesis
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-16`
- **Legacy `jb-*` Mapping**: `jb-decide-card-write`
- **Action & Exact Tool/CLI Binding**: Synthesize a minimal surgical repair patch in an ephemeral branch `owen/<plan_id>-heal-<attempt>` following `jb-decide-card-write` discipline without touching the primary branch until verified.
- **Output/Checkpoint Artifact**: `state.db::healing_patches[CKPT-070]`
- **Failure/Rollback Path**: Reject any healing patch that expands `allowed_globs` or weakens the `done_test_spec`.

### Step 71: Sandbox Regression & Fix Verification Run
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-16`
- **Legacy `jb-*` Mapping**: `jb-verify-verify-py`, `jb-verify-math-fixtures`
- **Action & Exact Tool/CLI Binding**: Execute the failing test plus the full regression suite (`jb-verify-verify-py`, `jb-verify-math-fixtures`) inside the ephemeral healing branch.
- **Output/Checkpoint Artifact**: `state.db::healing_test_runs[CKPT-071]`
- **Failure/Rollback Path**: If the repair passes all tests, fast-forward merge into `owen/<plan_id>` and re-enter Stage 5 Step 56 for Goldfish re-verification; if it fails, proceed to Step 72.

### Step 72: Automatic Git Worktree & State Rollback on Regression
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-16`
- **Legacy `jb-*` Mapping**: `jb-build-deploy-preflight`
- **Action & Exact Tool/CLI Binding**: On patch regression or open circuit breaker, execute deterministic rollback using `ExecutivePlanPacket.rollback_anchor.restore_command` (`git reset --hard jakebrain-rollback-<plan_id>`) and verify preflight clean state (`jb-build-deploy-preflight`).
- **Output/Checkpoint Artifact**: `state.db::rollback_executions[CKPT-072]`
- **Failure/Rollback Path**: If git reset fails due to untracked files, run `git clean -fd` inside the isolated worktree and restore from `/tmp/jakebrain-backups/<plan_id>.tar.zst`.

### Step 73: Dead-Letter Queue (`owen_dead_letter_queue`) Inspection & Replay
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-16`
- **Legacy `jb-*` Mapping**: `jb-act-caller-client`
- **Action & Exact Tool/CLI Binding**: Inspect `owen_dead_letter_queue` via `~/.rig/bin/jake-owen dlq-list --json` (`jb-act-caller-client`), replaying transient transport-dropped envelopes whose idempotency keys have not yet committed.
- **Output/Checkpoint Artifact**: `state.db::dlq_replays[CKPT-073]`
- **Failure/Rollback Path**: Permanently malformed envelopes are archived to `dlq_tombstones.jsonl` with an alert to `ISSUES.jsonl`.

### Step 74: `jake-pai-mcp` & Bridge Daemon Supervised Restart Recovery
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-16`
- **Legacy `jb-*` Mapping**: `jb-wire-mcp-status`, `jb-observe-watcher`
- **Action & Exact Tool/CLI Binding**: If `MCP_TRANSPORT_DROP` occurred, recycle the `jake-pai-mcp` worker process, verify watcher health (`jb-observe-watcher`), and re-confirm all 25 MCP tools online (`jb-wire-mcp-status`).
- **Output/Checkpoint Artifact**: `state.db::mcp_recoveries[CKPT-074]`
- **Failure/Rollback Path**: If MCP server fails to recover after 2 supervised restarts, mark `STATUS.md` degraded and escalate to `rig-ops`.

### Step 75: Fault Resolution Ledger & Failure Artifact Archival
- **Owner**: `Jake+Owen`
- **MetaSkill ID**: `meta-16`
- **Legacy `jb-*` Mapping**: `jb-observe-issues`, `jb-learn-soak-read`
- **Action & Exact Tool/CLI Binding**: Record every encountered fault signature, attempted repair, and resolution outcome into `ISSUES.jsonl` (`jb-observe-issues`) and update the soak stability ledger (`jb-learn-soak-read`).
- **Output/Checkpoint Artifact**: `state.db::fault_resolutions[CKPT-075]`
- **Failure/Rollback Path**: Ensure failed attempts are marked for mandatory Graveyard ingestion in Stage 7 Step 79.

### Step 76: Healer Convergence & Stage 6 Boundary Gate (`CKPT-S6-076`)
- **Owner**: `Jake+Owen`
- **MetaSkill ID**: `meta-16`
- **Legacy `jb-*` Mapping**: `jb-verify-judge-done`
- **Action & Exact Tool/CLI Binding**: Confirm either (a) zero faults occurred or all faults were healed and re-sealed with a valid `VerificationProofPacket` (`jb-verify-judge-done`), or (b) clean rollback completed with an honest `[blocked]` packet; write `CKPT-S6-076`.
- **Output/Checkpoint Artifact**: `state.db::checkpoints[CKPT-S6-076]`
- **Failure/Rollback Path**: Never advance a half-healed, unsealed worktree to Stage 7 memory consolidation as a "success".

> **STAGE 6 BOUNDARY GATE (`CKPT-S6-076`)**: Verified against `StageBoundaryCheckpoint` schema. Must confirm `circuit_breaker_state != "HALF_OPEN_DIRTY"`, `owen_dead_letter_queue` drained, and worktree is either `SEALED_GREEN` or `ROLLED_BACK_CLEAN`.

---

## 8. Stage 7 (Steps 77–86): Memory Consolidation, Graveyard Logging & Skill Compilation
**Playbook**: `workflows/stage-07-memory-consolidation.md` | **Boundary Gate**: `CKPT-S7-086` (`ConsolidationPacket`)

### Step 77: Run-to-Lesson Distillation
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-17`
- **Legacy `jb-*` Mapping**: `jb-learn-lessons`, `jb-learn-retro`
- **Action & Exact Tool/CLI Binding**: Distill the completed execution and verification telemetry into one dated, high-signal lesson line (`jb-learn-lessons`) and update the weekly brain retro accumulator (`jb-learn-retro`).
- **Output/Checkpoint Artifact**: `state.db::distilled_lessons[CKPT-077]`
- **Failure/Rollback Path**: Reject generic filler lessons; every lesson line must cite a concrete date, artifact/command, and behavioral rule.

### Step 78: Episodic Memory Write with Cryptographic Receipt
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-17`
- **Legacy `jb-*` Mapping**: `jb-memory-episode-idempotency`, `jb-learn-episodic-read`
- **Action & Exact Tool/CLI Binding**: Write the dated episodic record via `memory.write_knowledge` to `memory/episodic/<YYYY-MM-DD>.md`, supplying `expected_sha256` from pre-read (`jb-learn-episodic-read`) and a deterministic `idempotency_key` (`jb-memory-episode-idempotency`).
- **Output/Checkpoint Artifact**: `state.db::episodic_receipts[CKPT-078]`
- **Failure/Rollback Path**: Do not claim saved until the `new_sha256` write receipt returns; on CAS mismatch, re-read target file and retry append.

### Step 79: Graveyard Dead-End & Anti-Pattern Upsert
- **Owner**: `Jake+Owen`
- **MetaSkill ID**: `meta-04`
- **Legacy `jb-*` Mapping**: `jb-observe-issues`, `jb-learn-history-page`
- **Action & Exact Tool/CLI Binding**: Upsert any failed hypotheses or tripped circuit-breaker signatures from Stage 6 into `state.db::graveyard_tombstones` and the brain history page (`jb-learn-history-page`, `jb-observe-issues`) with explicit `permanent_guard` directives.
- **Output/Checkpoint Artifact**: `state.db::graveyard_upserts[CKPT-079]`
- **Failure/Rollback Path**: Verify tombstone FTS5 index updates atomically so the next Stage 1 Step 09 lookup immediately sees the new guard.

### Step 80: Semantic Knowledge Graph & GBrain Upsert
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-17`
- **Legacy `jb-*` Mapping**: `jb-memory-aside-memory-read`, `jb-wire-bridge-plan`
- **Action & Exact Tool/CLI Binding**: Execute the brain-to-Aside memory bridge plan (`jb-wire-bridge-plan`), upserting verified entities, architecture facts, and artifact paths into the domain semantic page (`jb-memory-aside-memory-read`) and GBrain graph.
- **Output/Checkpoint Artifact**: `state.db::semantic_upserts[CKPT-080]`
- **Failure/Rollback Path**: Never append detail back onto `MEMORY.md` or `USER.md` L1 indexes; all detail lives on semantic pages.

### Step 81: Semantic Contradiction Resolution & Temporal Supersession
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-17`
- **Legacy `jb-*` Mapping**: `jb-content-consensus`, `jb-memory-history-ceiling`
- **Action & Exact Tool/CLI Binding**: Reconcile newly ingested facts on the semantic page against prior dated claims (`jb-content-consensus`), moving superseded clauses to the dated archive section to respect the history ceiling (`jb-memory-history-ceiling`).
- **Output/Checkpoint Artifact**: `state.db::contradiction_resolutions[CKPT-081]`
- **Failure/Rollback Path**: Preserve verbatim archived clauses with dated provenance paths rather than silently deleting disputed history.

### Step 82: Post-Write `aside-memory-lint` Verification
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-17`
- **Legacy `jb-*` Mapping**: `jb-memory-memory-lint`
- **Action & Exact Tool/CLI Binding**: Run `~/.rig/bin/aside-memory-lint --only <modified_page> --json` (`jb-memory-memory-lint`), asserting `finding_count == 0` and verifying `MEMORY.md + USER.md <= 3000` estimated tokens (`bytes / 4`).
- **Output/Checkpoint Artifact**: `state.db::post_write_lint[CKPT-082]`
- **Failure/Rollback Path**: If `finding_count > 0` (e.g., an eaten `## History` heading or missing absolute date), repair immediately before advancing.

### Step 83: `self_learner.py` Heuristic Extraction to `rules/learned-heuristics.json`
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-17`
- **Legacy `jb-*` Mapping**: `jb-learn-lessons`, `jb-think-salience`
- **Action & Exact Tool/CLI Binding**: Run `python3 ~/rig-builds/jake-brain-v20/scripts/self_learner.py --input-checkpoint CKPT-S6-076 --output /Users/rig128gb/.aside/u/0/skills/user/jakebrain/rules/learned-heuristics.json --json` (`jb-learn-lessons`, `jb-think-salience`) to score, promote, and prune operational heuristics.
- **Output/Checkpoint Artifact**: `state.db::learned_heuristics_runs[CKPT-083]`
- **Failure/Rollback Path**: Validate `rules/learned-heuristics.json` after write; revert to pre-write backup if schema or confidence bounds (`0.0..1.0`) fail.

### Step 84: Procedural `SKILL.md` Evolution & Staged Diff Generation
- **Owner**: `Jake+Owen`
- **MetaSkill ID**: `meta-17`
- **Legacy `jb-*` Mapping**: `jb-think-gap-plan`, `jb-decide-card-write`
- **Action & Exact Tool/CLI Binding**: Compare run telemetry against the skill gap plan (`jb-think-gap-plan`) and generate a staged procedural `SKILL.md` diff under `/tmp/jakebrain-staged-skill-diffs/<plan_id>.patch` (`jb-decide-card-write`). Enforce governance: **never auto-apply `SKILL.md` mutations to production without verification gate sign-off**.
- **Output/Checkpoint Artifact**: `state.db::staged_skill_diffs[CKPT-084]`
- **Failure/Rollback Path**: If a script attempts direct in-place mutation of production `SKILL.md` during Step 84, block and redirect output to `/tmp/jakebrain-staged-skill-diffs/`.

### Step 85: Context Window Pruning & SQLite WAL `TRUNCATE` Checkpoint
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-17`
- **Legacy `jb-*` Mapping**: `jb-memory-history-ceiling`, `jb-memory-live-page-read`
- **Action & Exact Tool/CLI Binding**: Prune ephemeral working blobs older than the retention window (`jb-memory-history-ceiling`), verify read-only integrity of the live page (`jb-memory-live-page-read`), and run `sqlite3 state.db "PRAGMA wal_checkpoint(TRUNCATE); PRAGMA optimize;"`.
- **Output/Checkpoint Artifact**: `state.db::wal_truncate[CKPT-085]`
- **Failure/Rollback Path**: If `busy_frames > 0`, close dangling cursor handles and re-run `wal_checkpoint(TRUNCATE)` until WAL file size resets to 0.

### Step 86: ConsolidationPacket Assembly & Stage 7 Boundary Gate (`CKPT-S7-086`)
- **Owner**: `Jake+Owen`
- **MetaSkill ID**: `meta-17`
- **Legacy `jb-*` Mapping**: `jb-memory-memory-lint`
- **Action & Exact Tool/CLI Binding**: Assemble `ConsolidationPacket.json`, validate against `workflows/handoff-schemas.json#/$defs/ConsolidationPacket`, confirm `finding_count_after == 0` (`jb-memory-memory-lint`), and commit `CKPT-S7-086`.
- **Output/Checkpoint Artifact**: `state.db::checkpoints[CKPT-S7-086]` + `ConsolidationPacket.json`
- **Failure/Rollback Path**: Block transition to Stage 8 if `episodic_write_receipt` or `memory_lint_audit` is missing.

> **STAGE 7 BOUNDARY GATE (`CKPT-S7-086`)**: Verified against `ConsolidationPacket` schema. Must confirm `finding_count_after == 0`, `l1_token_budget_estimate <= 3000`, `auto_applied_to_production == false`, and `wal_checkpoint_status.busy_frames == 0`.

---

## 9. Stage 8 (Steps 87–95): Executive Sign-Off, Telemetry Emit & Always-On Daemon Reset
**Playbook**: `workflows/stage-08-signoff-daemon-reset.md` | **Boundary Gate**: `CKPT-S8-095` (`StageBoundaryCheckpoint`)

### Step 87: Jake Co-Founder Executive QA & Deliverable Read-Back
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-18`
- **Legacy `jb-*` Mapping**: `jb-act-ceo-consult`, `jb-decide-kpi-read`
- **Action & Exact Tool/CLI Binding**: Perform final Co-Founder executive QA (`jb-act-ceo-consult`): read back the final deliverable from disk, compare against `IntentPacket.parsed_intent.primary_objective` and updated lane KPIs (`jb-decide-kpi-read`), and verify Soul voice standards (concise, candid, answer first, zero hype).
- **Output/Checkpoint Artifact**: `state.db::executive_qa[CKPT-087]`
- **Failure/Rollback Path**: If the deliverable fails the "does this earn its place?" co-founder test, reject sign-off and return to Stage 4.

### Step 88: Gate-D Outward Hold & Draft Packet Verification
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-05`
- **Legacy `jb-*` Mapping**: `jb-govern-outward-check`, `jb-govern-minors-floor`, `jb-govern-banned-words`
- **Action & Exact Tool/CLI Binding**: Confirm that any outward-facing deliverable (email, post, message, store submission, deploy) is held as a draft packet requiring Mike's exact-text approval (`jb-govern-outward-check`, `jb-govern-minors-floor`, `jb-govern-banned-words`).
- **Output/Checkpoint Artifact**: `state.db::gate_d_verifications[CKPT-088]`
- **Failure/Rollback Path**: Any unapproved outward transmission attempt is hard-blocked at the network/tool boundary.

### Step 89: Clean Git Worktree Merge & Isolation Teardown
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-09`
- **Legacy `jb-*` Mapping**: `jb-wire-owners`, `jb-build-deploy-preflight`
- **Action & Exact Tool/CLI Binding**: Fast-forward merge verified commits from `/tmp/worktrees/<plan_id>` (if applicable), remove the temporary worktree via `git worktree remove /tmp/worktrees/<plan_id>`, verify `git status --porcelain` is clean (`jb-build-deploy-preflight`, `jb-wire-owners`), and release the single-writer lease.
- **Output/Checkpoint Artifact**: `state.db::worktree_teardowns[CKPT-089]`
- **Failure/Rollback Path**: Retain rollback tag `jakebrain-rollback-<plan_id>` for 7 days; never force-push or delete untracked user files outside the worktree.

### Step 90: Owen-to-Jake Telemetry Flush (`owen_to_jake_telemetry`)
- **Owner**: `Owen`
- **MetaSkill ID**: `meta-10`
- **Legacy `jb-*` Mapping**: `jb-act-caller-client`, `jb-observe-cycles`
- **Action & Exact Tool/CLI Binding**: Emit final run metrics (step latencies, token usage, model pins used, retry counts, cycle delta) wrapped in `OwenBridgeEnvelope` onto `owen_to_jake_telemetry` via `~/.rig/bin/jake-owen telemetry-emit --json` (`jb-act-caller-client`, `jb-observe-cycles`).
- **Output/Checkpoint Artifact**: `state.db::telemetry_flushes[CKPT-090]`
- **Failure/Rollback Path**: Buffer telemetry locally in `/tmp/owen-telemetry-spool.jsonl` if queue reader is momentarily busy.

### Step 91: Mission Ledger Completion & Routa Board Card Closure
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-18`
- **Legacy `jb-*` Mapping**: `jb-act-mission-ledger`, `jb-act-board-queue`
- **Action & Exact Tool/CLI Binding**: Append the verified completion receipt (`proofpacket_seal_hash`) to the mission ledger (`jb-act-mission-ledger`) and transition the Routa / board queue card (`jb-act-board-queue`) to `DONE` with the attached proof packet.
- **Output/Checkpoint Artifact**: `state.db::mission_closures[CKPT-091]`
- **Failure/Rollback Path**: Never transition a board card to `DONE` without a non-empty `proofpacket_seal_hash`.

### Step 92: `STATUS.md` & Operational Health Ledger Refresh
- **Owner**: `Jake+Owen`
- **MetaSkill ID**: `meta-18`
- **Legacy `jb-*` Mapping**: `jb-observe-status-md`, `jb-observe-issues`, `jb-observe-collect-log`
- **Action & Exact Tool/CLI Binding**: Refresh `STATUS.md` (`jb-observe-status-md`), reconcile open issue counts in `ISSUES.jsonl` (`jb-observe-issues`), and rotate collector logs (`jb-observe-collect-log`).
- **Output/Checkpoint Artifact**: `state.db::status_refreshes[CKPT-092]`
- **Failure/Rollback Path**: Preserve any active degraded flag if an upstream dependency remains deferred.

### Step 93: Session Teardown (`jake-session-end`)
- **Owner**: `Jake`
- **MetaSkill ID**: `meta-18`
- **Legacy `jb-*` Mapping**: `jb-act-nudge`, `jb-learn-soak-read`
- **Action & Exact Tool/CLI Binding**: Run `~/.rig/bin/jake-session-end --session-id <session_id> --proof-hash <proofpacket_seal_hash> --json`, inspect nudge log without re-arming paused routines (`jb-act-nudge`), and append session duration to the soak ledger (`jb-learn-soak-read`).
- **Output/Checkpoint Artifact**: `state.db::session_ends[CKPT-093]`
- **Failure/Rollback Path**: Ensure all temporary file descriptors and child processes spawned by the session are cleanly reaped.

### Step 94: Always-On Daemon Heartbeat & Watcher Reset
- **Owner**: `Jake+Owen`
- **MetaSkill ID**: `meta-18`
- **Legacy `jb-*` Mapping**: `jb-observe-watcher`, `jb-wire-mcp-status`, `jb-sense-forage-status`
- **Action & Exact Tool/CLI Binding**: Pulse the always-on daemon heartbeat, verify watcher workflow readiness (`jb-observe-watcher`), confirm `jake-pai-mcp` idle readiness (`jb-wire-mcp-status`), and check forage collector idle state (`jb-sense-forage-status`).
- **Output/Checkpoint Artifact**: `state.db::daemon_heartbeats[CKPT-094]`
- **Failure/Rollback Path**: If heartbeat lag exceeds 30s, emit a watchdog warning to `ISSUES.jsonl`.

### Step 95: Next-Task Queue Readiness & Stage 8 Boundary Gate (`CKPT-S8-095`)
- **Owner**: `Jake+Owen`
- **MetaSkill ID**: `meta-18`
- **Legacy `jb-*` Mapping**: `jb-sense-recall-queue`, `jb-think-orient-rotation`
- **Action & Exact Tool/CLI Binding**: Poll next-task readiness across `jake_to_owen_queue` and the Recall queue (`jb-sense-recall-queue`), prime the orient rotation (`jb-think-orient-rotation`), emit final `StageBoundaryCheckpoint` (`CKPT-S8-095`), and return the verified executive summary.
- **Output/Checkpoint Artifact**: `state.db::checkpoints[CKPT-S8-095]` + `FinalExecutiveReport.md`
- **Failure/Rollback Path**: If `CKPT-S8-095` fails to persist, hold daemon in `DRAINING` state until WAL flush completes.

> **STAGE 8 BOUNDARY GATE (`CKPT-S8-095`)**: Final pipeline gate. Verified against `StageBoundaryCheckpoint` schema. Confirms worktree cleaned, single-writer lease released, `owen_to_jake_telemetry` flushed, `jake-session-end` exit 0, and daemon heartbeat active.

---

## 10. Complete Preservation Crosswalk: All 73 Legacy `jb-*` Step Skills -> 95-Step Master Pipeline

Every single one of the 73 `jb-*` step skills from `/Users/rig128gb/.aside/u/0/skills/user/jakebrain/SKILL.md` is preserved without loss and bound to deterministic pipeline steps below:

| # | Legacy Stage (13) | Legacy Step Skill (`jb-*`) | Master Pipeline Step(s) | Stage Playbook | MetaSkill |
|---|---|---|---|---|---|
| 1 | Sense and forage | `jb-sense-forage-status` | Step 04, Step 94 | `stage-01`, `stage-08` | `meta-02` |
| 2 | Sense and forage | `jb-sense-forage-records` | Step 04, Step 59 | `stage-01`, `stage-05` | `meta-02` |
| 3 | Sense and forage | `jb-sense-forage-allowlist` | Step 04 | `stage-01` | `meta-02` |
| 4 | Sense and forage | `jb-sense-forage-egress` | Step 04 | `stage-01` | `meta-02` |
| 5 | Sense and forage | `jb-sense-omniscout-topics` | Step 05 | `stage-01` | `meta-02` |
| 6 | Sense and forage | `jb-sense-omniscout-out` | Step 05 | `stage-01` | `meta-02` |
| 7 | Sense and forage | `jb-sense-recall-queue` | Step 05, Step 95 | `stage-01`, `stage-08` | `meta-02` |
| 8 | Memory | `jb-memory-ingest-contract` | Step 05 | `stage-01` | `meta-02` |
| 9 | Memory | `jb-memory-recall-query` | Step 07 | `stage-01` | `meta-03` |
| 10 | Memory | `jb-memory-aside-memory-read` | Step 06, Step 80 | `stage-01`, `stage-07` | `meta-03` |
| 11 | Memory | `jb-memory-live-page-read` | Step 06, Step 85 | `stage-01`, `stage-07` | `meta-03` |
| 12 | Memory | `jb-memory-memory-lint` | Step 08, Step 82, Step 86 | `stage-01`, `stage-07` | `meta-03`, `meta-17` |
| 13 | Memory | `jb-memory-episode-idempotency` | Step 08, Step 47, Step 49, Step 78 | `stage-01`, `stage-04`, `stage-07` | `meta-03`, `meta-17` |
| 14 | Memory | `jb-memory-history-ceiling` | Step 08, Step 81, Step 85 | `stage-01`, `stage-07` | `meta-03`, `meta-17` |
| 15 | Think | `jb-think-brain-ask` | Step 03, Step 69 | `stage-01`, `stage-06` | `meta-01`, `meta-16` |
| 16 | Think | `jb-think-brief-read` | Step 01 | `stage-01` | `meta-01` |
| 17 | Think | `jb-think-orient-rotation` | Step 13, Step 95 | `stage-02`, `stage-08` | `meta-06`, `meta-18` |
| 18 | Think | `jb-think-salience` | Step 10, Step 83 | `stage-01`, `stage-07` | `meta-04`, `meta-17` |
| 19 | Think | `jb-think-gap-plan` | Step 10, Step 84 | `stage-01`, `stage-07` | `meta-04`, `meta-17` |
| 20 | Think | `jb-think-spec-read` | Step 02 | `stage-01` | `meta-01` |
| 21 | Decide | `jb-decide-move-quality` | Step 14 | `stage-02` | `meta-06` |
| 22 | Decide | `jb-decide-jev-route` | Step 21, Step 29, Step 44 | `stage-02`, `stage-03`, `stage-04` | `meta-08`, `meta-12` |
| 23 | Decide | `jb-decide-council` | Step 16 | `stage-02` | `meta-07` |
| 24 | Decide | `jb-decide-card-write` | Step 19, Step 43, Step 56, Step 70, Step 84 | `stage-02`, `stage-04`, `stage-05`, `stage-06`, `stage-07` | `meta-08`, `meta-11` |
| 25 | Decide | `jb-decide-hold-check` | Step 15 | `stage-02` | `meta-06` |
| 26 | Decide | `jb-decide-kpi-read` | Step 13, Step 87 | `stage-02`, `stage-08` | `meta-06`, `meta-18` |
| 27 | Act and missions | `jb-act-mission-add` | Step 22 | `stage-02` | `meta-08` |
| 28 | Act and missions | `jb-act-mission-ledger` | Step 22, Step 91 | `stage-02`, `stage-08` | `meta-08`, `meta-18` |
| 29 | Act and missions | `jb-act-nudge` | Step 24, Step 93 | `stage-02`, `stage-08` | `meta-08`, `meta-18` |
| 30 | Act and missions | `jb-act-caller-client` | Step 28, Step 36, Step 37, Step 42, Step 73, Step 90 | `stage-03`, `stage-04`, `stage-06`, `stage-08` | `meta-10`, `meta-11` |
| 31 | Act and missions | `jb-act-ceo-consult` | Step 17, Step 87 | `stage-02`, `stage-08` | `meta-07`, `meta-18` |
| 32 | Act and missions | `jb-act-board-queue` | Step 33, Step 36, Step 44, Step 91 | `stage-03`, `stage-04`, `stage-08` | `meta-10`, `meta-12` |
| 33 | Verify | `jb-verify-verify-py` | Step 34, Step 45, Step 53, Step 55, Step 71 | `stage-03`, `stage-04`, `stage-05`, `stage-06` | `meta-14`, `meta-16` |
| 34 | Verify | `jb-verify-judge-done` | Step 55, Step 60, Step 65, Step 76 | `stage-05`, `stage-06` | `meta-14`, `meta-15` |
| 35 | Verify | `jb-verify-math-fixtures` | Step 54, Step 71 | `stage-05`, `stage-06` | `meta-14`, `meta-16` |
| 36 | Verify | `jb-verify-s1gate` | Step 61, Step 64 | `stage-05` | `meta-15` |
| 37 | Verify | `jb-verify-e2e-view` | Step 62 | `stage-05` | `meta-15` |
| 38 | Verify | `jb-verify-evidence-file` | Step 51, Step 63, Step 64 | `stage-04`, `stage-05` | `meta-11`, `meta-15` |
| 39 | Learn | `jb-learn-lessons` | Step 77, Step 83 | `stage-07` | `meta-17` |
| 40 | Learn | `jb-learn-episodic-read` | Step 06, Step 78 | `stage-01`, `stage-07` | `meta-03`, `meta-17` |
| 41 | Learn | `jb-learn-history-page` | Step 06, Step 79 | `stage-01`, `stage-07` | `meta-03`, `meta-04` |
| 42 | Learn | `jb-learn-research-read` | Step 07, Step 69 | `stage-01`, `stage-06` | `meta-03`, `meta-16` |
| 43 | Learn | `jb-learn-soak-read` | Step 09, Step 75, Step 93 | `stage-01`, `stage-06`, `stage-08` | `meta-04`, `meta-16` |
| 44 | Learn | `jb-learn-retro` | Step 77 | `stage-07` | `meta-17` |
| 45 | Wire | `jb-wire-mcp-status` | Step 27, Step 37, Step 42, Step 52, Step 74, Step 94 | `stage-03`, `stage-04`, `stage-06`, `stage-08` | `meta-10`, `meta-11` |
| 46 | Wire | `jb-wire-mcp-source` | Step 27, Step 32, Step 38 | `stage-03`, `stage-04` | `meta-10`, `meta-11` |
| 47 | Wire | `jb-wire-owners` | Step 12, Step 25, Step 31, Step 38, Step 89 | `stage-01`, `stage-03`, `stage-04`, `stage-08` | `meta-05`, `meta-09` |
| 48 | Wire | `jb-wire-bridge-plan` | Step 20, Step 80 | `stage-02`, `stage-07` | `meta-08`, `meta-17` |
| 49 | Wire | `jb-wire-collector-plist` | Step 26 | `stage-03` | `meta-09` |
| 50 | Wire | `jb-wire-view-pull` | Step 26 | `stage-03` | `meta-09` |
| 51 | Observe | `jb-observe-status-md` | Step 02, Step 46, Step 67, Step 92 | `stage-01`, `stage-04`, `stage-06`, `stage-08` | `meta-01`, `meta-16` |
| 52 | Observe | `jb-observe-issues` | Step 09, Step 59, Step 66, Step 75, Step 79, Step 92 | `stage-01`, `stage-05`, `stage-06`, `stage-07`, `stage-08` | `meta-04`, `meta-16` |
| 53 | Observe | `jb-observe-watcher` | Step 23, Step 74, Step 94 | `stage-02`, `stage-06`, `stage-08` | `meta-08`, `meta-18` |
| 54 | Observe | `jb-observe-cycles` | Step 15, Step 50, Step 68, Step 90 | `stage-02`, `stage-04`, `stage-06`, `stage-08` | `meta-06`, `meta-16` |
| 55 | Observe | `jb-observe-collect-log` | Step 46, Step 66, Step 92 | `stage-04`, `stage-06`, `stage-08` | `meta-11`, `meta-16` |
| 56 | Govern | `jb-govern-brief-rules` | Step 01, Step 56 | `stage-01`, `stage-05` | `meta-01`, `meta-15` |
| 57 | Govern | `jb-govern-outward-check` | Step 11, Step 32, Step 58, Step 88 | `stage-01`, `stage-03`, `stage-05`, `stage-08` | `meta-05`, `meta-10` |
| 58 | Govern | `jb-govern-minors-floor` | Step 11, Step 58, Step 88 | `stage-01`, `stage-05`, `stage-08` | `meta-05` |
| 59 | Govern | `jb-govern-secrets` | Step 11, Step 35, Step 57 | `stage-01`, `stage-03`, `stage-05` | `meta-05`, `meta-10` |
| 60 | Govern | `jb-govern-banned-words` | Step 11, Step 57, Step 88 | `stage-01`, `stage-05`, `stage-08` | `meta-05` |
| 61 | Content ingest | `jb-content-scrape-plan` | Step 39 | `stage-04` | `meta-13` |
| 62 | Content ingest | `jb-content-consensus` | Step 18, Step 81 | `stage-02`, `stage-07` | `meta-07`, `meta-17` |
| 63 | Content ingest | `jb-content-recall-features` | Step 07 | `stage-01` | `meta-03` |
| 64 | Content ingest | `jb-content-ingest-card` | Step 39 | `stage-04` | `meta-13` |
| 65 | Coach | `jb-coach-coach-read` | Step 40 | `stage-04` | `meta-13` |
| 66 | Coach | `jb-coach-bx-ground` | Step 40 | `stage-04` | `meta-13` |
| 67 | Coach | `jb-coach-coach-draft` | Step 40 | `stage-04` | `meta-13` |
| 68 | Coach | `jb-coach-coach-cite` | Step 40 | `stage-04` | `meta-13` |
| 69 | Build checks | `jb-build-programs-dryrun` | Step 41, Step 48 | `stage-04` | `meta-13`, `meta-11` |
| 70 | Build checks | `jb-build-intel-modules` | Step 41, Step 54 | `stage-04`, `stage-05` | `meta-13`, `meta-14` |
| 71 | Build checks | `jb-build-shadow-cycle` | Step 41, Step 49 | `stage-04` | `meta-13`, `meta-11` |
| 72 | Build checks | `jb-build-deploy-preflight` | Step 30, Step 72, Step 89 | `stage-03`, `stage-06`, `stage-08` | `meta-09`, `meta-16` |
| 73 | Build checks | `jb-build-scrape28-digest` | Step 39 | `stage-04` | `meta-13` |
