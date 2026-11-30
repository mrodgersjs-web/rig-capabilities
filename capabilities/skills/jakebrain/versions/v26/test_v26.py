#!/usr/bin/env python3
"""Comprehensive verification suite for JakeBrain v26 (Self-Healing, Chaos Resilience & Autonomic Recovery Core)."""
from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

_THIS_DIR = Path(__file__).resolve().parent
_RUNTIME_DIR = _THIS_DIR.parent.parent / "runtime"
for _p in (_THIS_DIR, _RUNTIME_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import engine as v26_engine  # noqa: E402
from state_engine import JakeBrainState  # noqa: E402


class TestJakeBrainV26(unittest.TestCase):
    """Tests uniform contract, all 10 layers (v26.L01..v26.L10), edge cases, and SQLite state integration."""

    def test_00_uniform_contract_constants_manifest_and_spec(self) -> None:
        self.assertEqual(v26_engine.VERSION, "v26")
        self.assertEqual(v26_engine.TITLE, "Self-Healing, Chaos Resilience & Autonomic Recovery Core")
        self.assertEqual(len(v26_engine.LAYER_SPECS), 10)

        manifest_path = _THIS_DIR / "manifest.json"
        self.assertTrue(manifest_path.is_file())
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], "v26")
        self.assertEqual(manifest["title"], v26_engine.TITLE)
        self.assertEqual(manifest["layer_count"], 10)
        self.assertEqual(len(manifest["layers"]), 10)

        spec_path = _THIS_DIR / "SPEC.md"
        self.assertTrue(spec_path.is_file())
        spec_text = spec_path.read_text(encoding="utf-8")
        self.assertNotIn("TODO", spec_text)
        self.assertNotIn("TBD", spec_text)

        for idx, spec in enumerate(v26_engine.LAYER_SPECS, start=1):
            self.assertEqual(spec["id"], f"v26.L{idx:02d}")
            self.assertEqual(spec["layer_num"], idx)
            self.assertTrue(callable(spec["handler"]))
            self.assertEqual(manifest["layers"][idx - 1]["id"], spec["id"])
            self.assertEqual(manifest["layers"][idx - 1]["name"], spec["name"])
            self.assertIn(spec["id"], spec_text)
            self.assertIn(spec["name"], spec_text)

    def test_01_l01_rigrescue_signature_classifier_all_10_classes(self) -> None:
        samples = [
            ("HTTP_429_RATE_LIMIT", "HTTP 429 Too Many Requests: rate limit exceeded", True),
            ("HTTP_402_BILLING", "HTTP 402 Payment Required: insufficient_quota", False),
            ("HTTP_410_MODEL_EOL", "HTTP 410 Gone: model deprecated and retired", False),
            ("HTTP_502_UPSTREAM", "502 Bad Gateway from upstream proxy", True),
            ("ECONNREFUSED", "ConnectionRefusedError: [Errno 61] Connection refused", True),
            ("SQLITE_LOCKED", "sqlite3.OperationalError: database is locked", True),
            ("STALE_LEASE", "STALE_LEASE: lock holder dead after TTL", True),
            ("OOM_MEMORY_STARVATION", "Out of memory: oom-killer killed process 9122", False),
            ("SYNTAX_OR_IMPORT", "ModuleNotFoundError: No module named 'missing_pkg'", False),
            ("TIMEOUT", "ReadTimeout: operation timed out after 30s", True),
        ]
        res = v26_engine.run_layer(1, {"logs": [s[1] for s in samples]})
        self.assertTrue(res["ok"])
        self.assertEqual(res["layer"], "v26.L01")
        out = res["result"]
        self.assertTrue(out["draft_only"])
        self.assertEqual(out["logs_inspected"], 10)
        self.assertEqual(out["matched_count"], 10)

        for idx, (expected_cls, _, expected_retryable) in enumerate(samples):
            item = out["classifications"][idx]
            self.assertEqual(item["failure_class"], expected_cls)
            self.assertEqual(item["retryable"], expected_retryable)
            self.assertFalse(item["playbook"]["auto_execute"])
            self.assertTrue(item["playbook"]["never_blind_restart"])

        # Unmatched / empty log handling
        unk = v26_engine.run_layer(1, {"logs": ["", "normal startup completed"]})["result"]
        self.assertEqual(unk["classifications"][0]["failure_class"], "NO_MATCH")
        self.assertEqual(unk["classifications"][1]["failure_class"], "UNKNOWN_FAILURE")

    def test_02_l02_decoupled_circuit_breaker_and_state_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            st = JakeBrainState(data_dir=tmpdir)
            try:
                res = v26_engine.run_layer(
                    2,
                    {
                        "failure_threshold": 2,
                        "cooldown_sec": 30.0,
                        "events": [
                            {"domain": "external_rpc", "target": "external_rpc:autark", "outcome": "failure", "ts_epoch": 100.0, "error": "502"},
                            {"domain": "external_rpc", "target": "external_rpc:autark", "outcome": "failure", "ts_epoch": 101.0, "error": "502"},
                            {"domain": "external_rpc", "target": "external_rpc:autark", "outcome": "probe", "ts_epoch": 110.0},
                            {"domain": "local_core", "target": "local_core:sqlite_wal", "outcome": "success", "ts_epoch": 115.0},
                            {"domain": "external_rpc", "target": "external_rpc:autark", "outcome": "success", "ts_epoch": 135.0},
                        ],
                    },
                    state=st,
                )
                self.assertTrue(res["ok"])
                out = res["result"]
                self.assertTrue(out["domains_isolated"])
                self.assertTrue(out["local_core_healthy"])
                self.assertEqual(out["local_core_trip_count"], 0)
                self.assertEqual(out["external_rpc_trip_count"], 1)
                self.assertEqual(out["short_circuited_count"], 1)
                self.assertEqual(out["breakers"]["external_rpc:autark"]["state"], "CLOSED")

                # Verify persisted to SQLite circuit_breakers table
                saved = st.get_circuit_breaker("external_rpc:autark")
                self.assertIsNotNone(saved)
                self.assertEqual(saved["state"], "CLOSED")
            finally:
                st.close()

        # HALF_OPEN failure trips back to OPEN
        re_trip = v26_engine.run_layer(
            2,
            {
                "failure_threshold": 1,
                "cooldown_sec": 10.0,
                "events": [
                    {"domain": "external_rpc", "target": "external_rpc:jev", "outcome": "failure", "ts_epoch": 10.0},
                    {"domain": "external_rpc", "target": "external_rpc:jev", "outcome": "failure", "ts_epoch": 25.0},
                ],
            },
        )["result"]
        self.assertEqual(re_trip["breakers"]["external_rpc:jev"]["state"], "OPEN")
        self.assertEqual(re_trip["breakers"]["external_rpc:jev"]["trip_count"], 2)
        self.assertTrue(re_trip["local_core_healthy"])

    def test_03_l03_decorrelated_jitter_backoff(self) -> None:
        p = {
            "seed": 12345,
            "base_delay_sec": 1.0,
            "max_delay_sec": 8.0,
            "retry_budget_sec": 20.0,
            "max_attempts": 10,
            "failure_class": "HTTP_429_RATE_LIMIT",
        }
        r1 = v26_engine.run_layer(3, p)["result"]
        r2 = v26_engine.run_layer(3, p)["result"]
        self.assertEqual(r1["schedule"], r2["schedule"])
        self.assertTrue(r1["should_retry"])
        self.assertLessEqual(r1["total_scheduled_sec"], 20.0)
        for step in r1["schedule"]:
            self.assertGreaterEqual(step["delay_sec"], 1.0)
            self.assertLessEqual(step["delay_sec"], 8.0)

        # Permanent failure returns empty schedule
        perm = v26_engine.run_layer(3, {"failure_class": "HTTP_402_BILLING"})["result"]
        self.assertFalse(perm["should_retry"])
        self.assertEqual(perm["attempts_scheduled"], 0)

        # Invalid bounds fail cleanly
        bad = v26_engine.run_layer(3, {"base_delay_sec": 10.0, "max_delay_sec": 2.0})
        self.assertFalse(bad["ok"])

    def test_04_l04_dlq_poison_pill_triage_with_sqlite_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            st = JakeBrainState(data_dir=tmpdir)
            try:
                st.enqueue_dlq("jake_to_owen_queue", "ITEM-OK", {"step": 1}, "HTTP 429 rate limit", retry_count=1)
                st.enqueue_dlq("jake_to_owen_queue", "ITEM-POISON-RETRIES", {"step": 2}, "timeout", retry_count=3)
                st.enqueue_dlq("jake_to_owen_queue", "ITEM-POISON-402", {"step": 3}, "HTTP 402 Payment Required", retry_count=0)

                res = v26_engine.run_layer(4, {"max_retries": 3, "apply_triage_to_state": True}, state=st)
                self.assertTrue(res["ok"])
                out = res["result"]
                self.assertEqual(out["total_inspected"], 3)
                self.assertEqual(out["retryable_count"], 1)
                self.assertEqual(out["poison_pill_count"], 2)
                self.assertEqual(out["replay_plan"][0]["item_id"], "ITEM-OK")
                self.assertTrue(out["replay_plan"][0]["dry_run"])
                self.assertEqual(len(st.list_dlq(status="poison_pill")), 2)
                self.assertEqual(len(st.list_dlq(status="pending")), 1)
            finally:
                st.close()

    def test_05_l05_sqlite_wal_health_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            st = JakeBrainState(data_dir=tmpdir)
            try:
                res = v26_engine.run_layer(
                    5,
                    {
                        "required_tables": ["working_memory", "task_checkpoints", "dead_letter_queue", "circuit_breakers"],
                        "execute_passive_checkpoint": True,
                    },
                    state=st,
                )
                self.assertTrue(res["ok"])
                out = res["result"]
                self.assertTrue(out["healthy"])
                self.assertTrue(out["quick_check_ok"])
                self.assertEqual(out["journal_mode"], "wal")
                self.assertEqual(out["missing_tables"], [])
                self.assertTrue(out["checkpoint_executed"])
                self.assertEqual(out["checkpoint_mode"], "PASSIVE")
                self.assertFalse(out["blocking_readers"])
            finally:
                st.close()

        # Non-WAL or missing table fails health cleanly
        with tempfile.TemporaryDirectory() as tmpdir:
            bad_db = Path(tmpdir) / "bad.db"
            c = sqlite3.connect(str(bad_db))
            c.execute("CREATE TABLE only_one (id INTEGER);")
            c.close()
            out_bad = v26_engine.run_layer(
                5, {"db_path": str(bad_db), "required_tables": ["only_one", "missing_tbl"]}
            )["result"]
            self.assertFalse(out_bad["healthy"])
            self.assertEqual(out_bad["missing_tables"], ["missing_tbl"])

    def test_06_l06_mcp_watchdog_planner(self) -> None:
        res = v26_engine.run_layer(
            6,
            {
                "max_restarts_in_window": 3,
                "heartbeat_timeout_sec": 60.0,
                "servers": [
                    {"name": "jake-pai-mcp", "script_path": str(_THIS_DIR / "engine.py"), "pid": 1234, "pid_alive": True, "heartbeat_age_sec": 5.0, "restarts_in_window": 0},
                    {"name": "stale-mcp", "source_code": "def ok():\n    return 1\n", "pid": 1235, "pid_alive": True, "heartbeat_age_sec": 95.0, "restarts_in_window": 1},
                    {"name": "syntax-bad-mcp", "source_code": "def bad(:\n", "pid": None, "pid_alive": False, "restarts_in_window": 0},
                    {"name": "loop-cap-mcp", "source_code": "x = 1\n", "pid": None, "pid_alive": False, "restarts_in_window": 3},
                ],
            },
        )
        self.assertTrue(res["ok"])
        out = res["result"]
        decisions = {r["name"]: r["decision"] for r in out["server_reports"]}
        self.assertEqual(decisions["jake-pai-mcp"], "HEALTHY_NO_ACTION")
        self.assertEqual(decisions["stale-mcp"], "DRY_RUN_RESTART_PLANNED")
        self.assertEqual(decisions["syntax-bad-mcp"], "BLOCKED_SYNTAX_ERROR")
        self.assertEqual(decisions["loop-cap-mcp"], "CIRCUIT_OPEN_LOOP_GUARD")
        self.assertTrue(out["dry_run"])
        self.assertEqual(len(out["restart_plans"]), 1)
        self.assertFalse(out["restart_plans"][0]["auto_execute"])
        self.assertFalse(out["restart_plans"][0]["blind_kill"])

    def test_07_l07_orphan_worktree_detector(self) -> None:
        porcelain = (
            "worktree /repo/main\nHEAD aaaa1111\nbranch refs/heads/main\n\n"
            "worktree /repo/wt-1\nHEAD bbbb2222\ndetached\nprunable gitdir file points to non-existent location\n\n"
            "worktree /repo/wt-2\nHEAD cccc3333\nbranch refs/heads/main\nlocked reason: active edit\n"
        )
        res = v26_engine.run_layer(
            7,
            {"porcelain_output": porcelain, "dirty_zones": ["/repo/wt-2/pkg"]},
        )
        self.assertTrue(res["ok"])
        out = res["result"]
        self.assertTrue(out["read_only"])
        self.assertFalse(out["mutated_git"])
        self.assertFalse(out["clean"])
        self.assertEqual(out["worktree_count"], 3)
        self.assertEqual(out["prunable_count"], 1)
        self.assertEqual(out["detached_orphan_count"], 1)
        self.assertEqual(out["locked_count"], 1)
        self.assertEqual(out["branch_collision_count"], 1)
        self.assertEqual(out["dirty_zone_conflict_count"], 1)
        self.assertIn("git worktree prune --dry-run", out["suggested_commands"])

    def test_08_l08_regression_rollback_engine(self) -> None:
        reg = v26_engine.run_layer(
            8,
            {
                "pre_baseline": {"test_a": True, "test_b": True, "test_c": False},
                "post_baseline": {"test_a": True, "test_b": False, "test_c": True},
                "rollback_anchor": "deadbeef",
                "changed_files": ["versions/v26/engine.py"],
            },
        )["result"]
        self.assertEqual(reg["verdict"], "ROLLBACK_REQUIRED")
        self.assertTrue(reg["rollback_triggered"])
        self.assertEqual(reg["regression_count"], 1)
        self.assertEqual(reg["fix_count"], 1)
        self.assertEqual(reg["regressions"][0]["check_id"], "test_b")
        self.assertEqual(reg["rollback_plan"]["anchor"], "deadbeef")
        self.assertFalse(reg["rollback_plan"]["auto_execute"])

        clean = v26_engine.run_layer(
            8,
            {
                "pre_baseline": {"test_a": True, "test_b": False},
                "post_baseline": {"test_a": True, "test_b": True},
            },
        )["result"]
        self.assertEqual(clean["verdict"], "CLEAN_KEEP_FORWARD")
        self.assertFalse(clean["rollback_triggered"])

    def test_09_l09_isolated_chaos_injector(self) -> None:
        res = v26_engine.run_layer(9, {})
        self.assertTrue(res["ok"])
        out = res["result"]
        self.assertTrue(out["isolation_verified"])
        self.assertFalse(out["live_services_mutated"])
        self.assertTrue(out["all_drills_passed"])
        self.assertEqual(out["drills_passed"], 4)
        self.assertEqual(out["drills_total"], 4)
        drill_names = {d["drill"] for d in out["drill_results"]}
        self.assertEqual(
            drill_names,
            {"simulated_429", "simulated_sqlite_contention", "simulated_stale_lock", "simulated_rpc_timeout"},
        )

    def test_10_l10_recovery_slo_scoreboard(self) -> None:
        good = v26_engine.run_layer(
            10,
            {
                "incidents": [
                    {"id": "inc-1", "detected_epoch": 100.0, "recovered_epoch": 104.0, "resolved": True},
                    {"id": "inc-2", "detected_epoch": 200.0, "recovered_epoch": 208.0, "resolved": True},
                ],
                "circuit_breaker_trip_rate": 0.1,
                "local_core_healthy": True,
                "dlq_clearance_ratio": 1.0,
                "wal_healthy": True,
                "chaos_pass_ratio": 1.0,
            },
        )["result"]
        self.assertTrue(good["slo_met"])
        self.assertEqual(good["mttr_sec"], 6.0)
        self.assertGreaterEqual(good["resilience_score"], 95.0)
        self.assertEqual(good["slo_grade"], "A")

        bad = v26_engine.run_layer(
            10,
            {
                "incidents": [{"id": "inc-open", "detected_epoch": 100.0, "resolved": False}],
                "local_core_healthy": False,
                "wal_healthy": False,
                "dlq_clearance_ratio": 0.0,
                "chaos_pass_ratio": 0.25,
            },
        )["result"]
        self.assertFalse(bad["slo_met"])
        self.assertEqual(bad["slo_grade"], "F")

    def test_11_invalid_inputs_run_all_layers_and_self_test(self) -> None:
        self.assertFalse(v26_engine.run_layer(0, {})["ok"])
        self.assertFalse(v26_engine.run_layer(11, {})["ok"])
        self.assertFalse(v26_engine.run_layer(True, {})["ok"])  # type: ignore[arg-type]
        self.assertFalse(v26_engine.run_layer(1, ["not-a-dict"])["ok"])  # type: ignore[arg-type]

        all_res = v26_engine.run_all_layers(None)
        self.assertTrue(all_res["ok"])
        self.assertEqual(all_res["version"], "v26")
        self.assertEqual(all_res["layers_passed"], 10)
        self.assertEqual(all_res["layers_total"], 10)
        self.assertEqual(len(all_res["results"]), 10)

        st = v26_engine.self_test()
        self.assertTrue(st["ok"])
        self.assertEqual(st["version"], "v26")
        self.assertEqual(st["passed"], 10)
        self.assertEqual(st["total"], 10)
        self.assertEqual(len(st["checks"]), 10)


if __name__ == "__main__":
    unittest.main(verbosity=2)
