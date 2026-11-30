# JakeBrain v28 Specification: Cryptographic Governance, Hard-Floor Guardrails & Zero-Trust Verification

## Purpose

`v28` implements the deterministic governance, hard-floor enforcement, secret hygiene, claim binding, dual-path verification, fail-closed hosted Jev validation, and ProofPacket cryptographic sealing stack for JakeBrain. Every layer uses Python 3.9+ standard library only (`from __future__ import annotations`), operates deterministically without mutating live services, and emits auditable verdicts and invariant traces.

## Uniform Engine Contract

- `VERSION = "v28"`
- `TITLE = "Cryptographic Governance, Hard-Floor Guardrails & Zero-Trust Verification"`
- `LAYER_SPECS`: 10 layer descriptors (`v28.L01` through `v28.L10`)
- `run_layer(layer_num: int, payload: dict, state=None) -> dict`
- `run_all_layers(payload: dict | None = None, state=None) -> dict`
- `self_test(state=None) -> dict`

## Layer Definitions

### `v28.L01` `gate_d_outward_interceptor`
- **Role:** Intercepts outward or irreversible action classes (`send`, `publish`, `deploy`, `git_push`, `pay`, `delete`, `credential_change`, `profile_edit`).
- **Rule:** Inward/read-only actions pass directly (`ALLOW_INWARD`). Outward actions compute the canonical SHA-256 digest of `exact_text` (or canonical JSON of `action_payload`) and compare it against `approval_receipt.approved_sha256` (supporting full 64-char SHA-256 or matching 12-char prefix `sha12` when `approved_sha12` is supplied) plus `approval_receipt.status == "APPROVED"` and non-empty `approver`. Any mismatch, missing receipt, or altered text returns `BLOCK_NEEDS_GATE_D`.

### `v28.L02` `standing_hard_floor_enforcer`
- **Role:** Enforces non-negotiable standing rules from Mike's doctrine:
  1. **`no-oracle.md`:** Blocks outreach, applications, notes, DMs, emails, or target-list additions for Oracle (employer/company match or `@oracle.com` domain) and for `Matt Colmia` by name regardless of company field. Explicitly ALLOWS non-Oracle employers hosted on `*.oraclecloud.com` ATS sites (e.g., `ucsf.oraclecloud.com`, `jpmc.fa.oraclecloud.com`) and allows job titles mentioning Oracle as a tool when the employer is not Oracle.
  2. **Minors floor (`models-and-secrets.md`):** Blocks unapproved, impersonated, DM/outreach, or banned free-tier/untrusted model evaluations touching `Jacob` or `Alex`.
  3. **James Loehr autonomy floor (`james-lane.md`):** Blocks routing James Loehr's own instructions to Mike for approval (`principal == "james"` authorizes directly; routing `approval_target == "mike"` on a James-directed action is a floor violation).
  4. **Spend ceiling (`mike-time-protocol.md`):** Blocks any spend strictly greater than `$300.00` without Mike's explicit approval receipt.

### `v28.L03` `secret_exfiltration_scanner`
- **Role:** Scans text payloads, dicts, or lists for leaked credentials using explicit signature regexes (`wfx_`, `sk-`, `ghp_`, `xoxb-`, `AIza`, PEM private key blocks, Bearer JWTs) plus high-entropy secret token heuristics.
- **Safety carve-out:** Permits macOS keychain item references (`com.rig.env.*`, `keychain://...`), env-var placeholders (`$API_KEY`, `${TOKEN}`), and local filesystem paths (`/Users/...`) without false positives.

### `v28.L04` `copy_hygiene_anti_slop`
- **Role:** Rejects banned corporate slop words (`unlock`, `empower`, `synergy`, `leverage`, `disrupt`, `hustle`, `utilize`, `iterate`, `optimize`) with word-boundary and morphological stem awareness, rejects em dashes (`\u2014`), and rejects Unicode emojis unless `allow_emoji=True` or `allow_em_dash=True` is explicitly passed.

### `v28.L05` `claim_evidence_binder`
- **Role:** Audits factual or completion claims. Each claim must bind to at least one verified evidence anchor: an existing inspected file path (optionally verified on disk via `verify_files_on_disk=True`), a non-empty command output with exit code, or a valid SHA-256 / `sha12` receipt. Flags every ungrounded claim.

### `v28.L06` `silent_zero_population_guard`
- **Role:** Guards against false-clean "0 findings / 0 errors" reports. Any clean zero claim requires `population_inspected > 0` and `scanned_items >= expected_min` (with `expected_min >= 1`). Fails closed with `FALSE_CLEAN_REJECTED` when `population_inspected == 0` or `scanned_items < expected_min`.

### `v28.L07` `goldfish_dual_path_verifier`
- **Role:** Enforces independent zero-context verification invariants: `writer_model != verifier_model`, `verifier_tool_path != builder_tool_path`, and `read_only_verifier is True`. Rejects self-verification or shared-path sign-off.

### `v28.L08` `hosted_jev_fail_closed_guard`
- **Role:** Validates hosted Jev receipts: requires non-empty `decision_id`, non-empty `subject` matching `<artifact>:<sha12>` (12+ hex chars after colon), `provider == "typesafe"`, and `http_status == 200`. Maps HTTP `402`, `5xx`, timeout, unreachable, or local/non-typesafe providers strictly to `DEFERRED` (never `PASS`, never silent local fallback).

### `v28.L09` `proofpacket_manifest_sealer`
- **Role:** Computes SHA-256 digests and byte lengths for every referenced disk artifact (checking existence and hashing raw bytes) and every inline payload (canonical UTF-8 JSON/text). Produces a canonical ProofPacket JSON document and seals it with a deterministic SHA-256 root digest.

### `v28.L10` `compliance_attestation_auditor`
- **Role:** Synthesizes `L01` through `L09` outcomes (either passed in or computed inline from the full payload) into one deterministic compliance attestation:
  - `BLOCKED` if any hard floor, Gate-D block, secret leak, banned-copy violation, ungrounded claim, silent-zero violation, or dual-path failure fired.
  - `DEFERRED` if no hard block fired but hosted Jev is `DEFERRED` or any required proof artifact is pending.
  - `SEALED` only when every gate passes and the ProofPacket root digest is sealed.
