# JakeBrain v25 Specification — Bidirectional Jake <-> Owen Distributed Execution Fabric

## Overview

JakeBrain `v25` implements the 10-layer distributed execution fabric connecting Jake (`rig128gb` Aside cockpit/conductor, external identity `ext:api:e67228beac:Jake`) and Owen (`rig96gb` Autark builder/executor, agent identity `ag_1m73yrcknax6r8frz` in chat `ch_1m78pfsw0vy2sqpbf`), plus workload routing to `rig256gb` (LiteLLM gateway and heavy local inference/reads).

Every outbound chat message is intercepted by Gate-D draft-first exact-text SHA-256 verification (`hmac.compare_digest`), and every Owen completion claim on `rig96gb` is verified against concrete `wf` CLI execution evidence and SHA-256 artifact digests rather than trusting an owner label.

## Layer Architecture (L01..L10)

| Layer ID | Name | Responsibility & Security/Durability Invariants |
| :--- | :--- | :--- |
| `v25.L01` | `five_stage_handoff_compiler` | Compiles canonical `Intent` (`IntentPacket`), `Plan` (`ExecutivePlanPacket`), `Delegation` (`DelegationContract`), `Verification` (`VerificationProofPacket`), and `Consolidation` (`ConsolidationPacket`) structures aligned with `workflows/handoff-schemas.json`. |
| `v25.L02` | `envelope_schema_and_signer` | Validates required fields, regex ID patterns, and types across all stage packets and wraps them in a signed `OwenBridgeEnvelope` with canonical JSON SHA-256 digest and strict monotonic nonce enforcement. |
| `v25.L03` | `idempotent_outbox_queue` | Enqueues contracts into `jake_to_owen_queue` (persisting to `JakeBrainState` when provided) using deterministic SHA-256 idempotency keys that prevent duplicate dispatch across retries or daemon restarts. |
| `v25.L04` | `gate_d_exact_text_guard` | Hard Gate-D interceptor for outbound Owen chat messages. Always stages drafts first and refuses dispatch clearance unless `approved_send=True`, constant-time `hmac.compare_digest(sha256, approved_hash)` passes, and the outward block is lifted. Never sends live Autark chat messages or reads secret token files. |
| `v25.L05` | `autark_cursor_monotonicity` | Tracks the `ch_1m78pfsw0vy2sqpbf` sequence cursor (`last-seq`), rejects backwards cursor rewinds, skips already-processed sequence numbers on restart, and parses asks targeting Jake (`ext:api:e67228beac:Jake`). |
| `v25.L06` | `rig96gb_execution_verifier` | Enforces the standing Owen verification rule: rejects completion claims backed only by owner label `ag_1m73yrcknax6r8frz` and requires `rig96gb` host attestation, `wf` CLI run evidence (`wf call|runs|tasks|status|receipt`), and 64-hex SHA-256 artifact hashes. |
| `v25.L07` | `cross_agent_lease_arbiter` | Arbitrates single-writer file and repository leases between Jake (`rig128gb`) and Owen (`rig96gb`) with monotonic fencing tokens, TTL expiration reclamation, and path-prefix conflict refusal. |
| `v25.L08` | `owen_telemetry_normalizer` | Normalizes incoming Owen inbox, ask, heartbeat, and `wf` run events into `owen_to_jake_telemetry` records, downgrading unverified completions and surfacing stalled or blocked tasks in immediate alerts. |
| `v25.L09` | `fleet_node_workload_router` | Routes workloads across `rig128gb` (cockpit/browser only, load cap $\le 40$), `rig96gb` (Owen/always-on Hermes/repo builds), and `rig256gb` (heavy reads, LiteLLM gateway, local models). |
| `v25.L10` | `handoff_receipt_auditor` | Audits end-to-end receipt linkage from `Intent` $\to$ `Plan` $\to$ `Delegation` $\to$ `Verification` $\to$ `Consolidation`, flagging any dangling handoffs or broken foreign keys and sealing the chain Merkle root. |

## Verification

Run the standalone test suite:

```bash
python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v25/test_v25.py
```
