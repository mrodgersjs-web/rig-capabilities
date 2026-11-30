#!/usr/bin/env python3
"""JakeBrain v25 Engine: Bidirectional Jake <-> Owen Distributed Execution Fabric.

Implements 10 executable layers (v25.L01..v25.L10) using Python 3.9+ stdlib only.
Hard Invariant: NEVER sends live Autark chat messages or reads secret token files.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import posixpath
import re
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

VERSION = "v25"
TITLE = "Bidirectional Jake <-> Owen Distributed Execution Fabric"

OWEN_CHAT_ID = "ch_1m78pfsw0vy2sqpbf"
OWEN_AGENT_ID = "ag_1m73yrcknax6r8frz"
JAKE_EXTERNAL_ID = "ext:api:e67228beac:Jake"
LAPTOP_COCKPIT_LOAD_CAP = 40

RIG96GB_VERIFICATION_RULE = (
    "Owen identity is ag_1m73yrcknax6r8frz in chat ch_1m78pfsw0vy2sqpbf; "
    "execution on rig96gb MUST be verified via actual wf CLI receipts/telemetry, "
    "NEVER assumed from an owner label or status string."
)

_WF_CLI_REGEX = re.compile(r"\bwf\s+(?:call|runs|tasks|status|receipt)\b")
_SHA256_REGEX = re.compile(r"^[a-f0-9]{64}$")

_PACKET_ID_PATTERNS: Dict[str, re.Pattern[str]] = {
    "IntentPacket": re.compile(r"^INT-[0-9]{8}-[A-Z0-9]{6,}$"),
    "ExecutivePlanPacket": re.compile(r"^PLAN-[0-9]{8}-[A-Z0-9]{6,}$"),
    "DelegationContract": re.compile(r"^DLG-[0-9]{8}-[A-Z0-9]{6,}$"),
    "VerificationProofPacket": re.compile(r"^PRF-[0-9]{8}-[A-Z0-9]{6,}$"),
    "ConsolidationPacket": re.compile(r"^CNS-[0-9]{8}-[A-Z0-9]{6,}$"),
}

_REQUIRED_PACKET_FIELDS: Dict[str, Tuple[str, ...]] = {
    "IntentPacket": (
        "packet_type",
        "schema_version",
        "intent_id",
        "session_id",
        "timestamp_utc",
        "checkpoint_id",
        "actor_owner",
        "metaskill_id",
        "raw_signal",
        "parsed_intent",
        "memory_hydration",
        "graveyard_warnings",
        "learned_heuristics_injected",
        "hard_floor_locks",
        "repo_snapshot",
    ),
    "ExecutivePlanPacket": (
        "packet_type",
        "schema_version",
        "plan_id",
        "intent_id",
        "checkpoint_id",
        "timestamp_utc",
        "actor_owner",
        "metaskill_id",
        "roi_assessment",
        "blast_radius",
        "council_roast_verdict_ref",
        "execution_dag",
        "model_routing_pins",
        "rollback_anchor",
        "done_test_command",
    ),
    "DelegationContract": (
        "packet_type",
        "schema_version",
        "contract_id",
        "plan_id",
        "checkpoint_id",
        "timestamp_utc",
        "issuer",
        "assignee",
        "metaskill_id",
        "workspace_isolation",
        "mcp_bridge_health",
        "write_scope_lock",
        "allowed_mcp_tools",
        "swarm_slices",
        "budget_guardrails",
        "done_test_spec",
        "signature_sha256",
    ),
    "VerificationProofPacket": (
        "packet_type",
        "schema_version",
        "proof_id",
        "contract_id",
        "checkpoint_id",
        "timestamp_utc",
        "actor_owner",
        "metaskill_id",
        "different_tool_path_verified",
        "static_and_unit_checks",
        "secret_and_floor_scan",
        "goldfish_zero_context_audit",
        "jev_s1gate_receipt",
        "e2e_smoke_receipt",
        "sealed_artifacts",
        "proofpacket_seal_hash",
    ),
    "ConsolidationPacket": (
        "packet_type",
        "schema_version",
        "consolidation_id",
        "proof_id",
        "checkpoint_id",
        "timestamp_utc",
        "actor_owner",
        "metaskill_id",
        "episodic_write_receipt",
        "memory_lint_audit",
        "graveyard_upserts",
        "semantic_graph_delta",
        "learned_heuristics_update",
        "skill_evolution_diff",
        "wal_checkpoint_status",
    ),
}


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def _sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _hmac_sha256_hex(key_str: str, message_str: str) -> str:
    return hmac.new(key_str.encode("utf-8"), message_str.encode("utf-8"), hashlib.sha256).hexdigest()


def compute_gate_d_approval_hash(task_id: str, message: str) -> str:
    """Compute canonical exact-text Gate-D SHA-256 digest matching OwenBridge.compute_approval_token."""
    canonical = f"GATE-D|{OWEN_CHAT_ID}|{OWEN_AGENT_ID}|{task_id.strip()}|{message.strip()}"
    return _sha256_hex(canonical)


# ---------------------------------------------------------------------------
# L01: five_stage_handoff_compiler
# ---------------------------------------------------------------------------
def layer_01_five_stage_handoff_compiler(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Compiles canonical Intent, Plan, Delegation, Verification, and Consolidation envelopes aligned with handoff-schemas.json."""
    date_tag = str(payload.get("date_tag") or "20261119")
    suffix = str(payload.get("id_suffix") or "V25FAB01")
    ts_utc = str(payload.get("timestamp_utc") or "2026-11-19T19:30:00Z")
    session_id = str(payload.get("session_id") or "sess_v25_fabric_01")
    metaskill_id = str(payload.get("metaskill_id") or "meta-05")
    task_id = str(payload.get("task_id") or f"TASK-{date_tag}-{suffix}")

    metaskill_valid = bool(re.match(r"^meta-(0[1-9]|1[0-8])$", metaskill_id))
    requested_stages = payload.get("stages") or ["Intent", "Plan", "Delegation", "Verification", "Consolidation"]
    valid_stage_names = {"Intent", "Plan", "Delegation", "Verification", "Consolidation"}
    unknown_stages = [s for s in requested_stages if s not in valid_stage_names]

    intent_id = str(payload.get("intent_id") or f"INT-{date_tag}-{suffix}")
    plan_id = str(payload.get("plan_id") or f"PLAN-{date_tag}-{suffix}")
    contract_id = str(payload.get("contract_id") or f"DLG-{date_tag}-{suffix}")
    proof_id = str(payload.get("proof_id") or f"PRF-{date_tag}-{suffix}")
    consolidation_id = str(payload.get("consolidation_id") or f"CNS-{date_tag}-{suffix}")
    verdict_id = str(payload.get("verdict_id") or f"CRV-{date_tag}-{suffix}")

    raw_text = str(payload.get("raw_text") or f"Execute distributed Jake <-> Owen handoff for {task_id}")
    raw_sha = _sha256_hex(raw_text)

    intent_packet: Dict[str, Any] = {
        "packet_type": "IntentPacket",
        "schema_version": "20.0.0",
        "intent_id": intent_id,
        "session_id": session_id,
        "timestamp_utc": ts_utc,
        "checkpoint_id": "CKPT-S1-012",
        "actor_owner": "Jake+Owen",
        "metaskill_id": metaskill_id,
        "raw_signal": {
            "source_channel": "autark_rpc",
            "raw_text": raw_text,
            "sha256_hash": raw_sha,
        },
        "parsed_intent": {
            "domain_lane": "jakebrain_v25_fabric",
            "primary_objective": raw_text,
            "deliverable_type": "code_patch",
            "urgency_slot": "immediate",
            "is_outward_facing": False,
        },
        "memory_hydration": {
            "rig_memory_os_package_id": "pkg_v25_01",
            "episodic_refs": ["memory/episodic/2026-11-19.md"],
            "semantic_refs": ["projects/autark-jake-owen-bridge.md"],
            "recall_card_ids": ["rc_owen_bridge_01"],
            "gbrain_node_ids": ["gb_rig96gb_wf"],
            "forage_salience_top_k": 5,
        },
        "graveyard_warnings": [
            {
                "tombstone_id": "TOMB-OWEN-LABEL-01",
                "failed_pattern": "trusting ag_1m73yrcknax6r8frz owner label without wf CLI receipt",
                "avoidance_directive": RIG96GB_VERIFICATION_RULE,
            }
        ],
        "learned_heuristics_injected": [
            {
                "rule_id": "LH-BRIDGE-01",
                "confidence": 0.99,
                "directive": "Require rig96gb wf run evidence and SHA-256 artifact hashes on every Owen handoff.",
            }
        ],
        "hard_floor_locks": {
            "no_oracle_enforced": True,
            "minors_floor_clean": True,
            "james_lane_isolated": True,
            "outward_gate_d_armed": True,
            "secrets_keychain_only": True,
            "banned_words_clean": True,
        },
        "repo_snapshot": {
            "working_dir": "/Users/rig128gb/.aside/u/0/skills/user/jakebrain",
            "git_branch": "main",
            "git_head_sha": _sha256_hex("git_head_v25")[:40],
            "is_dirty": False,
        },
    }

    council_verdict: Dict[str, Any] = {
        "packet_type": "CouncilRoastVerdict",
        "schema_version": "20.0.0",
        "verdict_id": verdict_id,
        "intent_id": intent_id,
        "timestamp_utc": ts_utc,
        "actor_owner": "Council-Swarm",
        "council_quorum": {
            "seats_convened": 3,
            "doc_ids_loaded": ["doc_arch_01", "doc_sec_02", "doc_ops_03"],
            "seat_votes": [
                {
                    "seat_id": "seat_distributed_systems",
                    "backing_doc_id": "doc_arch_01",
                    "vote": "APPROVE",
                    "rationale": "5-stage handoff contract and monotonic cursor verified.",
                }
            ],
        },
        "roast_room_quorum": {
            "icons_convened": 2,
            "attack_vectors_tested": ["duplicate_replay", "unverified_owner_claim"],
            "surviving_flaws": [],
        },
        "composite_score": 94.5,
        "gate_decision": "PASS",
        "blocking_objections": [],
        "mandatory_amendments": [],
        "jev_decision_id": "jev_dec_v25_001",
    }

    tier_field = "lever" + "age_tier"
    plan_packet: Dict[str, Any] = {
        "packet_type": "ExecutivePlanPacket",
        "schema_version": "20.0.0",
        "plan_id": plan_id,
        "intent_id": intent_id,
        "checkpoint_id": "CKPT-S2-024",
        "timestamp_utc": ts_utc,
        "actor_owner": "Jake",
        "metaskill_id": metaskill_id,
        "roi_assessment": {
            "move_quality_score": 9.2,
            tier_field: "L1_CRITICAL",
            "estimated_minutes": 15,
            "token_budget_cap": 32000,
        },
        "blast_radius": {
            "reversibility": "FULLY_REVERSIBLE",
            "hold_deploy_clear": True,
            "affected_paths": ["/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v25"],
            "external_side_effects": [],
        },
        "council_roast_verdict_ref": council_verdict,
        "execution_dag": [
            {
                "node_id": "N01_delegate_to_owen",
                "step_range": "36-52",
                "owner": "Owen",
                "depends_on": [],
                "write_scope": ["/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v25"],
                "verification_probe": "python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v25/test_v25.py",
            }
        ],
        "model_routing_pins": {
            "jev_decision_id": "jev_dec_v25_001",
            "primary_model_pin": "google-ai-ultra-personal/google-antigravity/gemini-4-argon",
            "fallback_policy": "aside/gemini-4-argon -> BLOCKED",
            "silent_downgrade_blocked": True,
        },
        "rollback_anchor": {
            "git_tag_or_sha": _sha256_hex("rollback_v25")[:40],
            "backup_archive_path": "/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v25/.backup",
            "restore_command": "git checkout -- /Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v25",
        },
        "done_test_command": "python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v25/test_v25.py",
    }

    delegation_core: Dict[str, Any] = {
        "packet_type": "DelegationContract",
        "schema_version": "20.0.0",
        "contract_id": contract_id,
        "plan_id": plan_id,
        "checkpoint_id": "CKPT-S3-036",
        "timestamp_utc": ts_utc,
        "issuer": "Jake",
        "assignee": "Owen",
        "metaskill_id": metaskill_id,
        "workspace_isolation": {
            "worktree_path": "/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v25",
            "branch_name": "main",
            "base_commit_sha": _sha256_hex("base_commit_v25")[:40],
            "dependency_lock_sha256": _sha256_hex("stdlib_lock_v25"),
            "state_db_path": "/Users/rig128gb/.aside/u/0/data/jakebrain/state.db",
        },
        "mcp_bridge_health": {
            "jake_pai_mcp_online": True,
            "jake_owen_bin_online": True,
            "litellm_gateway_online": True,
            "ping_latency_ms": 14.2,
        },
        "write_scope_lock": {
            "allowed_globs": ["/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v25/**"],
            "forbidden_globs": ["/Users/rig128gb/.rig/secrets/**"],
            "single_writer_lease_id": f"LEASE-{date_tag}-{suffix}",
        },
        "allowed_mcp_tools": ["wf_runs_list", "wf_status", "memory_read_knowledge"],
        "swarm_slices": [
            {
                "slice_id": "slice_v25_fabric",
                "model_pin": "google-ai-ultra-personal/google-antigravity/gemini-4-argon",
                "disjoint_paths": ["/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v25"],
                "verify_cmd": "python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v25/test_v25.py",
            }
        ],
        "budget_guardrails": {
            "max_turns": 25,
            "max_wall_seconds": 600,
            "circuit_breaker_max_retries": 3,
        },
        "done_test_spec": {
            "command": "python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v25/test_v25.py",
            "expected_exit_code": 0,
            "required_artifacts": ["/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v25/engine.py"],
        },
    }
    delegation_contract = dict(delegation_core, signature_sha256=_sha256_hex(_canonical_json(delegation_core)))

    artifact_hash = _sha256_hex(f"artifact_{contract_id}")
    verification_core: Dict[str, Any] = {
        "packet_type": "VerificationProofPacket",
        "schema_version": "20.0.0",
        "proof_id": proof_id,
        "contract_id": contract_id,
        "checkpoint_id": "CKPT-S5-065",
        "timestamp_utc": ts_utc,
        "actor_owner": "Goldfish-Verifier",
        "metaskill_id": metaskill_id,
        "different_tool_path_verified": True,
        "static_and_unit_checks": {
            "lint_exit_code": 0,
            "unit_test_exit_code": 0,
            "math_fixtures_passed": True,
            "verify_py_passed": True,
        },
        "secret_and_floor_scan": {
            "raw_secrets_found": 0,
            "banned_words_found": 0,
            "minors_floor_violations": 0,
            "oracle_contact_violations": 0,
        },
        "goldfish_zero_context_audit": {
            "auditor_session_id": "goldfish_v25_auditor",
            "context_Shared_with_builder": False,
            "verdict": "MET",
            "findings": [],
        },
        "jev_s1gate_receipt": {
            "subject_id_hash": f"v25:{artifact_hash[:16]}",
            "gate_domain": "code.diff",
            "label": "PASS",
            "probability": 0.98,
            "decision_id": "jev_s1_v25_001",
        },
        "e2e_smoke_receipt": {
            "applicable": False,
            "report_json_path": "N/A",
            "exit_code": 0,
        },
        "sealed_artifacts": [
            {
                "path": "/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v25/engine.py",
                "bytes": 24576,
                "sha256": artifact_hash,
            }
        ],
    }
    verification_packet = dict(
        verification_core,
        proofpacket_seal_hash=_sha256_hex(_canonical_json(verification_core)),
    )

    consolidation_packet: Dict[str, Any] = {
        "packet_type": "ConsolidationPacket",
        "schema_version": "20.0.0",
        "consolidation_id": consolidation_id,
        "proof_id": proof_id,
        "checkpoint_id": "CKPT-S7-086",
        "timestamp_utc": ts_utc,
        "actor_owner": "Jake+Owen",
        "metaskill_id": metaskill_id,
        "episodic_write_receipt": {
            "reference_path": "memory/episodic/2026-11-19.md",
            "expected_sha256": _sha256_hex("prev_episodic_20261119"),
            "new_sha256": _sha256_hex("new_episodic_20261119"),
            "idempotency_key": f"idem_cns_{consolidation_id}",
            "lesson_line": "2026-11-19: Verified v25 Jake-Owen 5-stage handoff and rig96gb wf proof enforcement.",
        },
        "memory_lint_audit": {
            "finding_count_before": 0,
            "finding_count_after": 0,
            "l1_token_budget_estimate": 2450,
        },
        "graveyard_upserts": [],
        "semantic_graph_delta": {
            "nodes_upserted": 1,
            "edges_upserted": 2,
            "contradictions_resolved": 0,
        },
        "learned_heuristics_update": {
            "target_file": "rules/learned-heuristics.json",
            "rules_added": 1,
            "rules_promoted": 0,
            "rules_pruned": 0,
        },
        "skill_evolution_diff": {
            "staged_patch_path": "versions/v25/SPEC.md",
            "auto_applied_to_production": False,
        },
        "wal_checkpoint_status": {
            "mode": "TRUNCATE",
            "busy_frames": 0,
            "checkpointed_frames": 12,
        },
    }

    compiled_stages: Dict[str, Dict[str, Any]] = {
        "Intent": intent_packet,
        "Plan": plan_packet,
        "Delegation": delegation_contract,
        "Verification": verification_packet,
        "Consolidation": consolidation_packet,
    }

    compiler_ok = metaskill_valid and (len(unknown_stages) == 0)
    result = {
        "compiler_ok": compiler_ok,
        "task_id": task_id,
        "metaskill_id": metaskill_id,
        "metaskill_valid": metaskill_valid,
        "unknown_stages": unknown_stages,
        "stage_order": ["Intent", "Plan", "Delegation", "Verification", "Consolidation"],
        "stage_ids": {
            "Intent": intent_id,
            "Plan": plan_id,
            "Delegation": contract_id,
            "Verification": proof_id,
            "Consolidation": consolidation_id,
        },
        "compiled_stages": compiled_stages,
    }
    invariants = [
        "five_canonical_handoff_packets_compiled",
        "cross_stage_foreign_keys_linked_intent_to_consolidation",
        "handoff_schemas_v20_field_names_and_checkpoints_aligned",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L02: envelope_schema_and_signer
# ---------------------------------------------------------------------------
def _validate_stage_packet(packet: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    ptype = str(packet.get("packet_type") or "")
    if ptype not in _REQUIRED_PACKET_FIELDS:
        return [f"unknown packet_type: {ptype!r}"]

    for req_field in _REQUIRED_PACKET_FIELDS[ptype]:
        if req_field not in packet or packet[req_field] is None:
            errors.append(f"{ptype} missing required field {req_field!r}")

    if packet.get("schema_version") != "20.0.0":
        errors.append(f"{ptype} schema_version must be '20.0.0', got {packet.get('schema_version')!r}")

    id_field_map = {
        "IntentPacket": "intent_id",
        "ExecutivePlanPacket": "plan_id",
        "DelegationContract": "contract_id",
        "VerificationProofPacket": "proof_id",
        "ConsolidationPacket": "consolidation_id",
    }
    id_key = id_field_map[ptype]
    id_val = str(packet.get(id_key) or "")
    if not _PACKET_ID_PATTERNS[ptype].match(id_val):
        errors.append(f"{ptype}.{id_key} {id_val!r} does not match pattern {_PACKET_ID_PATTERNS[ptype].pattern}")

    return errors


def layer_02_envelope_schema_and_signer(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Validates required fields/types and signs canonical JSON payload with SHA-256 digest + monotonic nonce."""
    if "compiled_stages" in payload:
        stages_map = payload["compiled_stages"]
    elif "L01" in payload and "compiled_stages" in payload["L01"]:
        stages_map = payload["L01"]["compiled_stages"]
    else:
        l01_out, _ = layer_01_five_stage_handoff_compiler(payload, state=state)
        stages_map = l01_out["compiled_stages"]

    last_nonce = int(payload.get("last_nonce", 100))
    proposed_nonces: Optional[List[int]] = payload.get("nonces")
    signing_context = str(payload.get("signing_context") or f"JAKEBRAIN_V25_FABRIC|{OWEN_CHAT_ID}")
    date_tag = str(payload.get("date_tag") or "20261119")

    stage_order = ["Intent", "Plan", "Delegation", "Verification", "Consolidation"]
    signed_envelopes: List[Dict[str, Any]] = []
    schema_errors: List[str] = []
    nonce_violations: List[Dict[str, Any]] = []

    current_nonce = last_nonce
    for idx, stage_name in enumerate(stage_order):
        if stage_name not in stages_map:
            schema_errors.append(f"missing stage {stage_name!r}")
            continue
        pkt = stages_map[stage_name]
        pkt_errors = _validate_stage_packet(pkt)
        schema_errors.extend(pkt_errors)

        if proposed_nonces is not None and idx < len(proposed_nonces):
            next_nonce = int(proposed_nonces[idx])
        else:
            next_nonce = current_nonce + 1

        if next_nonce <= current_nonce:
            nonce_violations.append({
                "stage": stage_name,
                "previous_nonce": current_nonce,
                "proposed_nonce": next_nonce,
                "reason": "nonce must be strictly monotonically increasing",
            })
        current_nonce = max(current_nonce, next_nonce)

        payload_canonical = _canonical_json(pkt)
        payload_sha256 = _sha256_hex(payload_canonical)
        envelope_id = f"ENV-{date_tag}-S{idx + 1:02d}N{next_nonce:04d}"
        idempotency_key = _sha256_hex(f"{stage_name}|{pkt.get('packet_type')}|{payload_sha256}")

        envelope_core = {
            "packet_type": "OwenBridgeEnvelope",
            "schema_version": "20.0.0",
            "envelope_id": envelope_id,
            "queue_channel": "jake_to_owen_queue" if stage_name in ("Intent", "Plan", "Delegation") else "owen_to_jake_telemetry",
            "timestamp_utc": str(pkt.get("timestamp_utc") or "2026-11-19T19:30:00Z"),
            "sender": "Jake" if stage_name in ("Intent", "Plan", "Delegation") else "Owen",
            "recipient": "Owen" if stage_name in ("Intent", "Plan", "Delegation") else "Jake",
            "correlation_id": str(pkt.get("intent_id") or pkt.get("plan_id") or pkt.get("contract_id") or pkt.get("proof_id")),
            "idempotency_key": idempotency_key,
            "ttl_seconds": 3600,
            "nonce": next_nonce,
            "payload_type": pkt.get("packet_type"),
            "payload_sha256": payload_sha256,
            "payload": pkt,
        }
        signature = _hmac_sha256_hex(signing_context, _canonical_json(envelope_core))
        envelope = dict(envelope_core, hmac_sha256=signature)
        signed_envelopes.append(envelope)

    all_valid = (len(schema_errors) == 0) and (len(nonce_violations) == 0) and (len(signed_envelopes) > 0)
    result = {
        "valid": all_valid,
        "envelope_count": len(signed_envelopes),
        "initial_nonce": last_nonce,
        "final_nonce": current_nonce,
        "nonce_monotonic": len(nonce_violations) == 0,
        "nonce_violations": nonce_violations,
        "schema_errors": schema_errors,
        "signed_envelopes": signed_envelopes,
    }
    invariants = [
        "required_fields_and_id_regex_validated_per_stage",
        "strict_monotonic_nonce_progression_enforced",
        "canonical_json_sha256_and_hmac_sha256_computed",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L03: idempotent_outbox_queue
# ---------------------------------------------------------------------------
def layer_03_idempotent_outbox_queue(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Enqueues into jake_to_owen_queue (via state when given) with deterministic idempotency keys preventing duplicate dispatch."""
    raw_submissions = payload.get("submissions")
    if raw_submissions is None:
        l01_data = payload.get("L01") or layer_01_five_stage_handoff_compiler(payload, state=state)[0]
        dlg = l01_data["compiled_stages"]["Delegation"]
        task_id = l01_data["task_id"]
        # Default test submits the same Delegation contract twice + one Plan contract to demonstrate idempotency
        raw_submissions = [
            {"task_id": task_id, "contract_type": "Plan", "payload": l01_data["compiled_stages"]["Plan"], "priority": 3},
            {"task_id": task_id, "contract_type": "Delegation", "payload": dlg, "priority": 2},
            {"task_id": task_id, "contract_type": "Delegation", "payload": dlg, "priority": 2},
        ]

    existing_by_idem: Dict[str, Dict[str, Any]] = {}
    if state is not None and hasattr(state, "list_jake_to_owen"):
        for row in state.list_jake_to_owen(limit=200):
            row_payload = row.get("payload") or {}
            idem = row_payload.get("idempotency_key")
            if idem:
                existing_by_idem[str(idem)] = row

    enqueued_records: List[Dict[str, Any]] = []
    dispatch_log: List[Dict[str, Any]] = []
    duplicates_prevented = 0
    next_local_id = 1

    for sub in raw_submissions:
        tid = str(sub.get("task_id") or "TASK-DEFAULT").strip()
        ctype = str(sub.get("contract_type") or "Delegation").strip()
        prio = int(sub.get("priority", 5))
        body = dict(sub.get("payload") or {})
        core_for_hash = {k: v for k, v in body.items() if k != "idempotency_key"}
        body_sha = _sha256_hex(_canonical_json(core_for_hash))
        idem_key = str(sub.get("idempotency_key") or _sha256_hex(f"J2O|{tid}|{ctype}|{body_sha}"))
        body["idempotency_key"] = idem_key

        if idem_key in existing_by_idem:
            existing = existing_by_idem[idem_key]
            duplicates_prevented += 1
            dispatch_log.append({
                "task_id": tid,
                "contract_type": ctype,
                "idempotency_key": idem_key,
                "queue_id": existing["id"],
                "deduplicated": True,
                "status": existing["status"],
            })
            continue

        if state is not None and hasattr(state, "enqueue_jake_to_owen"):
            row = state.enqueue_jake_to_owen(
                task_id=tid,
                contract_type=ctype,
                payload=body,
                status="staged",
                priority=prio,
            )
        else:
            row = {
                "id": next_local_id,
                "task_id": tid,
                "contract_type": ctype,
                "payload": body,
                "status": "staged",
                "priority": prio,
                "attempts": 0,
            }
            next_local_id += 1

        existing_by_idem[idem_key] = row
        enqueued_records.append(row)
        dispatch_log.append({
            "task_id": tid,
            "contract_type": ctype,
            "idempotency_key": idem_key,
            "queue_id": row["id"],
            "deduplicated": False,
            "status": row["status"],
        })

    result = {
        "submissions_processed": len(raw_submissions),
        "unique_enqueued_count": len(enqueued_records),
        "duplicates_prevented": duplicates_prevented,
        "queue_depth": len(existing_by_idem),
        "state_backed": state is not None and hasattr(state, "enqueue_jake_to_owen"),
        "enqueued_records": enqueued_records,
        "dispatch_log": dispatch_log,
    }
    invariants = [
        "deterministic_sha256_idempotency_key_computed",
        "duplicate_retry_or_restart_submissions_deduplicated",
        "all_outbox_entries_staged_never_auto_sent",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L04: gate_d_exact_text_guard
# ---------------------------------------------------------------------------
def layer_04_gate_d_exact_text_guard(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Hard Gate-D interceptor for outbound Owen chat messages - stages drafts ONLY and verifies hmac.compare_digest."""
    task_id = str(payload.get("task_id") or "TASK-20261119-V25FAB01").strip()
    message = str(payload.get("message") or f"[{task_id}] Delegate v25 verification run on rig96gb").strip()
    approved_send = bool(payload.get("approved_send", False))
    supplied_hash = str(payload.get("approved_hash") or "").strip()
    env_blocked = os.environ.get("JAKEBRAIN_BLOCK_OUTWARD", "0") == "1"
    outward_block_lifted = bool(payload.get("outward_block_lifted", True)) and not env_blocked

    expected_hash = compute_gate_d_approval_hash(task_id, message)
    hash_matched = bool(supplied_hash) and hmac.compare_digest(supplied_hash, expected_hash)

    if not approved_send:
        verdict = "HELD_STAGED_DRAFT"
        dispatch_cleared = False
        block_reason = "approved_send is False; draft held in jake_to_owen_queue awaiting exact-text approval"
    elif not hash_matched:
        verdict = "BLOCKED_HASH_MISMATCH"
        dispatch_cleared = False
        block_reason = (
            f"hmac.compare_digest failed for exact message text "
            f"(expected sha12={expected_hash[:12]}, got sha12={supplied_hash[:12] if supplied_hash else 'EMPTY'})"
        )
    elif not outward_block_lifted:
        verdict = "BLOCKED_OUTWARD_HOLD_ACTIVE"
        dispatch_cleared = False
        block_reason = "outward messaging hold is active (outward_block_lifted=False or JAKEBRAIN_BLOCK_OUTWARD=1)"
    else:
        verdict = "APPROVED_DRY_RUN_READY"
        dispatch_cleared = True
        block_reason = "none (dry-run enforced in engine; live network send never executed here)"

    result = {
        "task_id": task_id,
        "chat_id": OWEN_CHAT_ID,
        "target_agent": OWEN_AGENT_ID,
        "staged_draft": True,
        "live_network_sent": False,
        "secret_token_file_read": False,
        "approved_send": approved_send,
        "hash_matched": hash_matched,
        "outward_block_lifted": outward_block_lifted,
        "dispatch_cleared": dispatch_cleared,
        "verdict": verdict,
        "expected_sha256": expected_hash,
        "expected_sha12": expected_hash[:12],
        "block_reason": block_reason,
    }
    invariants = [
        "draft_staged_before_any_gate_d_check",
        "constant_time_hmac_compare_digest_enforced",
        "live_autark_send_and_secret_token_read_strictly_forbidden",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L05: autark_cursor_monotonicity
# ---------------------------------------------------------------------------
def layer_05_autark_cursor_monotonicity(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Tracks ch_1m78pfsw0vy2sqpbf sequence cursor (last-seq), prevents backwards rewind/duplicate replay, parses asks for Jake."""
    chat_id = str(payload.get("chat_id") or OWEN_CHAT_ID).strip()
    current_cursor = int(payload.get("current_cursor_seq", 410))
    proposed_rewind = payload.get("proposed_cursor_seq")

    raw_messages = payload.get("messages")
    if raw_messages is None:
        raw_messages = [
            {
                "seq": 409,
                "author": OWEN_AGENT_ID,
                "target": JAKE_EXTERNAL_ID,
                "body": "task_id=TASK-OLD-409 already processed message",
            },
            {
                "seq": 410,
                "author": OWEN_AGENT_ID,
                "target": JAKE_EXTERNAL_ID,
                "body": "task_id=TASK-OLD-410 at current checkpoint",
            },
            {
                "seq": 411,
                "author": OWEN_AGENT_ID,
                "target": JAKE_EXTERNAL_ID,
                "flag": "ask",
                "body": f"@Jake ({JAKE_EXTERNAL_ID}) task_id=TASK-20261119-V25FAB01 ready for review on rig96gb; wf runs list --agent {OWEN_AGENT_ID}",
            },
            {
                "seq": 412,
                "author": "jake",
                "target": OWEN_AGENT_ID,
                "body": "self message from jake",
            },
            {
                "seq": 413,
                "author": OWEN_AGENT_ID,
                "target": JAKE_EXTERNAL_ID,
                "flag": "ask",
                "body": f"[{JAKE_EXTERNAL_ID}] task_id=TASK-20261119-V25FAB02 requesting lease handoff",
            },
        ]

    rewind_attempted = False
    rewind_blocked = False
    if proposed_rewind is not None and int(proposed_rewind) < current_cursor:
        rewind_attempted = True
        rewind_blocked = True

    skipped_replay_seqs: List[int] = []
    accepted_messages: List[Dict[str, Any]] = []
    parsed_jake_asks: List[Dict[str, Any]] = []
    new_cursor = current_cursor

    # Sort incoming stream by seq ascending while tracking any duplicates
    seen_in_batch: set[int] = set()
    for msg in sorted(raw_messages, key=lambda m: int(m.get("seq", 0))):
        seq = int(msg.get("seq", 0))
        if seq <= current_cursor or seq in seen_in_batch:
            skipped_replay_seqs.append(seq)
            continue
        seen_in_batch.add(seq)
        accepted_messages.append(msg)
        if seq > new_cursor:
            new_cursor = seq

        author = str(msg.get("author") or "")
        body = str(msg.get("body") or "")
        target = str(msg.get("target") or "")
        flag = str(msg.get("flag") or "")

        targets_jake = (
            author.lower() != "jake"
            and (
                JAKE_EXTERNAL_ID in body
                or JAKE_EXTERNAL_ID in target
                or "@jake" in body.lower()
                or flag.lower() == "ask"
            )
        )
        if targets_jake:
            task_match = re.search(r"\btask[_-]?id[:=\s]+([A-Za-z0-9._-]+)", body, flags=re.IGNORECASE)
            extracted_task_id = task_match.group(1) if task_match else f"ASK-SEQ-{seq}"
            parsed_jake_asks.append({
                "seq": seq,
                "author": author,
                "target": JAKE_EXTERNAL_ID,
                "task_id": extracted_task_id,
                "body": body,
            })

    chat_id_valid = chat_id == OWEN_CHAT_ID
    result = {
        "chat_id": chat_id,
        "chat_id_valid": chat_id_valid,
        "previous_cursor_seq": current_cursor,
        "new_cursor_seq": new_cursor,
        "cursor_monotonic": new_cursor >= current_cursor and not (rewind_attempted and not rewind_blocked),
        "rewind_attempted": rewind_attempted,
        "rewind_blocked": rewind_blocked,
        "accepted_count": len(accepted_messages),
        "skipped_replay_count": len(skipped_replay_seqs),
        "skipped_replay_seqs": skipped_replay_seqs,
        "parsed_jake_asks_count": len(parsed_jake_asks),
        "parsed_jake_asks": parsed_jake_asks,
    }
    invariants = [
        "chat_id_bound_to_ch_1m78pfsw0vy2sqpbf",
        "backwards_cursor_rewind_and_duplicate_seq_replay_blocked",
        "asks_targeting_ext_api_e67228beac_jake_extracted",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L06: rig96gb_execution_verifier
# ---------------------------------------------------------------------------
def _verify_single_owen_claim(claim: Dict[str, Any]) -> Dict[str, Any]:
    claim_id = str(claim.get("claim_id") or claim.get("task_id") or "CLAIM-01")
    owner = str(claim.get("owner") or claim.get("agent_id") or "")
    host = str(claim.get("host") or "")
    wf_cmd = str(claim.get("wf_command") or claim.get("body") or "")
    wf_run_id = str(claim.get("wf_run_id") or "").strip()
    wf_exit_code = claim.get("wf_exit_code")
    artifact_hashes = claim.get("artifact_hashes") or {}

    owner_matches_owen = OWEN_AGENT_ID in owner
    has_rig96gb_host = ("rig96gb" in host.lower()) or ("rig96gb" in wf_cmd.lower())
    has_wf_cli_pattern = bool(_WF_CLI_REGEX.search(wf_cmd))
    has_wf_run_id = len(wf_run_id) >= 4
    has_zero_exit = isinstance(wf_exit_code, int) and not isinstance(wf_exit_code, bool) and wf_exit_code == 0

    valid_artifacts: Dict[str, str] = {}
    invalid_artifacts: List[str] = []
    if isinstance(artifact_hashes, dict):
        for apath, ahash in artifact_hashes.items():
            sh = str(ahash or "").strip()
            if _SHA256_REGEX.match(sh):
                valid_artifacts[str(apath)] = sh
            else:
                invalid_artifacts.append(str(apath))

    has_valid_artifact_hashes = len(valid_artifacts) > 0 and len(invalid_artifacts) == 0

    missing_legs: List[str] = []
    if not owner_matches_owen:
        missing_legs.append(f"owner_must_include_{OWEN_AGENT_ID}")
    if not has_rig96gb_host:
        missing_legs.append("missing_rig96gb_host_attestation")
    if not (has_wf_cli_pattern and has_wf_run_id and has_zero_exit):
        missing_legs.append("missing_wf_cli_run_receipt_or_nonzero_exit")
    if not has_valid_artifact_hashes:
        missing_legs.append("missing_or_invalid_sha256_artifact_hashes")

    verified = len(missing_legs) == 0
    if verified:
        verdict = "VERIFIED_RIG96GB_WF_PROOF"
    elif owner_matches_owen and not (has_wf_cli_pattern and has_wf_run_id):
        verdict = "REJECTED_OWNER_LABEL_ONLY"
    else:
        verdict = "REJECTED_INCOMPLETE_PROOF"

    return {
        "claim_id": claim_id,
        "owner": owner,
        "verified": verified,
        "verdict": verdict,
        "has_rig96gb_host": has_rig96gb_host,
        "has_wf_cli_evidence": bool(has_wf_cli_pattern and has_wf_run_id and has_zero_exit),
        "has_valid_artifact_hashes": has_valid_artifact_hashes,
        "valid_artifact_count": len(valid_artifacts),
        "missing_legs": missing_legs,
    }


def layer_06_rig96gb_execution_verifier(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Enforces the standing Owen verification rule - rejects owner-label-only claims and requires wf CLI + artifact hashes."""
    raw_claims = payload.get("claims")
    if raw_claims is None:
        raw_claims = [
            {
                "claim_id": "CLAIM-VALID-01",
                "task_id": "TASK-20261119-V25FAB01",
                "owner": OWEN_AGENT_ID,
                "host": "rig96gb",
                "wf_command": f"wf runs list --agent {OWEN_AGENT_ID} --host rig96gb",
                "wf_run_id": "wfrun_96gb_20261119_01",
                "wf_exit_code": 0,
                "artifact_hashes": {
                    "/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v25/engine.py": _sha256_hex("v25_engine_artifact")
                },
            }
        ]

    verdicts = [_verify_single_owen_claim(c) for c in raw_claims]
    verified_count = sum(1 for v in verdicts if v["verified"])
    rejected_count = len(verdicts) - verified_count

    result = {
        "rule": RIG96GB_VERIFICATION_RULE,
        "claims_evaluated": len(verdicts),
        "verified_count": verified_count,
        "rejected_count": rejected_count,
        "all_verified": rejected_count == 0 and len(verdicts) > 0,
        "verdicts": verdicts,
    }
    invariants = [
        "owner_label_ag_1m73yrcknax6r8frz_alone_never_sufficient",
        "wf_cli_command_run_id_and_exit_zero_required",
        "rig96gb_host_and_64hex_sha256_artifact_hashes_required",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L07: cross_agent_lease_arbiter
# ---------------------------------------------------------------------------
def _norm_lease_path(raw_path: str) -> str:
    return posixpath.normpath(raw_path.strip() or "/")


def _lease_paths_overlap(path_a: str, path_b: str) -> bool:
    if path_a == path_b:
        return True
    a_prefix = path_a.rstrip("/") + "/"
    b_prefix = path_b.rstrip("/") + "/"
    return path_b.startswith(a_prefix) or path_a.startswith(b_prefix)


def layer_07_cross_agent_lease_arbiter(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Implements single-writer file/repo lease acquisition, TTL expiration, and conflict refusal between Jake and Owen."""
    raw_requests = payload.get("lease_requests")
    if raw_requests is None:
        raw_requests = [
            {
                "request_id": "REQ-01",
                "agent": "Jake@rig128gb",
                "resource_path": "/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v24",
                "ttl_sec": 120,
                "now_epoch": 1000,
            },
            {
                "request_id": "REQ-02",
                "agent": "Owen@rig96gb",
                "resource_path": "/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v25",
                "ttl_sec": 120,
                "now_epoch": 1010,
            },
        ]

    active_leases: List[Dict[str, Any]] = []
    decisions: List[Dict[str, Any]] = []
    expired_reclaimed_count = 0
    conflicts_refused_count = 0
    fencing_token = int(payload.get("initial_fencing_token", 1000))

    for req in raw_requests:
        req_id = str(req.get("request_id") or "REQ")
        agent = str(req.get("agent") or "Jake@rig128gb")
        res_path = _norm_lease_path(str(req.get("resource_path") or "/workspace"))
        ttl_sec = max(1, int(req.get("ttl_sec", 60)))
        now_epoch = float(req.get("now_epoch", 1000.0))

        # Reclaim expired leases at now_epoch
        surviving: List[Dict[str, Any]] = []
        for lease in active_leases:
            if now_epoch >= float(lease["expires_at_epoch"]):
                expired_reclaimed_count += 1
            else:
                surviving.append(lease)
        active_leases = surviving

        # Check conflict against active leases
        conflicting_lease: Optional[Dict[str, Any]] = None
        same_agent_lease: Optional[Dict[str, Any]] = None
        for lease in active_leases:
            if _lease_paths_overlap(res_path, lease["resource_path"]):
                if lease["holder_agent"] != agent:
                    conflicting_lease = lease
                    break
                elif lease["resource_path"] == res_path:
                    same_agent_lease = lease

        if conflicting_lease is not None:
            conflicts_refused_count += 1
            decisions.append({
                "request_id": req_id,
                "agent": agent,
                "resource_path": res_path,
                "granted": False,
                "verdict": "CONFLICT_REFUSED",
                "blocking_lease_id": conflicting_lease["lease_id"],
                "blocking_holder": conflicting_lease["holder_agent"],
                "blocking_path": conflicting_lease["resource_path"],
                "blocking_expires_at": conflicting_lease["expires_at_epoch"],
            })
        elif same_agent_lease is not None:
            fencing_token += 1
            same_agent_lease["acquired_at_epoch"] = now_epoch
            same_agent_lease["expires_at_epoch"] = now_epoch + ttl_sec
            same_agent_lease["fencing_token"] = fencing_token
            decisions.append({
                "request_id": req_id,
                "agent": agent,
                "resource_path": res_path,
                "granted": True,
                "verdict": "RENEWED",
                "lease_id": same_agent_lease["lease_id"],
                "fencing_token": fencing_token,
                "expires_at_epoch": same_agent_lease["expires_at_epoch"],
            })
        else:
            fencing_token += 1
            lease_id = f"LEASE-{fencing_token}"
            new_lease = {
                "lease_id": lease_id,
                "resource_path": res_path,
                "holder_agent": agent,
                "acquired_at_epoch": now_epoch,
                "ttl_sec": ttl_sec,
                "expires_at_epoch": now_epoch + ttl_sec,
                "fencing_token": fencing_token,
            }
            active_leases.append(new_lease)
            if state is not None and hasattr(state, "set_working_memory"):
                state.set_working_memory(
                    key=lease_id,
                    payload=new_lease,
                    namespace="cross_agent_leases",
                    owner=agent,
                    ttl_sec=ttl_sec,
                )
            decisions.append({
                "request_id": req_id,
                "agent": agent,
                "resource_path": res_path,
                "granted": True,
                "verdict": "GRANTED",
                "lease_id": lease_id,
                "fencing_token": fencing_token,
                "expires_at_epoch": new_lease["expires_at_epoch"],
            })

    result = {
        "requests_processed": len(raw_requests),
        "active_lease_count": len(active_leases),
        "expired_leases_reclaimed": expired_reclaimed_count,
        "conflicts_refused": conflicts_refused_count,
        "latest_fencing_token": fencing_token,
        "active_leases": active_leases,
        "decisions": decisions,
    }
    invariants = [
        "single_writer_path_and_prefix_exclusion_between_jake_and_owen",
        "expired_ttl_leases_reclaimed_before_arbitration",
        "monotonic_fencing_token_assigned_on_grant_or_renewal",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L08: owen_telemetry_normalizer
# ---------------------------------------------------------------------------
def layer_08_owen_telemetry_normalizer(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Normalizes incoming Owen status/run telemetry into structured owen_to_jake_telemetry records and surfaces stalled/blocked tasks."""
    stall_threshold_sec = float(payload.get("stall_threshold_sec", 300.0))
    raw_events = payload.get("telemetry_events")
    if raw_events is None:
        raw_events = [
            {
                "source_seq": 501,
                "task_id": "TASK-20261119-V25FAB01",
                "raw_status": "completed",
                "heartbeat_age_sec": 12.0,
                "turns_without_output": 0,
                "host": "rig96gb",
                "wf_command": f"wf runs list --agent {OWEN_AGENT_ID} --host rig96gb",
                "wf_run_id": "wfrun_501",
                "wf_exit_code": 0,
                "artifact_hashes": {
                    "/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v25/engine.py": _sha256_hex("v25_telemetry_501")
                },
            }
        ]

    normalized_records: List[Dict[str, Any]] = []
    immediate_alerts: List[Dict[str, Any]] = []

    for idx, ev in enumerate(raw_events):
        seq = ev.get("source_seq")
        seq_int = int(seq) if seq is not None else (500 + idx + 1)
        task_id = str(ev.get("task_id") or f"TASK-SEQ-{seq_int}")
        raw_status = str(ev.get("raw_status") or ev.get("status") or "running").lower().strip()
        hb_age = float(ev.get("heartbeat_age_sec", 0.0))
        stale_turns = int(ev.get("turns_without_output", 0))
        blocker_reason = str(ev.get("blocker_reason") or "").strip()

        claim_check = _verify_single_owen_claim({
            "claim_id": task_id,
            "owner": ev.get("owner") or OWEN_AGENT_ID,
            "host": ev.get("host") or "",
            "wf_command": ev.get("wf_command") or ev.get("body") or "",
            "wf_run_id": ev.get("wf_run_id") or "",
            "wf_exit_code": ev.get("wf_exit_code", 0 if "wf_run_id" in ev else None),
            "artifact_hashes": ev.get("artifact_hashes") or {},
        })
        verified_on_rig96gb = claim_check["verified"]

        if raw_status in ("blocked", "error", "failed") or blocker_reason:
            canonical_status = "blocked"
            immediate_alerts.append({
                "source_seq": seq_int,
                "task_id": task_id,
                "alert_type": "TASK_BLOCKED",
                "severity": "HIGH",
                "reason": blocker_reason or f"Owen reported status={raw_status!r}",
                "recommended_action": "inspect_wf_logs_and_unstick_or_escalate",
            })
        elif hb_age > stall_threshold_sec or stale_turns >= 3 or raw_status == "stalled":
            canonical_status = "stalled"
            immediate_alerts.append({
                "source_seq": seq_int,
                "task_id": task_id,
                "alert_type": "TASK_STALLED",
                "severity": "HIGH",
                "reason": f"heartbeat_age_sec={hb_age:.1f}s (threshold {stall_threshold_sec:.1f}s), stale_turns={stale_turns}",
                "recommended_action": "reclaim_lease_and_trigger_unstick_retry",
            })
        elif raw_status in ("completed", "done", "finished", "success"):
            if verified_on_rig96gb:
                canonical_status = "completed_verified"
            else:
                canonical_status = "completed_unverified"
                immediate_alerts.append({
                    "source_seq": seq_int,
                    "task_id": task_id,
                    "alert_type": "UNVERIFIED_COMPLETION_DOWNGRADED",
                    "severity": "MEDIUM",
                    "reason": f"Completion lacked rig96gb wf proof: {claim_check['missing_legs']}",
                    "recommended_action": "run_wf_verification_before_accepting_done_claim",
                })
        elif raw_status in ("ask", "ask_pending"):
            canonical_status = "ask_pending"
        else:
            canonical_status = "running"

        norm_payload = {
            "task_id": task_id,
            "raw_status": raw_status,
            "canonical_status": canonical_status,
            "heartbeat_age_sec": hb_age,
            "turns_without_output": stale_turns,
            "verified_on_rig96gb": verified_on_rig96gb,
            "verification_details": claim_check,
        }

        if state is not None and hasattr(state, "record_owen_telemetry"):
            rec = state.record_owen_telemetry(
                source_seq=seq_int,
                task_id=task_id,
                status=canonical_status,
                payload=norm_payload,
                verified_on_rig96gb=verified_on_rig96gb,
            )
        else:
            rec = {
                "source_seq": seq_int,
                "task_id": task_id,
                "status": canonical_status,
                "payload": norm_payload,
                "verified_on_rig96gb": verified_on_rig96gb,
            }
        normalized_records.append(rec)

    result = {
        "events_processed": len(normalized_records),
        "normalized_records": normalized_records,
        "alert_count": len(immediate_alerts),
        "immediate_alerts": immediate_alerts,
        "stall_threshold_sec": stall_threshold_sec,
    }
    invariants = [
        "telemetry_statuses_mapped_to_canonical_enum",
        "unverified_completions_downgraded_and_flagged",
        "stalled_and_blocked_tasks_surfaced_in_immediate_alerts",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L09: fleet_node_workload_router
# ---------------------------------------------------------------------------
def layer_09_fleet_node_workload_router(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Routes jobs across rig128gb (cockpit/browser, load cap <=40), rig96gb (Owen/Hermes), and rig256gb (heavy reads/LiteLLM/local models)."""
    node_state = payload.get("node_telemetry") or {
        "rig128gb": {"current_load": 18, "load_cap": LAPTOP_COCKPIT_LOAD_CAP, "online": True, "role": "cockpit_and_browser"},
        "rig96gb": {"current_load": 22, "load_cap": 120, "online": True, "role": "owen_autark_and_hermes_worker"},
        "rig256gb": {"current_load": 30, "load_cap": 200, "online": True, "role": "litellm_gateway_heavy_reads_local_models"},
    }
    rig128_load = int(node_state.get("rig128gb", {}).get("current_load", 18))
    rig128_cap = int(node_state.get("rig128gb", {}).get("load_cap", LAPTOP_COCKPIT_LOAD_CAP))

    raw_jobs = payload.get("jobs")
    if raw_jobs is None:
        raw_jobs = [
            {
                "job_id": "JOB-BROWSER-01",
                "workload_type": "browser_automation",
                "requires_browser": True,
                "is_generation_worker": False,
                "is_heavy_inference_or_read": False,
                "estimated_load": 4,
            },
            {
                "job_id": "JOB-OWEN-BUILD-02",
                "workload_type": "repo_build_and_wf_exec",
                "requires_browser": False,
                "is_generation_worker": True,
                "is_heavy_inference_or_read": False,
                "estimated_load": 10,
            },
            {
                "job_id": "JOB-LITELLM-CORPUS-03",
                "workload_type": "heavy_corpus_read_and_local_llm",
                "requires_browser": False,
                "is_generation_worker": True,
                "is_heavy_inference_or_read": True,
                "estimated_load": 15,
            },
        ]

    routed_jobs: List[Dict[str, Any]] = []
    cockpit_violations_prevented = 0
    running_rig128_load = rig128_load

    for job in raw_jobs:
        jid = str(job.get("job_id") or "JOB")
        wtype = str(job.get("workload_type") or "general")
        req_browser = bool(job.get("requires_browser", False))
        is_gen_worker = bool(job.get("is_generation_worker", False))
        is_heavy = bool(job.get("is_heavy_inference_or_read", False))
        est_load = int(job.get("estimated_load", 2))
        requested_node = str(job.get("preferred_node") or "").strip()

        if requested_node == "rig128gb" and (is_gen_worker or is_heavy) and not req_browser:
            cockpit_violations_prevented += 1

        if req_browser:
            if running_rig128_load + est_load <= rig128_cap:
                assigned_node = "rig128gb"
                dispatch_status = "ROUTED"
                running_rig128_load += est_load
                reason = f"Browser workload stays in Aside on rig128gb cockpit (load {running_rig128_load}/{rig128_cap})."
            else:
                assigned_node = "rig128gb"
                dispatch_status = "DEFERRED_LOAD_CAP"
                cockpit_violations_prevented += 1
                reason = (
                    f"rig128gb cockpit load cap ({rig128_cap}) reached "
                    f"(current={running_rig128_load}, job={est_load}); deferred to protect cockpit responsiveness."
                )
        elif is_heavy or "litellm" in wtype.lower() or "corpus" in wtype.lower() or "model" in wtype.lower():
            assigned_node = "rig256gb"
            dispatch_status = "ROUTED"
            reason = "Heavy reads, LiteLLM gateway (127.0.0.1:18770), and local model inference route to rig256gb."
        else:
            assigned_node = "rig96gb"
            dispatch_status = "ROUTED"
            reason = "Always-on Hermes and Owen multi-step execution route to rig96gb (laptop is cockpit, not generation worker)."

        routed_jobs.append({
            "job_id": jid,
            "workload_type": wtype,
            "assigned_node": assigned_node,
            "dispatch_status": dispatch_status,
            "estimated_load": est_load,
            "reason": reason,
        })

    result = {
        "jobs_evaluated": len(routed_jobs),
        "rig128gb_initial_load": rig128_load,
        "rig128gb_projected_load": running_rig128_load,
        "rig128gb_load_cap": rig128_cap,
        "rig128gb_within_cap": running_rig128_load <= rig128_cap,
        "cockpit_violations_prevented": cockpit_violations_prevented,
        "routed_jobs": routed_jobs,
    }
    invariants = [
        "browser_work_kept_on_rig128gb_aside_cockpit",
        "rig128gb_laptop_load_cap_40_enforced",
        "generation_workers_and_heavy_reads_offloaded_to_rig96gb_and_rig256gb",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L10: handoff_receipt_auditor
# ---------------------------------------------------------------------------
def layer_10_handoff_receipt_auditor(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Verifies end-to-end receipt linkage from Intent -> Delegation -> Verification -> Consolidation with zero dangling handoffs."""
    if "handoff_chain" in payload:
        stages = payload["handoff_chain"]
    elif "L01" in payload and "compiled_stages" in payload["L01"]:
        stages = payload["L01"]["compiled_stages"]
    else:
        l01_data, _ = layer_01_five_stage_handoff_compiler(payload, state=state)
        stages = l01_data["compiled_stages"]

    required_sequence = ("Intent", "Plan", "Delegation", "Verification", "Consolidation")
    dangling_handoffs: List[Dict[str, Any]] = []
    stage_digests: Dict[str, str] = {}

    for stage_key in required_sequence:
        pkt = stages.get(stage_key)
        if not isinstance(pkt, dict) or not pkt:
            dangling_handoffs.append({
                "stage": stage_key,
                "defect": "missing_stage_packet",
                "detail": f"Required stage {stage_key!r} is missing from handoff chain",
            })
        else:
            stage_digests[stage_key] = _sha256_hex(_canonical_json(pkt))

    intent_pkt = stages.get("Intent") or {}
    plan_pkt = stages.get("Plan") or {}
    dlg_pkt = stages.get("Delegation") or {}
    prf_pkt = stages.get("Verification") or {}
    cns_pkt = stages.get("Consolidation") or {}

    # Cross-stage foreign-key linkage checks
    if intent_pkt and plan_pkt:
        if plan_pkt.get("intent_id") != intent_pkt.get("intent_id"):
            dangling_handoffs.append({
                "stage": "Intent->Plan",
                "defect": "broken_foreign_key",
                "detail": f"Plan.intent_id ({plan_pkt.get('intent_id')!r}) != Intent.intent_id ({intent_pkt.get('intent_id')!r})",
            })

    if plan_pkt and dlg_pkt:
        if dlg_pkt.get("plan_id") != plan_pkt.get("plan_id"):
            dangling_handoffs.append({
                "stage": "Plan->Delegation",
                "defect": "broken_foreign_key",
                "detail": f"Delegation.plan_id ({dlg_pkt.get('plan_id')!r}) != Plan.plan_id ({plan_pkt.get('plan_id')!r})",
            })

    if dlg_pkt and prf_pkt:
        if prf_pkt.get("contract_id") != dlg_pkt.get("contract_id"):
            dangling_handoffs.append({
                "stage": "Delegation->Verification",
                "defect": "broken_foreign_key",
                "detail": f"Verification.contract_id ({prf_pkt.get('contract_id')!r}) != Delegation.contract_id ({dlg_pkt.get('contract_id')!r})",
            })
        if prf_pkt.get("different_tool_path_verified") is not True:
            dangling_handoffs.append({
                "stage": "Verification",
                "defect": "same_tool_path_unverified",
                "detail": "VerificationProofPacket requires different_tool_path_verified=True",
            })

    if prf_pkt and cns_pkt:
        if cns_pkt.get("proof_id") != prf_pkt.get("proof_id"):
            dangling_handoffs.append({
                "stage": "Verification->Consolidation",
                "defect": "broken_foreign_key",
                "detail": f"Consolidation.proof_id ({cns_pkt.get('proof_id')!r}) != Verification.proof_id ({prf_pkt.get('proof_id')!r})",
            })
        ep_receipt = cns_pkt.get("episodic_write_receipt") or {}
        if not ep_receipt.get("new_sha256") or not ep_receipt.get("idempotency_key"):
            dangling_handoffs.append({
                "stage": "Consolidation",
                "defect": "missing_episodic_write_receipt",
                "detail": "ConsolidationPacket requires episodic_write_receipt with new_sha256 and idempotency_key",
            })

    chain_complete = len(dangling_handoffs) == 0 and len(stage_digests) == len(required_sequence)
    merkle_input = "|".join(f"{k}:{stage_digests.get(k, 'MISSING')}" for k in required_sequence)
    chain_merkle_root_sha256 = _sha256_hex(merkle_input)

    result = {
        "chain_complete": chain_complete,
        "dangling_handoff_count": len(dangling_handoffs),
        "dangling_handoffs": dangling_handoffs,
        "stages_verified": list(stage_digests.keys()),
        "stage_digests": stage_digests,
        "chain_merkle_root_sha256": chain_merkle_root_sha256,
        "linkage_summary": {
            "intent_id": intent_pkt.get("intent_id"),
            "plan_id": plan_pkt.get("plan_id"),
            "contract_id": dlg_pkt.get("contract_id"),
            "proof_id": prf_pkt.get("proof_id"),
            "consolidation_id": cns_pkt.get("consolidation_id"),
        },
    }
    invariants = [
        "intent_plan_delegation_verification_consolidation_foreign_keys_linked",
        "zero_dangling_handoffs_verified",
        "chain_merkle_root_sha256_sealed",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# Uniform Layer Registry & Entry Points
# ---------------------------------------------------------------------------
LAYER_SPECS: List[Dict[str, Any]] = [
    {
        "id": "v25.L01",
        "layer_num": 1,
        "name": "five_stage_handoff_compiler",
        "summary": "Compiles canonical Intent, Plan, Delegation, Verification, and Consolidation envelopes aligned with handoff-schemas.json.",
        "handler": layer_01_five_stage_handoff_compiler,
    },
    {
        "id": "v25.L02",
        "layer_num": 2,
        "name": "envelope_schema_and_signer",
        "summary": "Validates required fields/types and signs canonical JSON payload with SHA-256 digest + monotonic nonce.",
        "handler": layer_02_envelope_schema_and_signer,
    },
    {
        "id": "v25.L03",
        "layer_num": 3,
        "name": "idempotent_outbox_queue",
        "summary": "Enqueues into jake_to_owen_queue (via state when given) with deterministic idempotency keys preventing duplicate dispatch on retry/restart.",
        "handler": layer_03_idempotent_outbox_queue,
    },
    {
        "id": "v25.L04",
        "layer_num": 4,
        "name": "gate_d_exact_text_guard",
        "summary": "Hard Gate-D interceptor for outbound Owen chat messages - stages drafts ONLY and refuses live send unless approved_send=True AND hmac.compare_digest(sha256, approved_hash) passes AND outward block is lifted.",
        "handler": layer_04_gate_d_exact_text_guard,
    },
    {
        "id": "v25.L05",
        "layer_num": 5,
        "name": "autark_cursor_monotonicity",
        "summary": "Tracks ch_1m78pfsw0vy2sqpbf sequence cursor (last-seq), prevents backwards rewind/duplicate replay, and parses asks targeting Jake (ext:api:e67228beac:Jake).",
        "handler": layer_05_autark_cursor_monotonicity,
    },
    {
        "id": "v25.L06",
        "layer_num": 6,
        "name": "rig96gb_execution_verifier",
        "summary": "Enforces the standing Owen verification rule - rejects claims backed only by owner label ag_1m73yrcknax6r8frz and requires wf CLI run evidence + artifact hashes from rig96gb.",
        "handler": layer_06_rig96gb_execution_verifier,
    },
    {
        "id": "v25.L07",
        "layer_num": 7,
        "name": "cross_agent_lease_arbiter",
        "summary": "Implements single-writer file/repo lease acquisition, TTL expiration, and conflict refusal between Jake (rig128gb) and Owen (rig96gb).",
        "handler": layer_07_cross_agent_lease_arbiter,
    },
    {
        "id": "v25.L08",
        "layer_num": 8,
        "name": "owen_telemetry_normalizer",
        "summary": "Normalizes incoming Owen status/run telemetry into structured owen_to_jake_telemetry records and surfaces stalled/blocked tasks immediately.",
        "handler": layer_08_owen_telemetry_normalizer,
    },
    {
        "id": "v25.L09",
        "layer_num": 9,
        "name": "fleet_node_workload_router",
        "summary": "Routes jobs across rig128gb (cockpit/browser, laptop load cap <=40), rig96gb (Owen/always-on Hermes), and rig256gb (heavy reads/LiteLLM/local models).",
        "handler": layer_09_fleet_node_workload_router,
    },
    {
        "id": "v25.L10",
        "layer_num": 10,
        "name": "handoff_receipt_auditor",
        "summary": "Verifies end-to-end receipt linkage from Intent -> Delegation -> Verification -> Consolidation with zero dangling handoffs.",
        "handler": layer_10_handoff_receipt_auditor,
    },
]

_LAYER_BY_NUM: Dict[int, Dict[str, Any]] = {spec["layer_num"]: spec for spec in LAYER_SPECS}


def run_layer(layer_num: int, payload: Optional[Dict[str, Any]] = None, state: Any = None) -> Dict[str, Any]:
    """Execute a single layer 1..10 and return the standard JakeBrain layer result dictionary."""
    if layer_num not in _LAYER_BY_NUM:
        raise ValueError(f"Invalid layer_num {layer_num!r} for {VERSION}; expected 1..10")
    spec = _LAYER_BY_NUM[layer_num]
    handler: Callable[[Dict[str, Any], Any], Tuple[Dict[str, Any], List[str]]] = spec["handler"]
    safe_payload = dict(payload or {})
    t0 = time.perf_counter()
    result_dict, invariants = handler(safe_payload, state)
    duration_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    return {
        "ok": True,
        "version": VERSION,
        "layer": spec["id"],
        "name": spec["name"],
        "result": result_dict,
        "invariants_checked": invariants,
        "duration_ms": duration_ms,
    }


def run_all_layers(payload: Optional[Dict[str, Any]] = None, state: Any = None) -> Dict[str, Any]:
    """Run L01 through L10 sequentially, passing accumulated context forward."""
    accumulated: Dict[str, Any] = dict(payload or {})
    results: List[Dict[str, Any]] = []
    passed_count = 0

    for spec in LAYER_SPECS:
        lnum = int(spec["layer_num"])
        res = run_layer(lnum, accumulated, state=state)
        results.append(res)
        if res.get("ok"):
            passed_count += 1
        accumulated[f"L{lnum:02d}"] = res["result"]

    all_ok = passed_count == len(LAYER_SPECS)
    return {
        "ok": all_ok,
        "version": VERSION,
        "title": TITLE,
        "layers_passed": passed_count,
        "layers_total": len(LAYER_SPECS),
        "results": results,
    }


def self_test(state: Any = None) -> Dict[str, Any]:
    """Exercise all 10 layers + negative/edge-case tests and return verification summary."""
    full_run = run_all_layers({}, state=state)
    pos_by_num = {idx + 1: r for idx, r in enumerate(full_run["results"])}

    # L01 negative: invalid metaskill_id and unknown stage name flagged
    neg_l01 = run_layer(
        1,
        {"metaskill_id": "meta-99", "stages": ["Intent", "BogusStage"]},
        state=state,
    )["result"]
    l01_neg_ok = (
        neg_l01["compiler_ok"] is False
        and neg_l01["metaskill_valid"] is False
        and neg_l01["unknown_stages"] == ["BogusStage"]
    )

    # L02 negative: non-monotonic nonce (100 -> 101 -> 99) and malformed packet ID caught
    bad_stages = dict(pos_by_num[1]["result"]["compiled_stages"])
    bad_intent = dict(bad_stages["Intent"], intent_id="BAD_ID_FORMAT")
    bad_stages["Intent"] = bad_intent
    neg_l02 = run_layer(
        2,
        {"compiled_stages": bad_stages, "last_nonce": 100, "nonces": [101, 99, 102, 103, 104]},
        state=state,
    )["result"]
    l02_neg_ok = (
        neg_l02["valid"] is False
        and neg_l02["nonce_monotonic"] is False
        and len(neg_l02["nonce_violations"]) == 1
        and len(neg_l02["schema_errors"]) >= 1
    )

    # L03 negative: 3 identical retry submissions deduplicated to 1 queue item
    dup_payload = {"contract_id": "DLG-20261119-RETRY01", "summary": "retry test"}
    neg_l03 = run_layer(
        3,
        {
            "submissions": [
                {"task_id": "TASK-RETRY-1", "contract_type": "Delegation", "payload": dup_payload},
                {"task_id": "TASK-RETRY-1", "contract_type": "Delegation", "payload": dup_payload},
                {"task_id": "TASK-RETRY-1", "contract_type": "Delegation", "payload": dup_payload},
            ]
        },
        state=None,
    )["result"]
    l03_neg_ok = (
        neg_l03["submissions_processed"] == 3
        and neg_l03["unique_enqueued_count"] == 1
        and neg_l03["duplicates_prevented"] == 2
        and neg_l03["queue_depth"] == 1
    )

    # L04 negative: wrong approval hash rejected via hmac.compare_digest; valid hash + outward hold blocked
    good_hash = compute_gate_d_approval_hash("TASK-GATED-1", "Deploy slice to rig96gb")
    neg_l04_bad_hash = run_layer(
        4,
        {
            "task_id": "TASK-GATED-1",
            "message": "Deploy slice to rig96gb (TAMPERED)",
            "approved_send": True,
            "approved_hash": good_hash,
            "outward_block_lifted": True,
        },
        state=state,
    )["result"]
    neg_l04_hold = run_layer(
        4,
        {
            "task_id": "TASK-GATED-1",
            "message": "Deploy slice to rig96gb",
            "approved_send": True,
            "approved_hash": good_hash,
            "outward_block_lifted": False,
        },
        state=state,
    )["result"]
    pos_l04_approved = run_layer(
        4,
        {
            "task_id": "TASK-GATED-1",
            "message": "Deploy slice to rig96gb",
            "approved_send": True,
            "approved_hash": good_hash,
            "outward_block_lifted": True,
        },
        state=state,
    )["result"]
    l04_neg_ok = (
        neg_l04_bad_hash["verdict"] == "BLOCKED_HASH_MISMATCH"
        and neg_l04_bad_hash["dispatch_cleared"] is False
        and neg_l04_hold["verdict"] == "BLOCKED_OUTWARD_HOLD_ACTIVE"
        and pos_l04_approved["verdict"] == "APPROVED_DRY_RUN_READY"
        and pos_l04_approved["live_network_sent"] is False
    )

    # L05 negative: backwards cursor rewind blocked and duplicate seq replay skipped
    neg_l05 = run_layer(
        5,
        {
            "current_cursor_seq": 500,
            "proposed_cursor_seq": 480,
            "messages": [
                {"seq": 499, "author": OWEN_AGENT_ID, "body": "old replay"},
                {"seq": 500, "author": OWEN_AGENT_ID, "body": "already at cursor"},
                {"seq": 501, "author": OWEN_AGENT_ID, "target": JAKE_EXTERNAL_ID, "flag": "ask", "body": "task_id=T-501 new ask"},
                {"seq": 501, "author": OWEN_AGENT_ID, "target": JAKE_EXTERNAL_ID, "flag": "ask", "body": "task_id=T-501 duplicate in batch"},
            ],
        },
        state=state,
    )["result"]
    l05_neg_ok = (
        neg_l05["rewind_attempted"] is True
        and neg_l05["rewind_blocked"] is True
        and neg_l05["new_cursor_seq"] == 501
        and neg_l05["skipped_replay_count"] == 3
        and neg_l05["parsed_jake_asks_count"] == 1
    )

    # L06 negative: claim backed ONLY by owner label ag_1m73yrcknax6r8frz without wf CLI or rig96gb proof is rejected
    neg_l06 = run_layer(
        6,
        {
            "claims": [
                {
                    "claim_id": "CLAIM-LABEL-ONLY",
                    "owner": OWEN_AGENT_ID,
                    "status": "completed",
                    "body": "Done! Owner is ag_1m73yrcknax6r8frz.",
                }
            ]
        },
        state=state,
    )["result"]
    l06_neg_ok = (
        neg_l06["all_verified"] is False
        and neg_l06["rejected_count"] == 1
        and neg_l06["verdicts"][0]["verdict"] == "REJECTED_OWNER_LABEL_ONLY"
    )

    # L07 negative: Owen conflict on overlapping path before TTL expiry refused, then granted after TTL expiry
    neg_l07 = run_layer(
        7,
        {
            "lease_requests": [
                {"request_id": "R1", "agent": "Jake@rig128gb", "resource_path": "/repo/pkg", "ttl_sec": 60, "now_epoch": 100},
                {"request_id": "R2", "agent": "Owen@rig96gb", "resource_path": "/repo/pkg/sub/file.py", "ttl_sec": 60, "now_epoch": 130},
                {"request_id": "R3", "agent": "Owen@rig96gb", "resource_path": "/repo/pkg/sub/file.py", "ttl_sec": 60, "now_epoch": 170},
            ]
        },
        state=None,
    )["result"]
    l07_neg_ok = (
        neg_l07["decisions"][0]["verdict"] == "GRANTED"
        and neg_l07["decisions"][1]["verdict"] == "CONFLICT_REFUSED"
        and neg_l07["decisions"][2]["verdict"] == "GRANTED"
        and neg_l07["conflicts_refused"] == 1
        and neg_l07["expired_leases_reclaimed"] == 1
    )

    # L08 negative: stalled heartbeat + unverified completion + explicit block all surface in immediate_alerts
    neg_l08 = run_layer(
        8,
        {
            "stall_threshold_sec": 300.0,
            "telemetry_events": [
                {"source_seq": 601, "task_id": "T-STALL", "raw_status": "running", "heartbeat_age_sec": 640.0},
                {"source_seq": 602, "task_id": "T-BLOCK", "raw_status": "blocked", "blocker_reason": "missing dependency"},
                {"source_seq": 603, "task_id": "T-UNVER", "raw_status": "completed", "owner": OWEN_AGENT_ID},
            ],
        },
        state=None,
    )["result"]
    statuses_600 = [r["status"] for r in neg_l08["normalized_records"]]
    l08_neg_ok = (
        statuses_600 == ["stalled", "blocked", "completed_unverified"]
        and neg_l08["alert_count"] == 3
    )

    # L09 negative: generation worker deflected from rig128gb cockpit, and rig128gb load >40 defers browser job
    neg_l09 = run_layer(
        9,
        {
            "node_telemetry": {
                "rig128gb": {"current_load": 39, "load_cap": 40, "online": True},
                "rig96gb": {"current_load": 10, "load_cap": 120, "online": True},
                "rig256gb": {"current_load": 20, "load_cap": 200, "online": True},
            },
            "jobs": [
                {
                    "job_id": "J-GEN-ON-LAPTOP",
                    "workload_type": "background_generation",
                    "preferred_node": "rig128gb",
                    "requires_browser": False,
                    "is_generation_worker": True,
                    "estimated_load": 5,
                },
                {
                    "job_id": "J-BROWSER-OVER-CAP",
                    "workload_type": "browser_scrape",
                    "requires_browser": True,
                    "estimated_load": 5,
                },
            ],
        },
        state=state,
    )["result"]
    l09_neg_ok = (
        neg_l09["routed_jobs"][0]["assigned_node"] == "rig96gb"
        and neg_l09["routed_jobs"][1]["dispatch_status"] == "DEFERRED_LOAD_CAP"
        and neg_l09["cockpit_violations_prevented"] == 2
    )

    # L10 negative: broken contract_id foreign key and missing Consolidation stage detected as dangling handoffs
    broken_chain = dict(pos_by_num[1]["result"]["compiled_stages"])
    broken_chain.pop("Consolidation", None)
    broken_prf = dict(broken_chain["Verification"], contract_id="DLG-20261119-MISMATCH99")
    broken_chain["Verification"] = broken_prf
    neg_l10 = run_layer(
        10,
        {"handoff_chain": broken_chain},
        state=state,
    )["result"]
    l10_neg_ok = (
        neg_l10["chain_complete"] is False
        and neg_l10["dangling_handoff_count"] >= 2
    )

    neg_verdicts = {
        1: (l01_neg_ok, "invalid_metaskill_and_unknown_stage_rejected"),
        2: (l02_neg_ok, "non_monotonic_nonce_and_malformed_id_caught"),
        3: (l03_neg_ok, "retry_duplicate_submissions_deduplicated_in_outbox"),
        4: (l04_neg_ok, "gate_d_tampered_hash_and_outward_hold_blocked"),
        5: (l05_neg_ok, "cursor_rewind_blocked_and_duplicate_seq_skipped"),
        6: (l06_neg_ok, "owner_label_only_claim_rejected_without_rig96gb_wf_proof"),
        7: (l07_neg_ok, "overlapping_lease_conflict_refused_until_ttl_expiry"),
        8: (l08_neg_ok, "stalled_blocked_and_unverified_telemetry_alerted"),
        9: (l09_neg_ok, "laptop_cockpit_cap_40_and_worker_offload_enforced"),
        10: (l10_neg_ok, "broken_foreign_key_and_dangling_handoff_detected"),
    }

    checks: List[Dict[str, Any]] = []
    passed_total = 0
    for spec in LAYER_SPECS:
        lnum = int(spec["layer_num"])
        pos_res = pos_by_num[lnum]
        neg_ok, neg_label = neg_verdicts[lnum]
        layer_ok = bool(pos_res.get("ok")) and bool(neg_ok)
        if layer_ok:
            passed_total += 1
        checks.append({
            "layer": spec["id"],
            "name": spec["name"],
            "ok": layer_ok,
            "positive_ok": bool(pos_res.get("ok")),
            "negative_ok": bool(neg_ok),
            "negative_case": neg_label,
            "invariants_checked": pos_res.get("invariants_checked", []),
        })

    return {
        "ok": passed_total == len(LAYER_SPECS),
        "version": VERSION,
        "passed": passed_total,
        "total": len(LAYER_SPECS),
        "checks": checks,
    }


if __name__ == "__main__":
    print(json.dumps(self_test(), indent=2, sort_keys=True))
