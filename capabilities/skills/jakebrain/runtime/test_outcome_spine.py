#!/usr/bin/env python3
"""Tests for JakeBrain v60 Era 1 Outcome Spine (temp state dir, stdlib only)."""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

RUNTIME_DIR = Path(__file__).resolve().parent
if str(RUNTIME_DIR) not in sys.path:
    sys.path.insert(0, str(RUNTIME_DIR))

from outcome_spine import OutcomeSpine, brier  # noqa: E402
from state_engine import JakeBrainState  # noqa: E402


def sha(t: str) -> str:
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def iso(delta_days: float) -> str:
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=delta_days)).replace(
        microsecond=0).isoformat().replace("+00:00", "Z")


class OutcomeSpineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.state = JakeBrainState(data_dir=self.tmp.name)
        self.spine = OutcomeSpine(self.state)

    def tearDown(self) -> None:
        self.state.close()
        self.tmp.cleanup()

    def cols(self, table: str):
        return [r["name"] for r in self.state.connect().execute(f"PRAGMA table_info({table})").fetchall()]

    def test_schema_exact_columns_and_idempotent(self):
        self.spine.ensure_schema()
        OutcomeSpine(self.state)
        self.assertEqual(self.cols("outcome_ledger"), [
            "decision_id", "action_class", "claim", "p_jake", "p_twin", "deadline", "resolution_source",
            "outcome", "grader_id", "brier_jake", "brier_twin", "skill_delta", "metadata_json",
            "created_at", "resolved_at"])
        self.assertEqual(self.cols("gate_d_diffs"), [
            "draft_id", "decision_id", "jake_draft_hash", "mike_exact_text_hash", "edit_distance",
            "diff_patch", "rejection_reason_tag", "approved", "created_at"])
        self.assertEqual(self.cols("adversary_checks"), [
            "check_id", "decision_id", "failure_prediction", "kill_condition", "confidence", "created_at"])
        pk = {r["name"] for r in self.state.connect().execute("PRAGMA table_info(outcome_ledger)") if r["pk"]}
        self.assertEqual(pk, {"decision_id"})

    def test_brier_math(self):
        self.assertAlmostEqual(brier(0.8, 1), 0.04)
        self.assertAlmostEqual(brier(0.8, 0), 0.64)
        self.assertAlmostEqual(brier(0.5, 1), 0.25)

    def test_record_and_resolve_scores(self):
        rec = self.spine.record_prediction("outreach", "Reply by Friday", 0.8, iso(3), p_twin=0.5, decision_id="d1")
        self.assertEqual(rec["decision_id"], "d1")
        self.assertIsNone(rec["outcome"])
        res = self.spine.resolve_prediction("d1", 1, grader_id="mike", notes="replied")
        self.assertEqual(res["outcome"], 1)
        self.assertAlmostEqual(res["brier_jake"], 0.04)
        self.assertAlmostEqual(res["brier_twin"], 0.25)
        self.assertAlmostEqual(res["skill_delta"], 0.21)
        self.assertEqual(res["grader_id"], "mike")
        self.assertTrue(res["resolved_at"])
        self.assertEqual(res["metadata"]["resolution_notes"], "replied")

    def test_resolve_wrong_prediction_negative_delta(self):
        self.spine.record_prediction("x", "c", 0.9, iso(1), p_twin=0.5, decision_id="d1")
        res = self.spine.resolve_prediction("d1", 0)
        self.assertAlmostEqual(res["brier_jake"], 0.81)
        self.assertLess(res["skill_delta"], 0)

    def test_validation_errors(self):
        with self.assertRaises(ValueError):
            self.spine.record_prediction("a", "c", 1.2, iso(1))
        with self.assertRaises(ValueError):
            self.spine.record_prediction("a", "c", float("nan"), iso(1))
        with self.assertRaises(ValueError):
            self.spine.record_prediction("", "c", 0.5, iso(1))
        self.spine.record_prediction("a", "c", 0.5, iso(1), decision_id="d1")
        with self.assertRaises(ValueError):
            self.spine.record_prediction("a", "c", 0.5, iso(1), decision_id="d1")
        with self.assertRaises(ValueError):
            self.spine.resolve_prediction("d1", 2)
        with self.assertRaises(KeyError):
            self.spine.resolve_prediction("nope", 1)
        self.spine.resolve_prediction("d1", 1)
        with self.assertRaises(ValueError):
            self.spine.resolve_prediction("d1", 0)

    def test_base_rate_twin_laplace_and_leave_out(self):
        self.assertAlmostEqual(self.spine.record_prediction("c", "a", 0.5, iso(1), decision_id="a")["p_twin"], 0.5)
        self.spine.resolve_prediction("a", 1)
        b = self.spine.record_prediction("c", "b", 0.5, iso(1), decision_id="b")
        self.assertAlmostEqual(b["p_twin"], 2 / 3)  # (1+1)/(1+2)
        self.spine.resolve_prediction("b", 0)
        c = self.spine.record_prediction("c", "c", 0.5, iso(1), decision_id="c")
        self.assertAlmostEqual(c["p_twin"], 2 / 4)  # (1+1)/(2+2)
        other = self.spine.record_prediction("other", "o", 0.5, iso(1), decision_id="o")
        self.assertAlmostEqual(other["p_twin"], 0.5)  # class isolation
        self.assertEqual(b["metadata"]["p_twin_source"], "base_rate")
        sup = self.spine.record_prediction("c", "s", 0.5, iso(1), p_twin=0.1)
        self.assertEqual(sup["metadata"]["p_twin_source"], "supplied")

    def test_register_alias(self):
        rec = self.spine.register_prediction("a", "c", 0.6, iso(1), decision_id="alias1")
        self.assertEqual(rec["decision_id"], "alias1")
        self.assertEqual(self.spine.register_prediction.__func__.__name__, "register_prediction")

    def test_scorecard_bss_math_and_small_n_caveat(self):
        # 3 resolved with fixed twin 0.5 (brier_twin = 0.25 always)
        for i, (p, y) in enumerate([(0.9, 1), (0.8, 1), (0.2, 0)]):
            self.spine.record_prediction("k", f"c{i}", p, iso(1), p_twin=0.5, decision_id=f"d{i}")
            self.spine.resolve_prediction(f"d{i}", y)
        self.spine.record_prediction("k", "pending", 0.5, iso(5), decision_id="pend")
        sc = self.spine.scorecard()
        self.assertEqual(sc["n_resolved"], 3)
        self.assertEqual(sc["n_pending"], 1)
        mj = (0.01 + 0.04 + 0.04) / 3
        self.assertAlmostEqual(sc["mean_brier_jake"], mj)
        self.assertAlmostEqual(sc["mean_brier_twin"], 0.25)
        self.assertAlmostEqual(sc["brier_skill_score"], 1 - mj / 0.25)
        self.assertFalse(sc["significant"])
        self.assertIn("NOT statistically significant", sc["verdict"])
        self.assertIn("n_resolved=3", sc["report"])
        self.assertIn("n_pending=1", sc["report"])
        self.assertEqual(self.spine.scorecard("k")["n_resolved"], 3)
        self.assertEqual(self.spine.scorecard("zzz")["n_resolved"], 0)
        self.assertIsNone(self.spine.scorecard("zzz")["bss"])

    def test_scorecard_significance_at_30(self):
        for i in range(30):
            self.spine.record_prediction("s", f"c{i}", 0.9 if i % 2 == 0 else 0.1, iso(1),
                                         p_twin=0.5, decision_id=f"d{i}")
            self.spine.resolve_prediction(f"d{i}", 1 if i % 2 == 0 else 0)
        sc = self.spine.scorecard()
        self.assertEqual(sc["n_resolved"], 30)
        self.assertTrue(sc["significant"])
        self.assertAlmostEqual(sc["bss"], 1 - 0.01 / 0.25)
        self.assertIn("beats", sc["verdict"])
        self.assertEqual(sc["by_action_class"][0]["n_resolved"], 30)

    def test_scorecard_empty(self):
        sc = self.spine.scorecard()
        self.assertEqual((sc["n_resolved"], sc["n_pending"]), (0, 0))
        self.assertIsNone(sc["bss"])
        self.assertIn("unmeasured", sc["verdict"])

    def test_scorecard_days_filter(self):
        self.spine.record_prediction("a", "c", 0.5, iso(1), decision_id="old")
        self.state.connect().execute(
            "UPDATE outcome_ledger SET created_at='2020-01-01T00:00:00Z' WHERE decision_id='old'")
        self.spine.record_prediction("a", "c", 0.5, iso(1), decision_id="new")
        self.assertEqual(self.spine.scorecard(days=7)["n_pending"], 1)
        self.assertEqual(self.spine.scorecard()["n_pending"], 2)

    def test_overdue_and_listing(self):
        self.spine.record_prediction("a", "late", 0.5, iso(-2), decision_id="late")
        self.spine.record_prediction("a", "future", 0.5, iso(2), decision_id="future")
        self.spine.record_prediction("b", "date-only", 0.5, "2000-01-01", decision_id="dateonly")
        self.spine.record_prediction("b", "junk", 0.5, "someday", decision_id="junk")
        self.spine.record_prediction("a", "done", 0.5, iso(-9), decision_id="done")
        self.spine.resolve_prediction("done", 1)
        ids = [r["decision_id"] for r in self.spine.list_overdue()]
        self.assertEqual(set(ids), {"late", "dateonly"})
        self.assertEqual(self.spine.scorecard()["n_overdue"], 2)
        self.assertEqual(len(self.spine.list_predictions(status="pending")), 4)
        self.assertEqual(len(self.spine.list_predictions(status="resolved")), 1)
        self.assertEqual(len(self.spine.list_predictions(action_class="b")), 2)
        self.assertEqual(len(self.spine.list_predictions(limit=2)), 2)
        with self.assertRaises(ValueError):
            self.spine.list_predictions(status="bogus")

    def test_gate_d_diff(self):
        draft = "Hi Sam,\nI wanted to leverage a quick call.\nThanks,\nJake\n"
        final = "Hi Sam,\nCan we talk Tuesday?\nThanks,\nMike\n"
        d = self.spine.record_gate_d_diff("dec1", draft, final, rejection_reason_tag="tone", approved=True)
        self.assertEqual(d["jake_draft_hash"], sha(draft))
        self.assertEqual(d["mike_exact_text_hash"], sha(final))
        self.assertGreater(d["edit_distance"], 0.0)
        self.assertLess(d["edit_distance"], 1.0)
        self.assertIn("-I wanted to leverage a quick call.", d["diff_patch"])
        self.assertIn("+Can we talk Tuesday?", d["diff_patch"])
        self.assertEqual(d["rejection_reason_tag"], "tone")
        self.assertEqual(d["approved"], 1)
        same = self.spine.record_gate_d_diff("dec2", "same", "same")
        self.assertEqual(same["edit_distance"], 0.0)
        self.assertEqual(same["diff_patch"], "")
        self.assertEqual(same["jake_draft_hash"], same["mike_exact_text_hash"])
        rej = self.spine.record_gate_d_diff("dec3", "abc", "xyz", "wrong-claim", approved=False)
        self.assertEqual(rej["approved"], 0)
        self.assertEqual(rej["edit_distance"], 1.0)
        gd = self.spine.scorecard()["gate_d"]
        self.assertEqual(gd["n_diffs"], 3)
        self.assertEqual(gd["n_approved"], 2)

    def test_adversary_check(self):
        a = self.spine.record_adversary_check("dec1", "Recipient is on vacation", "No reply in 5 days", 0.7)
        self.assertEqual(a["decision_id"], "dec1")
        self.assertAlmostEqual(a["confidence"], 0.7)
        self.assertTrue(a["check_id"].startswith("adv_"))
        with self.assertRaises(ValueError):
            self.spine.record_adversary_check("dec1", "", "k")
        with self.assertRaises(ValueError):
            self.spine.record_adversary_check("dec1", "f", "k", confidence=2)
        self.assertEqual(self.spine.scorecard()["adversary_checks"], 1)

    def test_events_logged_and_chain_valid(self):
        self.spine.record_prediction("a", "c", 0.5, iso(1), decision_id="e1")
        self.spine.resolve_prediction("e1", 1)
        self.spine.record_gate_d_diff("e1", "a", "b")
        self.spine.record_adversary_check("e1", "f", "k")
        text = self.state.events_path.read_text()
        for ev in ("prediction_recorded", "prediction_resolved", "gate_d_diff", "adversary_check"):
            self.assertIn(f"outcome_spine.{ev}", text)
        self.assertTrue(self.state.verify_event_log().get("ok", True))

    def test_persistence_across_reopen(self):
        self.spine.record_prediction("a", "c", 0.5, iso(1), decision_id="persist")
        self.state.close()
        st2 = JakeBrainState(data_dir=self.tmp.name)
        try:
            sp2 = OutcomeSpine(st2)
            self.assertEqual(sp2.get_prediction("persist")["decision_id"], "persist")
        finally:
            st2.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
