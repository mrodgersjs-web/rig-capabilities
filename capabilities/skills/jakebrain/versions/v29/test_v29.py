#!/usr/bin/env python3
"""Comprehensive test suite for JakeBrain v29 (Polymath Co-Founder OS & Codex-Aside Parity)."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

V29_DIR = Path(__file__).resolve().parent
VERSIONS_DIR = V29_DIR.parent
if str(VERSIONS_DIR) not in sys.path:
    sys.path.insert(0, str(VERSIONS_DIR))

from v29 import LAYER_SPECS, TITLE, VERSION, run_all_layers, run_layer, self_test  # noqa: E402


class TestJakeBrainV29(unittest.TestCase):
    def test_contract_metadata_and_manifest(self) -> None:
        self.assertEqual(VERSION, "v29")
        self.assertTrue(TITLE)
        self.assertEqual(len(LAYER_SPECS), 10)
        for idx, spec in enumerate(LAYER_SPECS, start=1):
            self.assertEqual(spec["id"], f"v29.L{idx:02d}")
            self.assertEqual(spec["layer_num"], idx)
            self.assertTrue(callable(spec["handler"]))

        manifest = json.loads((V29_DIR / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], "v29")
        self.assertEqual(manifest["layer_count"], 10)
        self.assertEqual(len(manifest["layers"]), 10)
        for spec, m_layer in zip(LAYER_SPECS, manifest["layers"]):
            self.assertEqual(spec["id"], m_layer["id"])
            self.assertEqual(spec["name"], m_layer["name"])

    def test_l01_omni_surface_boot_harmonizer(self) -> None:
        for surface in ("aside", "codex", "claude", "hermes", "prime"):
            out = run_layer(1, {"surface": surface, "true_runtime": surface, "true_model": f"model-{surface}"})
            self.assertTrue(out["ok"])
            res = out["result"]
            self.assertTrue(res["parity_ready"])
            self.assertTrue(res["identity_truth_preserved"])
            self.assertEqual(res["contract"]["persona"], "Jake PAI")
            self.assertFalse(res["contract"]["persona_is_model_claim"])
            self.assertEqual(res["contract"]["true_runtime"], surface)
            self.assertEqual(res["contract"]["true_model"], f"model-{surface}")

        bad = run_layer(1, {"surface": "bogus-cli"})["result"]
        self.assertEqual(bad["verdict"], "UNSUPPORTED_SURFACE")
        self.assertFalse(bad["parity_ready"])

    def test_l02_direction_priority_protector(self) -> None:
        conflict = run_layer(
            2,
            {
                "task_name": "Urgent RIG sprint",
                "overlaps_training_block": True,
                "days_since_james_affirmation": 3,
                "cuts_learning_to_zero": True,
                "is_deck_only_or_hype": True,
            },
        )["result"]
        self.assertEqual(conflict["verdict"], "PROTECT_FLOOR_CONFLICT")
        self.assertFalse(conflict["on_vector"])
        ranks = [c["priority_rank"] for c in conflict["conflicts"]]
        self.assertEqual(ranks, [1, 2, 3, 4])

        ok = run_layer(
            2,
            {
                "task_name": "Governed client build",
                "overlaps_training_block": False,
                "days_since_workout": 0,
                "days_since_james_affirmation": 0,
                "rolling_week_learning_minutes": 60,
            },
        )["result"]
        self.assertEqual(ok["verdict"], "ON_VECTOR")
        self.assertTrue(ok["on_vector"])

    def test_l03_mike_model_failure_detector_all_seven(self) -> None:
        all_seven = run_layer(
            3,
            {
                "open_loops": 45,
                "concurrent_missions": 7,
                "unharvested_builds": 6,
                "dormant_trace_days": 20,
                "hours_since_last_session": 60.0,
                "stubbed_cron_count": 10,
                "zero_output_bots": 3,
                "dirty_repo_count": 4,
                "tilt_signal": True,
                "rapid_retry_failures": 4,
                "days_since_lift": 3,
            },
        )["result"]
        self.assertEqual(all_seven["verdict"], "FAILURE_MODES_DETECTED")
        self.assertEqual(
            set(all_seven["detected_modes"]),
            {
                "overcommitment",
                "builds_without_harvest",
                "context_rot",
                "automation_theater",
                "dirty_repo_friction",
                "tilt",
                "fitness_slide",
            },
        )
        for det in all_seven["detections"]:
            self.assertTrue(det["countermeasure"])
            self.assertTrue(det["evidence"])

        clear = run_layer(
            3,
            {
                "open_loops": 8,
                "concurrent_missions": 2,
                "unharvested_builds": 0,
                "hours_since_last_session": 2.0,
                "stubbed_cron_count": 0,
                "zero_output_bots": 0,
                "dirty_repo_count": 0,
                "tilt_signal": False,
                "days_since_lift": 0,
            },
        )["result"]
        self.assertEqual(clear["verdict"], "CLEAR")
        self.assertEqual(clear["detected_count"], 0)

    def test_l04_cofounder_pushback_engine(self) -> None:
        pb = run_layer(
            4,
            {
                "open_loops": 31,
                "unharvested_builds": 5,
                "proposed_item": "New side framework",
                "expected_revenue_usd": 0.0,
                "estimated_hours": 12.0,
            },
        )["result"]
        self.assertEqual(pb["verdict"], "PUSHBACK")
        self.assertTrue(pb["pushback_triggered"])
        self.assertIn("this doesn't earn its place", pb["message"])
        self.assertIn("31", pb["message"])
        self.assertIn("5", pb["message"])
        self.assertTrue(pb["clean_voice_verified"])

        go = run_layer(
            4,
            {
                "open_loops": 12,
                "unharvested_builds": 1,
                "proposed_item": "Client delivery patch",
                "expected_revenue_usd": 8000.0,
                "estimated_hours": 3.0,
            },
        )["result"]
        self.assertEqual(go["verdict"], "PROCEED")
        self.assertFalse(go["pushback_triggered"])

    def test_l05_adaptive_caveman_controller(self) -> None:
        for lvl in ("off", "lite", "full", "ultra", "wenyan-lite", "wenyan-full", "wenyan-ultra"):
            out = run_layer(5, {"configured_level": lvl})["result"]
            self.assertEqual(out["effective_level"], lvl)
            self.assertFalse(out["clarity_drop_triggered"])

        for risk_flag in ("security_warning", "irreversible_confirmation", "multi_step_ambiguity", "gate_d_approval"):
            dropped = run_layer(5, {"configured_level": "wenyan-ultra", risk_flag: True})["result"]
            self.assertEqual(dropped["verdict"], "CLARITY_DROP_PLAIN")
            self.assertEqual(dropped["configured_level"], "wenyan-ultra")
            self.assertEqual(dropped["effective_level"], "off")
            self.assertIn(risk_flag, dropped["drop_reasons"])

    def test_l06_polymath_breadth_holder(self) -> None:
        # Capture only always succeeds even when overloaded
        captured = run_layer(
            6, {"idea_title": "Patent sketch", "lane": "ip_patents", "promote_to_start": False, "open_loops": 45}
        )["result"]
        self.assertEqual(captured["verdict"], "CAPTURED_IN_QUEUE")
        self.assertTrue(captured["admitted_to_queue"])
        self.assertFalse(captured["promoted_to_start"])

        # Promotion blocked when high or over
        for loops, band in ((25, "high"), (41, "over")):
            blocked = run_layer(
                6, {"idea_title": "New bot", "lane": "ai_infra", "promote_to_start": True, "open_loops": loops}
            )["result"]
            self.assertEqual(blocked["verdict"], "CAPTURED_PROMOTION_BLOCKED")
            self.assertEqual(blocked["jake_load_band"], band)
            self.assertTrue(blocked["admitted_to_queue"])
            self.assertFalse(blocked["promoted_to_start"])

        # Promotion allowed when normal
        promoted = run_layer(
            6, {"idea_title": "Client landing page", "lane": "rig_revenue", "promote_to_start": True, "open_loops": 10}
        )["result"]
        self.assertEqual(promoted["verdict"], "PROMOTED_TO_ACTIVE")
        self.assertTrue(promoted["promoted_to_start"])

    def test_l07_effort_split_and_earned_leg(self) -> None:
        # Violates 70/30 and tries to lower @8 bar to 7
        bad = run_layer(
            7,
            {
                "networking_actions": 5,
                "applying_actions": 5,
                "cold_applications_without_waiver": 2,
                "vertical": "dental_ai",
                "highest_live_score": 7.0,
                "requested_bar": 7.0,
                "request_join_buyer_leg": True,
            },
        )["result"]
        self.assertEqual(bad["verdict"], "GATE_VIOLATION")
        self.assertTrue(bad["bar_lower_rejected"])
        self.assertFalse(bad["earned_leg_qualified"])
        self.assertGreaterEqual(len(bad["violations"]), 3)

        # Passes 70/30 and @8 bar
        good = run_layer(
            7,
            {
                "networking_actions": 7,
                "applying_actions": 3,
                "cold_applications_without_waiver": 0,
                "vertical": "home_services_ai",
                "highest_live_score": 8.0,
                "requested_bar": 8.0,
                "request_join_buyer_leg": True,
            },
        )["result"]
        self.assertEqual(good["verdict"], "PASS")
        self.assertTrue(good["split_compliant"])
        self.assertTrue(good["earned_leg_qualified"])

    def test_l08_aside_split_routing_arbiter(self) -> None:
        # Browser ALWAYS Aside even if Prime named or repo_scale
        browser = run_layer(8, {"needs_browser": True, "explicitly_named_prime": True})["result"]
        self.assertEqual(browser["verdict"], "ROUTE_ASIDE_BROWSER")
        self.assertEqual(browser["target"], "aside")
        self.assertFalse(browser["relayed"])

        # Medium local stays in Aside
        medium = run_layer(8, {"needs_browser": False, "task_scope": "medium_local"})["result"]
        self.assertEqual(medium["verdict"], "ROUTE_ASIDE_LOCAL")
        self.assertEqual(medium["target"], "aside")

        # Repo-scale goes to prime_say when healthy
        prime_ok = run_layer(
            8, {"needs_browser": False, "task_scope": "repo_scale", "bridge_status": "healthy"}
        )["result"]
        self.assertEqual(prime_ok["verdict"], "ROUTE_PRIME_SAY")
        self.assertEqual(prime_ok["target"], "prime_say")
        self.assertFalse(prime_ok["prime_reply_is_approval"])

        # Bridge lease locked falls back locally for inward reversible work
        fallback = run_layer(
            8,
            {
                "needs_browser": False,
                "task_scope": "repo_scale",
                "bridge_status": "lease_locked",
                "bridge_error": "holds the file's runtime lease",
                "is_outward": False,
                "is_reversible": True,
            },
        )["result"]
        self.assertEqual(fallback["verdict"], "FALLBACK_ASIDE_LOCAL")
        self.assertEqual(fallback["target"], "aside")
        self.assertTrue(fallback["fallback_used"])
        self.assertIn("prime-agent -p --resume", fallback["lease_recovery_hint"])

    def test_l09_mike_time_protocol_compressor(self) -> None:
        out = run_layer(
            9,
            {
                "slot": "18:30_review",
                "blocked": ["Auth token expired on social lane", "Need sha12 on 1 resume"],
                "changed": ["v28 sealed", "v29 verified"],
                "decisions": ["Pick top 1 med-spa prospect for Friday", "Ignore second decision"],
            },
        )["result"]
        self.assertEqual(out["verdict"], "COMPRESSED_BRIEF_READY")
        self.assertEqual(out["slot"], "18:30_review")
        self.assertEqual(out["one_decision"], "Pick top 1 med-spa prospect for Friday")
        self.assertEqual(out["deferred_decisions_count"], 1)
        lines = out["brief_text"].splitlines()
        self.assertTrue(lines[1].startswith("BLOCKED (TOP):"))

        # Interrupt allowed for money bleeding outside quiet hours, blocked during quiet hours
        intr_ok = run_layer(9, {"interrupt_reason": "money_bleeding", "quiet_hours": False})["result"]
        self.assertEqual(intr_ok["delivery_mode"], "IMMEDIATE_INTERRUPT")
        intr_quiet = run_layer(9, {"interrupt_reason": "money_bleeding", "quiet_hours": True})["result"]
        self.assertEqual(intr_quiet["delivery_mode"], "HOLD_QUIET_HOURS")

    def test_l10_session_continuity_and_run_all_layers(self) -> None:
        full = run_all_layers()
        self.assertTrue(full["ok"])
        self.assertEqual(full["layers_passed"], 10)
        self.assertEqual(full["layers_total"], 10)
        l10 = full["results"][-1]["result"]
        self.assertEqual(l10["verdict"], "SESSION_SEALED")
        self.assertTrue(l10["sealed"])
        self.assertEqual(len(l10["continuity_sha256"]), 64)
        self.assertIn("Active holds", l10["next_session_wakeup_prompt"])

        st = self_test()
        self.assertTrue(st["ok"], json.dumps(st, indent=2))
        self.assertEqual(st["passed"], 10)
        self.assertEqual(st["total"], 10)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestJakeBrainV29)
    runner = unittest.TextTestRunner(verbosity=2)
    res = runner.run(suite)
    sys.exit(0 if res.wasSuccessful() else 1)
