# Stage 02 Playbook: Executive Architecture & Jake-CEO Planning (Steps 13–24)

## Stage Metadata
- **Stage ID**: `STAGE-02`
- **Step Range**: `Step 13` through `Step 24`
- **Primary Owner**: `Jake` & `Council-Swarm` (18-Seat Council of High Intelligence + 7-Icon Roast Room)
- **MetaSkills Covered**: `meta-06`, `meta-07`, `meta-08`
- **Input Contract**: `/tmp/jakebrain-packets/IntentPacket.json` (`CKPT-S1-012`)
- **Exit Boundary Checkpoint**: `CKPT-S2-024`
- **Exit Handoff Contract**: `workflows/handoff-schemas.json#/$defs/ExecutivePlanPacket` & `#/$defs/CouncilRoastVerdict`

---

## Operational SOP Runbook (Steps 13–24)

### Step 13: Orient Rotation & Move-Candidate Enumeration
- **Owner**: `Jake` | **MetaSkill**: `meta-06` | **Legacy `jb-*`**: `jb-think-orient-rotation`, `jb-decide-kpi-read`
- **Preconditions**: `CKPT-S1-012` verified.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/orient_planner.py \
    --intent /tmp/jakebrain-packets/IntentPacket.json \
    --read-kpis \
    --apply-orient-rotation \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `IntentPacket.json`, lane KPI table in `state.db`
  - Output: `state.db::candidate_moves[CKPT-013]` (3–5 distinct candidate execution moves)
- **Failure Recovery**: If zero candidate moves positively impact the target lane KPI, stop planning and transition to `goal-blocked`.

### Step 14: Executive ROI & Move-Quality Card Scoring
- **Owner**: `Jake` | **MetaSkill**: `meta-06` | **Legacy `jb-*`**: `jb-decide-move-quality`
- **Preconditions**: `CKPT-013` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/score_move_quality.py \
    --candidates CKPT-013 \
    --rubric ~/rig-builds/jake-brain-v20/cards/MOVE-QUALITY-CARD.md \
    --min-score 7.0 \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Candidate moves from `CKPT-013`, `MOVE-QUALITY-CARD.md`
  - Output: `state.db::roi_scores[CKPT-014]` with `move_quality_score`, `leverage_tier`, `estimated_minutes`, `token_budget_cap`
- **Failure Recovery**: Prune any candidate scoring `< 7.0/10` or adding duplicate agent surface ("breadth is the failure mode").

### Step 15: Blast-Radius Analysis & HOLD-DEPLOY Verification
- **Owner**: `Jake` | **MetaSkill**: `meta-06` | **Legacy `jb-*`**: `jb-decide-hold-check`, `jb-observe-cycles`
- **Preconditions**: `CKPT-014` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/check_hold_and_cycles.py \
    --hold-file ~/rig-builds/jake-brain-v20/HOLD-DEPLOY \
    --max-cycles-24h 48 \
    --classify-blast-radius \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `HOLD-DEPLOY` control file, 24h cycle counter in `state.db`, target file globs
  - Output: `state.db::blast_radius[CKPT-015]`
- **Failure Recovery**: If `HOLD-DEPLOY` or interview-mode freeze is active, or 24h cycles `>= 48`, park plan in `state.db::held_plans` and exit `0`.

### Step 16: Council of High Intelligence Convening (18 Document-Backed Seats)
- **Owner**: `Council-Swarm` | **MetaSkill**: `meta-07` | **Legacy `jb-*`**: `jb-decide-council`
- **Preconditions**: `CKPT-015` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/council_swarm.py \
    --seats 18 \
    --board-manifest ~/.aside/u/0/skills/user/grokbot-buildpartner-lab/references/the-board.md \
    --require-backing-doc-id \
    --proposal CKPT-014 \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Top candidate move from `CKPT-014`, 18 seat backing document IDs
  - Output: `state.db::council_deliberation[CKPT-016]`
- **Failure Recovery**: Enforce BuildPartner rule ("a council seat loads a document, not a persona: no doc id behind it, no seat"). Disqualify any seat without a verified `backing_doc_id`.

### Step 17: Roast Room Adversarial Red-Team Swarm (7 Icons)
- **Owner**: `Council-Swarm` | **MetaSkill**: `meta-07` | **Legacy `jb-*`**: `jb-act-ceo-consult`
- **Preconditions**: `CKPT-016` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/roast_room_swarm.py \
    --icons 7 \
    --run-ceo-consult \
    --proposal CKPT-014 \
    --council-notes CKPT-016 \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Candidate plan + Council deliberation notes
  - Output: `state.db::roast_attacks[CKPT-017]` listing `attack_vectors_tested` and `surviving_flaws`
- **Failure Recovery**: Any surviving flaw that threatens data integrity, hard floors, or lock safety forces `AMEND_REQUIRED`.

### Step 18: Adversarial Synthesis & CouncilRoastVerdict Sealing
- **Owner**: `Council-Swarm` | **MetaSkill**: `meta-07` | **Legacy `jb-*`**: `jb-content-consensus`
- **Preconditions**: `CKPT-016` and `CKPT-017` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/synthesize_council_verdict.py \
    --council CKPT-016 \
    --roast CKPT-017 \
    --check-consensus \
    --schema /Users/rig128gb/.aside/u/0/skills/user/jakebrain/workflows/handoff-schemas.json \
    --out /tmp/jakebrain-packets/CouncilRoastVerdict.json
  ```
- **Inputs / Outputs**:
  - Input: `CKPT-016`, `CKPT-017`, consensus evidence table
  - Output: `/tmp/jakebrain-packets/CouncilRoastVerdict.json`, `state.db::verdicts[CKPT-018]`
- **Failure Recovery**: If `gate_decision == "BLOCK"`, halt pipeline immediately; if `AMEND_REQUIRED`, require Step 19 to resolve every item in `mandatory_amendments`.

### Step 19: CARD-n Change Proposal & Done-Test Specification
- **Owner**: `Jake` | **MetaSkill**: `meta-08` | **Legacy `jb-*`**: `jb-decide-card-write`
- **Preconditions**: `CouncilRoastVerdict.json` emitted (`PASS` or `AMEND_REQUIRED`).
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/write_change_card.py \
    --verdict /tmp/jakebrain-packets/CouncilRoastVerdict.json \
    --require-diff-bounds \
    --require-runnable-done-test \
    --require-rollback \
    --out ~/rig-builds/jake-brain-v20/cards/CARD-active.md
  ```
- **Inputs / Outputs**:
  - Input: `CouncilRoastVerdict.json`, candidate move
  - Output: `~/rig-builds/jake-brain-v20/cards/CARD-active.md`, `state.db::change_cards[CKPT-019]`
- **Failure Recovery**: Reject any `CARD-n` whose `done_test` does not inspect the real artifact on disk.

### Step 20: Execution DAG Construction & Parallel Dependency Proof
- **Owner**: `Jake` | **MetaSkill**: `meta-08` | **Legacy `jb-*`**: `jb-wire-bridge-plan`
- **Preconditions**: `CKPT-019` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/build_execution_dag.py \
    --card ~/rig-builds/jake-brain-v20/cards/CARD-active.md \
    --verify-no-fake-waiting \
    --verify-disjoint-write-scopes \
    --write-bridge-plan \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `CARD-active.md`
  - Output: `state.db::execution_dags[CKPT-020]`
- **Failure Recovery**: Enforce **No Fake Waiting**: any step waiting on a predecessor whose output it does not consume is rewritten to run in parallel.

### Step 21: JevRouter Capability & Model Pinning
- **Owner**: `Jake` | **MetaSkill**: `meta-08` | **Legacy `jb-*`**: `jb-decide-jev-route`
- **Preconditions**: `CKPT-020` committed.
- **Exact Command / MCP Invocation**:
  Invoke MCP `mcp__jevrouter__jev_route` for the primary execution lane and each parallel DAG slice:
  ```bash
  ~/.local/bin/rig-gate route --task-dag CKPT-020 --block-silent-downgrade --json
  ```
- **Inputs / Outputs**:
  - Input: DAG nodes from `CKPT-020`
  - Output: `state.db::model_pins[CKPT-021]` containing `jev_decision_id`, `primary_model_pin`, and `silent_downgrade_blocked: true`
- **Failure Recovery**: If `jev_route` fails or is unreachable, run `provider-probe-first` and return `DEFERRED`—never proceed without a recorded `decision_id`.

### Step 22: Mission Registration & Ledger Append
- **Owner**: `Jake` | **MetaSkill**: `meta-08` | **Legacy `jb-*`**: `jb-act-mission-add`, `jb-act-mission-ledger`
- **Preconditions**: `CKPT-021` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/mission_ctl.py \
    --add-mission \
    --append-ledger ~/rig-builds/jake-brain-v20/MISSIONS.jsonl \
    --card ~/rig-builds/jake-brain-v20/cards/CARD-active.md \
    --jev-decision-id "$JEV_DECISION_ID" \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `CARD-active.md`, `jev_decision_id`
  - Output: `MISSIONS.jsonl` entry, `state.db::missions[CKPT-022]`
- **Failure Recovery**: Acquire single-writer file lock on `MISSIONS.jsonl` before append; verify read-back hash.

### Step 23: Pre-Execution Rollback Anchor Creation
- **Owner**: `Jake` | **MetaSkill**: `meta-08` | **Legacy `jb-*`**: `jb-observe-watcher`
- **Preconditions**: `CKPT-022` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  mkdir -p /tmp/jakebrain-backups
  git tag -f "jakebrain-rollback-$PLAN_ID" HEAD
  tar --zstd -cf "/tmp/jakebrain-backups/$PLAN_ID.tar.zst" ~/rig-builds/jake-brain-v20/state.db
  python3 ~/rig-builds/jake-brain-v20/scripts/watcher_ctl.py --inspect-workflow --json
  ```
- **Inputs / Outputs**:
  - Input: Current git `HEAD` and `state.db`
  - Output: Git tag `jakebrain-rollback-$PLAN_ID`, `/tmp/jakebrain-backups/$PLAN_ID.tar.zst`, `state.db::rollback_anchors[CKPT-023]`
- **Failure Recovery**: If git tag or backup archive fails checksum validation, halt before Stage 3.

### Step 24: ExecutivePlanPacket Assembly & Stage 2 Boundary Gate (`CKPT-S2-024`)
- **Owner**: `Jake` | **MetaSkill**: `meta-08` | **Legacy `jb-*`**: `jb-act-nudge`
- **Preconditions**: Steps 13–23 completed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/nudge_reader.py --read-only --never-rearm --json
  python3 ~/rig-builds/jake-brain-v20/scripts/seal_stage_boundary.py \
    --stage 2 \
    --checkpoint-id CKPT-S2-024 \
    --schema /Users/rig128gb/.aside/u/0/skills/user/jakebrain/workflows/handoff-schemas.json \
    --def-name ExecutivePlanPacket \
    --out /tmp/jakebrain-packets/ExecutivePlanPacket.json
  ```
- **Inputs / Outputs**:
  - Input: Checkpoints `CKPT-013..CKPT-023`, `CouncilRoastVerdict.json`
  - Output: `/tmp/jakebrain-packets/ExecutivePlanPacket.json`, `state.db::checkpoints[CKPT-S2-024]`
- **Failure Recovery**: Reject Stage 2 completion if `CouncilRoastVerdict.gate_decision` is not `PASS` or if `done_test_command` is empty.

---

## Stage 2 Boundary Verification Checklist (`CKPT-S2-024`)
- [ ] `ExecutivePlanPacket.json` validates against `handoff-schemas.json#/$defs/ExecutivePlanPacket`
- [ ] `CouncilRoastVerdict.json` validates against `handoff-schemas.json#/$defs/CouncilRoastVerdict` with `gate_decision == "PASS"`
- [ ] All convened Council seats carry non-empty `backing_doc_id` references
- [ ] `model_routing_pins.jev_decision_id` is recorded and `silent_downgrade_blocked == true`
- [ ] `rollback_anchor` git tag and `.tar.zst` archive verified on disk
