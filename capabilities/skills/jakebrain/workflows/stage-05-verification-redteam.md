# Stage 05 Playbook: Empirical Verification, Testing & Adversarial Audit (Steps 53–65)

## Stage Metadata
- **Stage ID**: `STAGE-05`
- **Step Range**: `Step 53` through `Step 65`
- **Primary Owner**: `Owen` (Steps 53–55 initial test harness) & `Goldfish-Verifier` (Steps 56–65 zero-context independent audit on a separate tool path)
- **MetaSkills Covered**: `meta-05`, `meta-14`, `meta-15`
- **Input Contract**: `/tmp/jakebrain-packets/CKPT-S4-052.json` (`READ_ONLY_VERIFICATION` worktree freeze)
- **Exit Boundary Checkpoint**: `CKPT-S5-065`
- **Exit Handoff Contract**: `workflows/handoff-schemas.json#/$defs/VerificationProofPacket`

---

## Operational SOP Runbook (Steps 53–65)

### Step 53: Static Analysis, Syntax & Schema Validation
- **Owner**: `Owen` | **MetaSkill**: `meta-14` | **Legacy `jb-*`**: `jb-verify-verify-py`
- **Preconditions**: `CKPT-S4-052` verified; writer lease in `READ_ONLY_VERIFICATION` mode.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/verify.py \
    --static \
    --worktree "/tmp/worktrees/$PLAN_ID" \
    --schema-check /Users/rig128gb/.aside/u/0/skills/user/jakebrain/workflows/handoff-schemas.json \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Modified files in `/tmp/worktrees/$PLAN_ID`
  - Output: `state.db::static_checks[CKPT-053]` (`lint_exit_code == 0`)
- **Failure Recovery**: Any non-zero exit code routes immediately to Stage 6 Step 66 fault recovery.

### Step 54: Unit, Integration & Math Fixture Verification
- **Owner**: `Owen` | **MetaSkill**: `meta-14` | **Legacy `jb-*`**: `jb-verify-math-fixtures`, `jb-build-intel-modules`
- **Preconditions**: `CKPT-053` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/check_math_fixtures.py \
    --fixtures ~/rig-builds/jake-brain-v20/tests/math_fixtures.json \
    --run-intel-modules \
    --json
  pytest "/tmp/worktrees/$PLAN_ID/tests" -q --tb=short
  ```
- **Inputs / Outputs**:
  - Input: `tests/math_fixtures.json`, unit/integration suites
  - Output: `state.db::unit_math_checks[CKPT-054]`
- **Failure Recovery**: On any math fixture drift or unit test failure, capture full pytest traceback and transition to Stage 6.

### Step 55: Runtime Smoke Test & Done-Judge Execution
- **Owner**: `Owen` | **MetaSkill**: `meta-14` | **Legacy `jb-*`**: `jb-verify-judge-done`, `jb-verify-verify-py`
- **Preconditions**: `CKPT-054` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/judge_done.py \
    --contract /tmp/jakebrain-packets/DelegationContract.json \
    --run-verify-py \
    --execute-done-test \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `DelegationContract.done_test_spec.command`, live artifacts
  - Output: `state.db::done_judge_runs[CKPT-055]`
- **Failure Recovery**: If `done_test_spec.command` exits non-zero, transition to Stage 6 self-healing loop.

### Step 56: Constraint & Diff Audit Against `IntentPacket`
- **Owner**: `Goldfish-Verifier` | **MetaSkill**: `meta-15` | **Legacy `jb-*`**: `jb-govern-brief-rules`, `jb-decide-card-write`
- **Preconditions**: `CKPT-055` committed; independent Goldfish tool path initialized (`done-claim-verification`).
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/goldfish_diff_auditor.py \
    --intent /tmp/jakebrain-packets/IntentPacket.json \
    --card ~/rig-builds/jake-brain-v20/cards/CARD-active.md \
    --brief ~/rig-builds/jake-brain-v20/BRIEF.md \
    --worktree "/tmp/worktrees/$PLAN_ID" \
    --forbid-placeholders \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `git diff`, `IntentPacket.json`, `CARD-active.md`, `BRIEF.md`
  - Output: `state.db::diff_audits[CKPT-056]`
- **Failure Recovery**: Rejects any file containing placeholders (`TODO`, `FIXME`, `TBD`, `similar to above`), truncation, or edits outside `allowed_globs`.

### Step 57: Secret Hygiene, Keychain-Only & Banned-Words Scan
- **Owner**: `Goldfish-Verifier` | **MetaSkill**: `meta-05` | **Legacy `jb-*`**: `jb-govern-secrets`, `jb-govern-banned-words`
- **Preconditions**: `CKPT-056` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/hygiene_scanner.py \
    --worktree "/tmp/worktrees/$PLAN_ID" \
    --enforce-keychain-names-only \
    --banned-words "unlock,empower,synergy,leverage,disrupt,hustle,utilize,iterate,optimize" \
    --json
  ```
- **Inputs / Outputs**:
  - Input: All added/modified text and code files
  - Output: `state.db::hygiene_scans[CKPT-057]` (`raw_secrets_found == 0`, `banned_words_found == 0`)
- **Failure Recovery**: Any raw key detection halts the pipeline, purges the buffer, and triggers secret rotation; any banned word forces a prose rewrite in Stage 6.

### Step 58: Hard-Floor Compliance Audit (No-Oracle, Minors, Outward Hold)
- **Owner**: `Goldfish-Verifier` | **MetaSkill**: `meta-05` | **Legacy `jb-*`**: `jb-govern-minors-floor`, `jb-govern-outward-check`
- **Preconditions**: `CKPT-057` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/hard_floor_gate.py \
    --audit-artifacts "/tmp/worktrees/$PLAN_ID" \
    --check-no-oracle \
    --check-minors-and-james \
    --check-outward-hold \
    --json
  ```
- **Inputs / Outputs**:
  - Input: All worktree artifacts and outbound queues
  - Output: `state.db::floor_audits[CKPT-058]`
- **Failure Recovery**: Any violation (`minors_floor_violations > 0` or `oracle_contact_violations > 0`) triggers immediate worktree rollback to `rollback_anchor`.

### Step 59: Population & Silent-Zero Validation
- **Owner**: `Goldfish-Verifier` | **MetaSkill**: `meta-15` | **Legacy `jb-*`**: `jb-sense-forage-records`, `jb-observe-issues`
- **Preconditions**: `CKPT-058` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/validate_silent_zero.py \
    --scan-receipts CKPT-053,CKPT-054,CKPT-056,CKPT-057,CKPT-058 \
    --assert-nonzero-population \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Scan receipts from Steps 53–58
  - Output: `state.db::population_validations[CKPT-059]`
- **Failure Recovery**: Enforces `concepts/silent-zero-false-clean-validation.md`: if any zero-defect scan inspected `0` files or `0` bytes, fail verification with `SILENT_ZERO_POPULATION_ERROR`.

### Step 60: Zero-Context Goldfish Verifier Audit (EGM 0.1.1)
- **Owner**: `Goldfish-Verifier` | **MetaSkill**: `meta-15` | **Legacy `jb-*`**: `jb-verify-judge-done`
- **Preconditions**: `CKPT-059` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/goldfish_zero_context_judge.py \
    --intent /tmp/jakebrain-packets/IntentPacket.json \
    --done-test-spec /tmp/jakebrain-packets/DelegationContract.json \
    --artifacts-manifest ~/rig-builds/jake-brain-v20/evidence/stage4-manifest.json \
    --strip-builder-history \
    --json
  ```
- **Inputs / Outputs**:
  - Input: `IntentPacket.json`, `done_test_spec`, disk artifacts ONLY (zero shared context with Owen)
  - Output: `state.db::goldfish_audits[CKPT-060]` (`verdict: "MET" | "NOT_MET" | "IMPOSSIBLE"`)
- **Failure Recovery**: If verdict is `NOT_MET`, pass `findings` list to Stage 6 Step 69; if `IMPOSSIBLE`, invoke `goal-blocked`.

### Step 61: Hosted Jev `s1gate` Rubric Evaluation (Subject Required)
- **Owner**: `Goldfish-Verifier` | **MetaSkill**: `meta-15` | **Legacy `jb-*`**: `jb-verify-s1gate`
- **Preconditions**: `CKPT-060` committed with `verdict == "MET"`.
- **Exact Command / MCP Invocation**:
  ```bash
  ~/.local/bin/rig-gate gate \
    --domain rig-gate \
    --subject "${CONTRACT_ID}:${MANIFEST_SHA256}" \
    --artifact ~/rig-builds/jake-brain-v20/evidence/stage4-manifest.json \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Non-empty `--subject` (`<id>:<sha256>`, enforcing `gate-subject-required`) and artifact payload
  - Output: `state.db::jev_s1gate_receipts[CKPT-061]` recording `label`, `probability`, and `decision_id`
- **Failure Recovery**: If hosted Jev is down, return `DEFERRED` (never self-certify). If `label` is `BLOCK` or `ESCALATE`, halt completion.

### Step 62: UI & HTTP Surface End-to-End Smoke (`rig-e2e`)
- **Owner**: `Goldfish-Verifier` | **MetaSkill**: `meta-15` | **Legacy `jb-*`**: `jb-verify-e2e-view`
- **Preconditions**: `CKPT-061` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  ~/.rig/bin/rig-e2e smoke http://127.0.0.1:18790/jakebrain/view --json
  ```
- **Inputs / Outputs**:
  - Input: Brain view URL or local UI surface (when applicable to the change card)
  - Output: `<suite>/.e2e/report.json`, `state.db::e2e_receipts[CKPT-062]`
- **Failure Recovery**: Non-zero `rig-e2e` exit code routes to Stage 6 fault recovery.

### Step 63: Evidence Filing in Wire Evidence Directory
- **Owner**: `Goldfish-Verifier` | **MetaSkill**: `meta-15` | **Legacy `jb-*`**: `jb-verify-evidence-file`
- **Preconditions**: `CKPT-062` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/file_wire_evidence.py \
    --contract-id "$CONTRACT_ID" \
    --checkpoints CKPT-053..CKPT-062 \
    --evidence-dir ~/rig-builds/jake-brain-v20/wire/evidence \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Verification receipts `CKPT-053..CKPT-062`
  - Output: `~/rig-builds/jake-brain-v20/wire/evidence/$CONTRACT_ID/DONE.txt` (with `JEV-TEXT`/`JEV-IMAGE` lines), `state.db::evidence_files[CKPT-063]`
- **Failure Recovery**: Verify read-back of `DONE.txt` on disk before sealing.

### Step 64: Cryptographic ProofPacket Sealing (`proofpacket_seal`)
- **Owner**: `Goldfish-Verifier` | **MetaSkill**: `meta-15` | **Legacy `jb-*`**: `jb-verify-s1gate`, `jb-verify-evidence-file`
- **Preconditions**: `CKPT-063` committed.
- **Exact Command / MCP Invocation**:
  Invoke MCP `mcp__jake-pai__proofpacket_seal`:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/proofpacket_seal.py \
    --evidence-dir "~/rig-builds/jake-brain-v20/wire/evidence/$CONTRACT_ID" \
    --subject "${CONTRACT_ID}:${MANIFEST_SHA256}" \
    --json
  ```
- **Inputs / Outputs**:
  - Input: Wire evidence directory and Jev receipt
  - Output: `proofpacket_seal_hash` in `state.db::sealed_proofs[CKPT-064]`
- **Failure Recovery**: Refuse to seal if `subject_id_hash` is empty or `jev_s1gate_receipt.label != "PASS"`.

### Step 65: VerificationProofPacket Emit & Stage 5 Boundary Gate (`CKPT-S5-065`)
- **Owner**: `Goldfish-Verifier` | **MetaSkill**: `meta-15` | **Legacy `jb-*`**: `jb-verify-judge-done`
- **Preconditions**: Steps 53–64 completed.
- **Exact Command / MCP Invocation**:
  ```bash
  python3 ~/rig-builds/jake-brain-v20/scripts/seal_stage_boundary.py \
    --stage 5 \
    --checkpoint-id CKPT-S5-065 \
    --schema /Users/rig128gb/.aside/u/0/skills/user/jakebrain/workflows/handoff-schemas.json \
    --def-name VerificationProofPacket \
    --out /tmp/jakebrain-packets/VerificationProofPacket.json
  ```
- **Inputs / Outputs**:
  - Input: Checkpoints `CKPT-053..CKPT-064`
  - Output: `/tmp/jakebrain-packets/VerificationProofPacket.json`, `state.db::checkpoints[CKPT-S5-065]`
- **Failure Recovery**: Any failed verification check routes into Stage 6 active healing loop.

---

## Stage 5 Boundary Verification Checklist (`CKPT-S5-065`)
- [ ] `VerificationProofPacket.json` validates against `handoff-schemas.json#/$defs/VerificationProofPacket`
- [ ] `different_tool_path_verified == true` and `context_Shared_with_builder == false`
- [ ] `goldfish_zero_context_audit.verdict == "MET"`
- [ ] `jev_s1gate_receipt.label == "PASS"` with non-empty `subject_id_hash`
- [ ] `proofpacket_seal_hash` matches SHA-256 of sealed evidence bundle
