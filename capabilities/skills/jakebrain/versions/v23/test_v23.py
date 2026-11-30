#!/usr/bin/env python3
"""Comprehensive Unit & Integration Tests for JakeBrain v23 (Adversarial Council & Roast Room)."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_THIS_DIR = Path(__file__).resolve().parent
_JAKEBRAIN_ROOT = _THIS_DIR.parent.parent
_RUNTIME_DIR = _JAKEBRAIN_ROOT / "runtime"
_RENDER_ROOM_MJS = Path("/Users/rig128gb/.aside/u/0/skill-library/roast-room/scripts/render-room.mjs")
for _p in (str(_THIS_DIR), str(_RUNTIME_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import engine as v23_engine  # noqa: E402
from state_engine import JakeBrainState  # noqa: E402


class TestV23AdversarialCouncil(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="jb_v23_test_")
        self.tmp_path = Path(self._tmp.name)
        self._prev_env = os.environ.get("JAKEBRAIN_DATA_DIR")
        os.environ["JAKEBRAIN_DATA_DIR"] = str(self.tmp_path)
        self.state = JakeBrainState(data_dir=self.tmp_path)

    def tearDown(self) -> None:
        self.state.close()
        if self._prev_env is None:
            os.environ.pop("JAKEBRAIN_DATA_DIR", None)
        else:
            os.environ["JAKEBRAIN_DATA_DIR"] = self._prev_env
        self._tmp.cleanup()

    def test_uniform_contract_and_self_test(self) -> None:
        self.assertEqual(v23_engine.VERSION, "v23")
        self.assertEqual(len(v23_engine.LAYER_SPECS), 10)
        for idx, spec in enumerate(v23_engine.LAYER_SPECS, start=1):
            self.assertEqual(spec["id"], f"v23.L{idx:02d}")
            self.assertEqual(spec["layer_num"], idx)

        st = v23_engine.self_test(state=self.state)
        self.assertTrue(st["ok"], st)
        self.assertEqual(st["passed"], 10)
        self.assertEqual(st["total"], 10)

        bad = v23_engine.run_layer(99, {})
        self.assertFalse(bad["ok"])

    def test_l01_falsifiable_decision_framer(self) -> None:
        good = v23_engine.run_layer(
            1,
            {
                "question": "Which pricing tier should RIG launch first?",
                "horizon": "14 days",
                "observable_outcome": "First 3 signed diagnostic invoices",
                "options": {
                    "A": "Sell a $2,500 fixed 14-day audit sprint",
                    "B": "Sell a monthly retainer starting at $5,000",
                    "C": "Offer free unpaid discovery workshops only",
                },
            },
        )
        self.assertTrue(good["ok"], good)
        self.assertEqual(good["result"]["option_count"], 3)

        # Reject umbrella option
        umbrella = v23_engine.run_layer(
            1,
            {
                "question": "Which pricing tier should RIG launch first?",
                "horizon": "14 days",
                "observable_outcome": "First 3 signed diagnostic invoices",
                "options": {
                    "A": "Sell a fixed 14-day audit sprint",
                    "B": "Combine A and B and do both options",
                },
            },
        )
        self.assertFalse(umbrella["ok"])

        # Reject near-duplicate options
        dup = v23_engine.run_layer(
            1,
            {
                "question": "Which pricing tier should RIG launch first?",
                "horizon": "14 days",
                "observable_outcome": "First 3 signed diagnostic invoices",
                "options": {
                    "A": "Launch paid 14-day diagnostic sprint for dental clinics",
                    "B": "Launch paid 14-day diagnostic sprint for dental clinic owners",
                },
            },
        )
        self.assertFalse(dup["ok"])

    def test_l02_dynamic_25_seat_selector_real_docs(self) -> None:
        for domain in ("strategy", "architecture", "offer", "risk", "hybrid", "roast"):
            res = v23_engine.run_layer(2, {"domain": domain, "panel_size": 7})
            self.assertTrue(res["ok"], f"{domain}: {res}")
            out = res["result"]
            self.assertEqual(out["council_seats_discovered"], 18)
            self.assertEqual(out["roast_seats_discovered"], 7)
            self.assertEqual(out["discovered_total"], 25)
            self.assertEqual(out["selected_count"], 7)
            for s in out["selected_seats"]:
                self.assertEqual(len(s["doc_sha256"]), 64)
                self.assertTrue(Path(s["doc_path"]).is_file())

        # Missing/fake seat must fail ("no doc id = no seat")
        bad_seat = v23_engine.run_layer(2, {"domain": "hybrid", "seats": ["nonexistent-seat"]})
        self.assertFalse(bad_seat["ok"])

    def test_l03_frozen_brief_sealer_zero_anchoring(self) -> None:
        seats = v23_engine.run_layer(2, {"domain": "roast"})["result"]["selected_seats"]
        res = v23_engine.run_layer(
            3,
            {
                "question": "Should we prioritize outbound or inbound this month?",
                "horizon": "30 days",
                "observable_outcome": "5 qualified sales calls booked",
                "options": {"A": "Cold outbound", "B": "Inbound YouTube"},
                "selected_seats": seats,
            },
        )
        self.assertTrue(res["ok"], res)
        out = res["result"]
        self.assertTrue(out["zero_anchoring_verified"])
        self.assertEqual(out["seat_count"], 7)
        self.assertEqual(len({p["brief_sha256"] for p in out["seat_packets"]}), 1)

    def test_l04_round1_vote_validator_and_invented_metrics(self) -> None:
        valid = v23_engine.run_layer(
            4,
            {
                "allowed_options": ["A", "B", "C"],
                "votes": [
                    {
                        "seat": "munger",
                        "pick": "B",
                        "score": 8.5,
                        "final": {"A": 4.0, "B": 8.5, "C": 5.0},
                        "reason": "Option B avoids irreversible downside within circle of competence.",
                        "unknown": "Exact customer retention after month 2.",
                        "failure_case": "Delivery costs exceed fee.",
                    }
                ],
            },
        )
        self.assertTrue(valid["ok"], valid)

        # Reject invented metric
        invented = v23_engine.run_layer(
            4,
            {
                "allowed_options": ["A", "B"],
                "votes": [
                    {
                        "seat": "garyv",
                        "pick": "A",
                        "score": 9.0,
                        "reason": "Option A delivers guaranteed 74.5% conversion immediately.",
                        "unknown": "Actual reply rate.",
                        "failure_case": "Audience ignores posts.",
                    }
                ],
            },
        )
        self.assertFalse(invented["ok"])

        # Reject duplicate seat
        dup = v23_engine.run_layer(
            4,
            {
                "votes": [
                    {"seat": "bezos", "pick": "A", "score": 7, "reason": "r1", "unknown": "u1", "failure_case": "f1"},
                    {"seat": "bezos", "pick": "B", "score": 6, "reason": "r2", "unknown": "u2", "failure_case": "f2"},
                ]
            },
        )
        self.assertFalse(dup["ok"])

    def test_l05_l06_l07_l08_deliberation_analytics(self) -> None:
        r1_votes = [
            {
                "seat": "bezos",
                "pick": "B",
                "score": 8.0,
                "final": {"A": 4.0, "B": 8.0, "C": 5.0},
                "reason": "Reversible two-way door.",
                "unknown": "Conversion rate",
                "failure_case": "Scope creep causes delivery stall",
            },
            {
                "seat": "garyv",
                "pick": "A",
                "score": 8.5,
                "final": {"A": 8.5, "B": 4.5, "C": 3.0},
                "reason": "Attention volume first.",
                "unknown": "Reply rate",
                "failure_case": "Irreversible brand damage from spam",
            },
            {
                "seat": "hormozi",
                "pick": "B",
                "score": 9.0,
                "final": {"A": 5.0, "B": 9.0, "C": 4.0},
                "reason": "Deposit proves demand.",
                "unknown": "Close rate",
                "failure_case": "Zero deposits in 14 days",
            },
        ]
        r5 = v23_engine.run_layer(5, {"validated_votes": r1_votes})
        self.assertTrue(r5["ok"], r5)
        self.assertFalse(r5["result"]["unanimous_round1"])
        top_pair = r5["result"]["rebuttal_pairs"][0]
        self.assertEqual({top_pair["seat_a"], top_pair["seat_b"]}, {"bezos", "garyv"})

        r2_votes = [
            dict(r1_votes[0]),
            {
                "seat": "garyv",
                "pick": "B",
                "score": 8.2,
                "final": {"A": 6.5, "B": 8.2, "C": 3.0},
                "reason": "Convinced by deposit test.",
                "moved_by": "Hormozi showed distribution without offer leaks.",
                "unknown": "Close rate",
                "failure_case": "Low call show rate",
            },
            dict(r1_votes[2]),
        ]
        r6 = v23_engine.run_layer(6, {"round1_votes": r1_votes, "round2_votes": r2_votes})
        self.assertTrue(r6["ok"], r6)
        self.assertEqual(r6["result"]["pick_flips_count"], 1)
        self.assertEqual(r6["result"]["decisive_arguments"][0]["seat"], "garyv")

        r7 = v23_engine.run_layer(7, {"votes": r1_votes})
        self.assertTrue(r7["ok"], r7)
        self.assertGreaterEqual(r7["result"]["type1_ruinous_count"], 1)
        self.assertGreaterEqual(r7["result"]["type2_reversible_count"], 1)

        # Tie detection in L08
        tie_res = v23_engine.run_layer(
            8,
            {
                "votes": [
                    {"seat": "s1", "pick": "A", "score": 8.0, "final": {"A": 8.0, "B": 6.0}, "reason": "A wins"},
                    {"seat": "s2", "pick": "B", "score": 8.0, "final": {"A": 6.0, "B": 8.0}, "reason": "B wins"},
                ]
            },
        )
        self.assertTrue(tie_res["ok"], tie_res)
        self.assertTrue(tie_res["result"]["vote_tie_detected"])
        self.assertTrue(tie_res["result"]["unresolved_exact_tie"])

    def test_l09_l10_roast_artifact_render_room_and_state_seal(self) -> None:
        pipe = v23_engine.run_all_layers(state=self.state)
        self.assertTrue(pipe["ok"], pipe)
        self.assertEqual(pipe["layers_passed"], 10)

        l09_out = pipe["results"][8]["result"]
        self.assertTrue(l09_out["render_room_compatible"])
        final_json = l09_out["final_json"]
        self.assertEqual(len(final_json["advisors"]), 7)

        # Verify actual Node render-room.mjs compatibility if available
        if shutil.which("node") and _RENDER_ROOM_MJS.is_file():
            json_path = self.tmp_path / "final.json"
            html_path = self.tmp_path / "room.html"
            json_path.write_text(json.dumps(final_json, indent=2), encoding="utf-8")
            proc = subprocess.run(
                ["node", str(_RENDER_ROOM_MJS), str(json_path), str(html_path)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"render-room.mjs failed: {proc.stderr}")
            self.assertTrue(html_path.is_file() and html_path.stat().st_size > 1000)

        # Verify L10 persisted verdict to SQLite and rejected menu hedges
        l10_out = pipe["results"][9]["result"]
        self.assertTrue(l10_out["persisted_to_state"])
        saved = self.state.get_council_verdict(l10_out["run_id"])
        self.assertIsNotNone(saved)
        assert saved is not None
        self.assertEqual(saved["recommendation"], l10_out["recommendation"])

        menu_bad = v23_engine.run_layer(
            10,
            {
                "question": "Pick one path",
                "recommendation": "Choose between Option A or Option B depending on mood",
                "strongest_dissent": "Dissent",
                "next_step": "Ship",
                "next_step_owner": "Jake",
                "next_step_deadline": "2026-11-20T18:00:00Z",
                "stop_criterion": "Abort if zero signups by day 14",
            },
        )
        self.assertFalse(menu_bad["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
