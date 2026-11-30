#!/usr/bin/env python3
"""Comprehensive verification suite for JakeBrain v25 (Bidirectional Jake <-> Owen Execution Fabric)."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

_THIS_DIR = Path(__file__).resolve().parent
_RUNTIME_DIR = _THIS_DIR.parent.parent / "runtime"
for _p in (_THIS_DIR, _RUNTIME_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import engine as v25_engine  # noqa: E402
from state_engine import JakeBrainState  # noqa: E402


class TestJakeBrainV25(unittest.TestCase):
    """Tests uniform contract and all 10 layers (v25.L01..v25.L10), including SQLite state integration."""

    def test_00_uniform_contract_constants_and_manifest(self) -> None:
        self.assertEqual(v25_engine.VERSION, "v25")
        self.assertIsInstance(v25_engine.TITLE, str)
        self.assertEqual(len(v25_engine.LAYER_SPECS), 10)

        manifest_path = _THIS_DIR / "manifest.json"
        self.assertTrue(manifest_path.is_file())
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], "v25")
        self.assertEqual(manifest["layer_count"], 10)
        self.assertEqual(len(manifest["layers"]), 10)

        for idx, spec in enumerate(v25_engine.LAYER_SPECS, start=1):
            self.assertEqual(spec["id"], f"v25.L{idx:02d}")
            self.assertEqual(spec["layer_num"], idx)
            self.assertTrue(callable(spec["handler"]))
            self.assertEqual(manifest["layers"][idx - 1]["id"], spec["id"])
            self.assertEqual(manifest["layers"][idx - 1]["name"], spec["name"])

    def test_01_l01_five_stage_handoff_compiler(self) -> None:
        res = v25_engine.run_layer(1, {})
        self.assertTrue(res["ok"])
        self.assertEqual(res["layer"], "v25.L01")
        out = res["result"]
        self.assertTrue(out["compiler_ok"])
        stages = out["compiled_stages"]
        self.assertEqual(set(stages.keys()), {"Intent", "Plan", "Delegation", "Verification", "Consolidation"})
        self.assertEqual(stages["Intent"]["checkpoint_id"], "CKPT-S1-012")
        self.assertEqual(stages["Plan"]["checkpoint_id"], "CKPT-S2-024")
        self.assertEqual(stages["Delegation"]["checkpoint_id"], "CKPT-S3-036")
        self.assertEqual(stages["Verification"]["checkpoint_id"], "CKPT-S5-065")
        self.assertEqual(stages["Consolidation"]["checkpoint_id"], "CKPT-S7-086")

    def test_02_l02_envelope_schema_and_signer(self) -> None:
        out = v25_engine.run_layer(2, {"last_nonce": 500})["result"]
        self.assertTrue(out["valid"])
        self.assertTrue(out["nonce_monotonic"])
        self.assertEqual(out["envelope_count"], 5)
        self.assertEqual(out["final_nonce"], 505)
        for env in out["signed_envelopes"]:
            self.assertEqual(len(env["hmac_sha256"]), 64)
            self.assertEqual(len(env["payload_sha256"]), 64)

        # Non-monotonic nonce violation
        bad = v25_engine.run_layer(2, {"last_nonce": 500, "nonces": [501, 501, 502, 503, 504]})["result"]
        self.assertFalse(bad["valid"])
        self.assertFalse(bad["nonce_monotonic"])
        self.assertEqual(len(bad["nonce_violations"]), 1)

    def test_03_l03_idempotent_outbox_queue_with_sqlite_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            st = JakeBrainState(data_dir=tmpdir)
            try:
                payload = {
                    "submissions": [
                        {"task_id": "T-IDEM-01", "contract_type": "Delegation", "payload": {"step": 1}},
                        {"task_id": "T-IDEM-01", "contract_type": "Delegation", "payload": {"step": 1}},
                        {"task_id": "T-IDEM-02", "contract_type": "Verification", "payload": {"step": 2}},
                    ]
                }
                out = v25_engine.run_layer(3, payload, state=st)["result"]
                self.assertTrue(out["state_backed"])
                self.assertEqual(out["submissions_processed"], 3)
                self.assertEqual(out["unique_enqueued_count"], 2)
                self.assertEqual(out["duplicates_prevented"], 1)
                self.assertEqual(len(st.list_jake_to_owen()), 2)

                # Second call simulating daemon restart should deduplicate both existing items
                out_restart = v25_engine.run_layer(3, payload, state=st)["result"]
                self.assertEqual(out_restart["unique_enqueued_count"], 0)
                self.assertEqual(out_restart["duplicates_prevented"], 3)
                self.assertEqual(len(st.list_jake_to_owen()), 2)
            finally:
                st.close()

    def test_04_l04_gate_d_exact_text_guard(self) -> None:
        tid = "TASK-GATED-99"
        msg = "Execute wf runs list on rig96gb"
        valid_token = v25_engine.compute_gate_d_approval_hash(tid, msg)

        held = v25_engine.run_layer(4, {"task_id": tid, "message": msg, "approved_send": False})["result"]
        self.assertEqual(held["verdict"], "HELD_STAGED_DRAFT")
        self.assertFalse(held["dispatch_cleared"])
        self.assertFalse(held["live_network_sent"])

        mismatch = v25_engine.run_layer(
            4,
            {"task_id": tid, "message": msg + " altered", "approved_send": True, "approved_hash": valid_token},
        )["result"]
        self.assertEqual(mismatch["verdict"], "BLOCKED_HASH_MISMATCH")
        self.assertFalse(mismatch["dispatch_cleared"])

        approved = v25_engine.run_layer(
            4,
            {"task_id": tid, "message": msg, "approved_send": True, "approved_hash": valid_token, "outward_block_lifted": True},
        )["result"]
        self.assertEqual(approved["verdict"], "APPROVED_DRY_RUN_READY")
        self.assertTrue(approved["dispatch_cleared"])
        self.assertFalse(approved["live_network_sent"])
        self.assertFalse(approved["secret_token_file_read"])

    def test_05_l05_autark_cursor_monotonicity(self) -> None:
        out = v25_engine.run_layer(5, {"current_cursor_seq": 410})["result"]
        self.assertTrue(out["chat_id_valid"])
        self.assertTrue(out["cursor_monotonic"])
        self.assertEqual(out["previous_cursor_seq"], 410)
        self.assertEqual(out["new_cursor_seq"], 413)
        self.assertEqual(out["skipped_replay_seqs"], [409, 410])
        self.assertEqual(out["parsed_jake_asks_count"], 2)

    def test_06_l06_rig96gb_execution_verifier(self) -> None:
        valid = v25_engine.run_layer(6, {})["result"]
        self.assertTrue(valid["all_verified"])
        self.assertEqual(valid["verified_count"], 1)

        label_only = v25_engine.run_layer(
            6,
            {
                "claims": [
                    {
                        "claim_id": "C-BAD",
                        "owner": "ag_1m73yrcknax6r8frz",
                        "body": "Task finished by ag_1m73yrcknax6r8frz",
                    }
                ]
            },
        )["result"]
        self.assertFalse(label_only["all_verified"])
        self.assertEqual(label_only["verdicts"][0]["verdict"], "REJECTED_OWNER_LABEL_ONLY")

    def test_07_l07_cross_agent_lease_arbiter(self) -> None:
        out = v25_engine.run_layer(
            7,
            {
                "lease_requests": [
                    {"request_id": "L1", "agent": "Jake@rig128gb", "resource_path": "/repo/shared", "ttl_sec": 30, "now_epoch": 1000},
                    {"request_id": "L2", "agent": "Owen@rig96gb", "resource_path": "/repo/shared/file.py", "ttl_sec": 30, "now_epoch": 1015},
                    {"request_id": "L3", "agent": "Owen@rig96gb", "resource_path": "/repo/shared/file.py", "ttl_sec": 30, "now_epoch": 1035},
                ]
            },
        )["result"]
        self.assertEqual(out["decisions"][0]["verdict"], "GRANTED")
        self.assertEqual(out["decisions"][1]["verdict"], "CONFLICT_REFUSED")
        self.assertEqual(out["decisions"][2]["verdict"], "GRANTED")
        self.assertEqual(out["conflicts_refused"], 1)
        self.assertEqual(out["expired_leases_reclaimed"], 1)

    def test_08_l08_owen_telemetry_normalizer(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            st = JakeBrainState(data_dir=tmpdir)
            try:
                out = v25_engine.run_layer(
                    8,
                    {
                        "stall_threshold_sec": 180.0,
                        "telemetry_events": [
                            {"source_seq": 701, "task_id": "T-1", "raw_status": "running", "heartbeat_age_sec": 240.0},
                            {"source_seq": 702, "task_id": "T-2", "raw_status": "blocked", "blocker_reason": "auth error"},
                        ],
                    },
                    state=st,
                )["result"]
                self.assertEqual(out["events_processed"], 2)
                self.assertEqual(out["alert_count"], 2)
                self.assertEqual(len(st.list_owen_telemetry()), 2)
            finally:
                st.close()

    def test_09_l09_fleet_node_workload_router(self) -> None:
        out = v25_engine.run_layer(9, {})["result"]
        self.assertTrue(out["rig128gb_within_cap"])
        by_id = {j["job_id"]: j for j in out["routed_jobs"]}
        self.assertEqual(by_id["JOB-BROWSER-01"]["assigned_node"], "rig128gb")
        self.assertEqual(by_id["JOB-OWEN-BUILD-02"]["assigned_node"], "rig96gb")
        self.assertEqual(by_id["JOB-LITELLM-CORPUS-03"]["assigned_node"], "rig256gb")

    def test_10_l10_handoff_receipt_auditor(self) -> None:
        good = v25_engine.run_layer(10, {})["result"]
        self.assertTrue(good["chain_complete"])
        self.assertEqual(good["dangling_handoff_count"], 0)
        self.assertEqual(len(good["chain_merkle_root_sha256"]), 64)

        bad = v25_engine.run_layer(10, {"handoff_chain": {"Intent": {"intent_id": "INT-1"}}})["result"]
        self.assertFalse(bad["chain_complete"])
        self.assertGreaterEqual(bad["dangling_handoff_count"], 4)

    def test_11_run_all_layers_and_self_test(self) -> None:
        all_res = v25_engine.run_all_layers({})
        self.assertTrue(all_res["ok"])
        self.assertEqual(all_res["version"], "v25")
        self.assertEqual(all_res["layers_passed"], 10)
        self.assertEqual(all_res["layers_total"], 10)
        self.assertEqual(len(all_res["results"]), 10)

        st = v25_engine.self_test()
        self.assertTrue(st["ok"])
        self.assertEqual(st["version"], "v25")
        self.assertEqual(st["passed"], 10)
        self.assertEqual(st["total"], 10)
        self.assertEqual(len(st["checks"]), 10)


if __name__ == "__main__":
    unittest.main(verbosity=2)
