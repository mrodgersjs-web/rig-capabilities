#!/usr/bin/env python3
"""Comprehensive verification suite for JakeBrain v24 (Autonomous DAG, Economics & Simulation)."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

import engine as v24_engine  # noqa: E402


class TestJakeBrainV24(unittest.TestCase):
    """Tests uniform contract and all 10 layers (v24.L01..v24.L10)."""

    def test_00_uniform_contract_constants_and_manifest(self) -> None:
        self.assertEqual(v24_engine.VERSION, "v24")
        self.assertIsInstance(v24_engine.TITLE, str)
        self.assertEqual(len(v24_engine.LAYER_SPECS), 10)

        manifest_path = _THIS_DIR / "manifest.json"
        self.assertTrue(manifest_path.is_file())
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], "v24")
        self.assertEqual(manifest["layer_count"], 10)
        self.assertEqual(len(manifest["layers"]), 10)

        for idx, spec in enumerate(v24_engine.LAYER_SPECS, start=1):
            self.assertEqual(spec["id"], f"v24.L{idx:02d}")
            self.assertEqual(spec["layer_num"], idx)
            self.assertTrue(callable(spec["handler"]))
            self.assertEqual(manifest["layers"][idx - 1]["id"], spec["id"])
            self.assertEqual(manifest["layers"][idx - 1]["name"], spec["name"])

    def test_01_l01_dag_topological_decomposer(self) -> None:
        res = v24_engine.run_layer(1, {})
        self.assertTrue(res["ok"])
        self.assertEqual(res["layer"], "v24.L01")
        out = res["result"]
        self.assertTrue(out["dag_valid"])
        self.assertFalse(out["cycle_detected"])
        self.assertEqual(out["node_count"], 6)
        self.assertEqual(out["topological_order"][0], "N01_intent_ingest")
        self.assertEqual(out["topological_order"][-1], "N06_seal_consolidation")

        # Cycle + missing dependency detection
        cyc = v24_engine.run_layer(
            1,
            {
                "nodes": [
                    {"node_id": "X", "depends_on": ["Y"]},
                    {"node_id": "Y", "depends_on": ["X"]},
                    {"node_id": "Z", "depends_on": ["MISSING_NODE"]},
                ]
            },
        )["result"]
        self.assertFalse(cyc["dag_valid"])
        self.assertTrue(cyc["cycle_detected"])
        self.assertEqual(cyc["cycle_nodes"], ["X", "Y"])
        self.assertEqual(cyc["missing_dependencies"][0]["missing_dependency"], "MISSING_NODE")

    def test_02_l02_critical_path_wave_scheduler(self) -> None:
        res = v24_engine.run_layer(2, {})["result"]
        self.assertTrue(res["schedulable"])
        # Default DAG: N01(2.0) -> N02(3.5) -> max(N03=8.0, N04=6.5) -> N05(4.0) -> N06(2.5) = 20.0
        self.assertAlmostEqual(res["makespan_min"], 20.0, places=3)
        self.assertIn("N03_slice_alpha", res["critical_path"])
        self.assertNotIn("N04_slice_beta", res["critical_path"])
        self.assertAlmostEqual(res["schedule"]["N04_slice_beta"]["slack"], 1.5, places=3)

        # Fake serial wait detection
        fake = v24_engine.run_layer(
            2,
            {
                "nodes": [
                    {"node_id": "A", "depends_on": [], "duration_min": 2.0, "outputs": ["rep_a"], "consumes": []},
                    {"node_id": "B", "depends_on": ["A"], "duration_min": 4.0, "outputs": ["rep_b"], "consumes": ["other_input"]},
                ]
            },
        )["result"]
        self.assertEqual(fake["fake_serial_wait_count"], 1)
        self.assertEqual(fake["fake_serial_waits"][0]["from_node"], "A")
        self.assertEqual(fake["fake_serial_waits"][0]["to_node"], "B")

    def test_03_l03_disjoint_write_scope_guard(self) -> None:
        clean = v24_engine.run_layer(3, {})["result"]
        self.assertTrue(clean["disjoint_proven"])
        self.assertEqual(clean["collision_count"], 0)

        overlap = v24_engine.run_layer(
            3,
            {
                "workers": [
                    {"worker_id": "slice_1", "write_scope": ["/Users/rig128gb/repo/src/**"]},
                    {"worker_id": "slice_2", "write_scope": ["/Users/rig128gb/repo/src/core/engine.py"]},
                ]
            },
        )["result"]
        self.assertFalse(overlap["disjoint_proven"])
        self.assertEqual(overlap["collision_count"], 1)
        self.assertEqual(overlap["collisions"][0]["worker_a"], "slice_1")
        self.assertEqual(overlap["collisions"][0]["worker_b"], "slice_2")

    def test_04_l04_model_pool_failover_planner(self) -> None:
        out = v24_engine.run_layer(
            4,
            {
                "worker_ids": ["w1", "w2", "w3"],
                "model_pools": [
                    {"pool_id": "p1", "model_pin": "m1", "status": "throttled_429", "max_seats": 2, "active_seats": 0, "latency_ms": 100},
                    {"pool_id": "p2", "model_pin": "m2", "status": "healthy", "max_seats": 2, "active_seats": 0, "latency_ms": 200},
                    {"pool_id": "p3", "model_pin": "m3", "status": "healthy", "max_seats": 2, "active_seats": 0, "latency_ms": 300},
                ],
            },
        )["result"]
        self.assertTrue(out["all_assigned"])
        self.assertEqual(out["distinct_pools_assigned"], 2)
        self.assertEqual(len(out["excluded_pools"]), 1)
        for a in out["assignments"]:
            self.assertNotEqual(a["primary_model_pin"], "m1")
            self.assertTrue(a["silent_downgrade_blocked"])
            self.assertEqual(a["failover_on_429_410_quota"][-1], "BLOCKED")

    def test_05_l05_roi_and_spend_governor(self) -> None:
        approve = v24_engine.run_layer(
            5,
            {"estimated_spend_usd": 45.0, "estimated_hours": 1.0, "expected_value_usd": 1200.0, "move_quality_score": 8.0},
        )["result"]
        self.assertEqual(approve["decision"], "APPROVE")

        escalate = v24_engine.run_layer(
            5,
            {"estimated_spend_usd": 305.0, "estimated_hours": 1.0, "expected_value_usd": 5000.0, "move_quality_score": 9.0},
        )["result"]
        self.assertEqual(escalate["decision"], "ESCALATE_MIKE")
        self.assertTrue(escalate["exceeds_jake_ceo_floor"])

        kill = v24_engine.run_layer(
            5,
            {"estimated_spend_usd": 80.0, "estimated_hours": 2.0, "expected_value_usd": 50.0, "move_quality_score": 3.0},
        )["result"]
        self.assertEqual(kill["decision"], "KILL")

    def test_06_l06_capacity_load_pushback(self) -> None:
        nom = v24_engine.run_layer(6, {"active_goals": 5, "pending_packets": 5, "active_crons": 5})["result"]
        self.assertEqual(nom["load_band"], "nominal")
        self.assertFalse(nom["pushback_required"])

        high = v24_engine.run_layer(6, {"active_goals": 12, "pending_packets": 10, "active_crons": 8})["result"]
        self.assertEqual(high["load_band"], "high")
        self.assertTrue(high["pushback_required"])
        self.assertTrue(high["new_intake_allowed"])

        over = v24_engine.run_layer(6, {"active_goals": 18, "pending_packets": 14, "active_crons": 12})["result"]
        self.assertEqual(over["load_band"], "over")
        self.assertTrue(over["pushback_required"])
        self.assertFalse(over["new_intake_allowed"])

    def test_07_l07_blast_radius_reversibility(self) -> None:
        inward = v24_engine.run_layer(7, {"is_outward": False, "affected_paths": ["/tmp/a.py"]})["result"]
        self.assertEqual(inward["door_type"], "TYPE_2_REVERSIBLE")
        self.assertFalse(inward["gate_d_required"])

        outward = v24_engine.run_layer(
            7,
            {"is_outward": True, "deletes_data": True, "touches_db": True, "affected_paths": ["/data/prod.db"]},
        )["result"]
        self.assertEqual(outward["door_type"], "TYPE_1_IRREVERSIBLE")
        self.assertEqual(outward["reversibility_tier"], "IRREVERSIBLE_GATED")
        self.assertTrue(outward["gate_d_required"])
        self.assertGreaterEqual(len(outward["backup_steps"]), 3)
        self.assertGreaterEqual(len(outward["rollback_steps"]), 2)

    def test_08_l08_seeded_scenario_simulator(self) -> None:
        s1 = v24_engine.run_layer(8, {"seed": 20261119, "trials": 500})["result"]
        s2 = v24_engine.run_layer(8, {"seed": 20261119, "trials": 500})["result"]
        self.assertEqual(s1["latency_min"], s2["latency_min"])
        self.assertEqual(s1["cost_usd"], s2["cost_usd"])
        self.assertEqual(s1["trials"], 500)
        self.assertLessEqual(s1["latency_min"]["p10"], s1["latency_min"]["p50"])
        self.assertLessEqual(s1["latency_min"]["p50"], s1["latency_min"]["p90"])
        self.assertLessEqual(s1["cost_usd"]["p10"], s1["cost_usd"]["p50"])
        self.assertLessEqual(s1["cost_usd"]["p50"], s1["cost_usd"]["p90"])

    def test_09_l09_retry_and_budget_breaker(self) -> None:
        ok_b = v24_engine.run_layer(9, {"turns_elapsed": 3, "max_turns": 20, "consecutive_retries": 0, "max_retries": 3})["result"]
        self.assertEqual(ok_b["breaker_state"], "CLOSED_HEALTHY")
        self.assertTrue(ok_b["continue_allowed"])

        half_b = v24_engine.run_layer(9, {"turns_elapsed": 5, "max_turns": 20, "consecutive_retries": 2, "max_retries": 3})["result"]
        self.assertEqual(half_b["breaker_state"], "HALF_OPEN_UNSTICK")
        self.assertEqual(half_b["action"], "SWITCH_STRATEGY_UNSTICK")

        trip_b = v24_engine.run_layer(9, {"turns_elapsed": 5, "max_turns": 20, "consecutive_retries": 3, "max_retries": 3})["result"]
        self.assertEqual(trip_b["breaker_state"], "OPEN_TRIPPED")
        self.assertEqual(trip_b["action"], "HALT_RUNAWAY_KILL_SWITCH")
        self.assertFalse(trip_b["continue_allowed"])

    def test_10_l10_done_test_contract_sealer(self) -> None:
        sealed = v24_engine.run_layer(10, {})["result"]
        self.assertTrue(sealed["contract_valid"])
        self.assertTrue(sealed["sealed"])
        self.assertEqual(len(sealed["contract_sha256"]), 64)

        unsealed = v24_engine.run_layer(
            10,
            {
                "milestones": [
                    {"node_id": "M1", "done_test_cmd": "none", "expected_exit_code": 0},
                    {"node_id": "M2", "done_test_cmd": "python3 -m unittest", "expected_exit_code": 2},
                ]
            },
        )["result"]
        self.assertFalse(unsealed["contract_valid"])
        self.assertEqual(unsealed["invalid_milestone_count"], 2)

    def test_11_run_all_layers_and_self_test(self) -> None:
        all_res = v24_engine.run_all_layers({})
        self.assertTrue(all_res["ok"])
        self.assertEqual(all_res["version"], "v24")
        self.assertEqual(all_res["layers_passed"], 10)
        self.assertEqual(all_res["layers_total"], 10)
        self.assertEqual(len(all_res["results"]), 10)

        st = v24_engine.self_test()
        self.assertTrue(st["ok"])
        self.assertEqual(st["version"], "v24")
        self.assertEqual(st["passed"], 10)
        self.assertEqual(st["total"], 10)
        self.assertEqual(len(st["checks"]), 10)


if __name__ == "__main__":
    unittest.main(verbosity=2)
