"""Replay/pruner regressions: all durable state is isolated to a temporary directory."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

if __package__:
    from .replay_pruner import DEFAULT_CONNECTOR_POLICY, ReplayPruner
    from .state_engine import JakeBrainState
else:
    from replay_pruner import DEFAULT_CONNECTOR_POLICY, ReplayPruner
    from state_engine import JakeBrainState


class ReplayPrunerTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.state = JakeBrainState(self.root / "state")
        self.addCleanup(self.state.close)
        self.conn = self.state.connect()
        self.heuristics = self.root / "heuristics.json"
        self.heuristics.write_text(json.dumps({"heuristics": [
            {"id": "keep"}, {"id": "bad"}, {"id": "idle"}, {"id": "off", "active": False},
        ]}), encoding="utf-8")
        self.pruner = ReplayPruner(self.state, self.heuristics)
        self.conn.executescript("""
        CREATE TABLE outcome_ledger (
            decision_id TEXT PRIMARY KEY, action_class TEXT, claim TEXT, p_jake REAL,
            p_twin REAL, deadline TEXT, resolution_source TEXT, outcome INTEGER,
            grader_id TEXT, brier_jake REAL, brier_twin REAL, skill_delta REAL,
            metadata_json TEXT, created_at TEXT, resolved_at TEXT
        );
        CREATE TABLE gate_d_diffs (
            draft_id TEXT PRIMARY KEY, decision_id TEXT, jake_draft_hash TEXT,
            mike_exact_text_hash TEXT, edit_distance REAL, diff_patch TEXT,
            rejection_reason_tag TEXT, approved INTEGER, created_at TEXT
        );
        """)

    def add(self, item, p_jake, outcome, p_twin=.5, action="sales", days=1, metadata=None):
        ts = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).isoformat()
        jake = None if outcome is None else (p_jake - outcome) ** 2
        twin = None if outcome is None else (p_twin - outcome) ** 2
        self.conn.execute("INSERT INTO outcome_ledger VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          (item, action, f"claim {item}", p_jake, p_twin, ts, "logs", outcome, "grader",
                           jake, twin, None if outcome is None else twin - jake,
                           json.dumps(metadata if metadata is not None else {}), ts,
                           ts if outcome is not None else None))

    def seed(self):
        self.add("miss-a", .8, 0)
        self.add("miss-b", .1, 1)
        self.add("hit", .8, 1)
        self.add("pending", .99, None)
        self.add("other", .9, 0, action="other")

    def propose(self, ids):
        return self.pruner.propose_change("routing", "route", "improve forecast calibration", ids, "sales")

    def test_freeze_filters_canonical_and_immutable(self):
        self.seed()
        result = self.pruner.freeze_baseline("sales fixtures", "sales")
        self.assertTrue(result["ok"])
        self.assertEqual(result["row_count"], 3)
        self.assertEqual(self.pruner.freeze_baseline("all")["row_count"], 4)
        self.assertEqual(self.pruner.freeze_baseline("same cohort", "sales")["sha256"], result["sha256"])
        row = self.conn.execute("SELECT * FROM replay_baselines WHERE baseline_id=?", (result["baseline_id"],)).fetchone()
        self.assertEqual(hashlib.sha256(row["snapshot_json"].encode()).hexdigest(), row["sha256"])
        self.assertAlmostEqual(row["baseline_bss"], 1 - (.8**2 + .9**2 + .2**2) / .75)
        with self.assertRaisesRegex(sqlite3.IntegrityError, "frozen replay"):
            self.conn.execute("UPDATE replay_baselines SET baseline_bss=123")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "frozen replay"):
            self.conn.execute("DELETE FROM replay_baselines")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "frozen replay"):
            self.conn.execute("INSERT OR REPLACE INTO replay_baselines SELECT * FROM replay_baselines")

    def test_proposal_requires_two_independent_actual_misses(self):
        self.seed()
        for ids in ([], ["miss-a"], ["miss-a", "miss-a"], ["miss-a", "pending"],
                    ["miss-a", "hit"], ["miss-a", "unknown"], ["miss-a", "other"]):
            with self.subTest(ids=ids):
                self.assertEqual(self.propose(ids)["status"], "REJECTED")
        result = self.propose(["miss-a", "miss-b"])
        self.assertEqual(result["status"], "STAGED")
        row, = self.conn.execute("SELECT * FROM proposed_changes").fetchall()
        self.assertEqual(row["change_id"], result["change_id"])
        self.assertEqual(json.loads(row["cited_miss_ids_json"]), ["miss-a", "miss-b"])

    def test_gate_d_requires_labeled_rejection_and_no_double_count(self):
        self.seed()
        self.conn.executemany("INSERT INTO gate_d_diffs VALUES (?,?,NULL,NULL,0,NULL,?,?,NULL)", [
            ("duplicate", "miss-a", "wrong_claim", 0), ("other-miss", "hit", "wrong_claim", 0),
            ("unlabeled", "hit", "", 0), ("approved", "hit", "edited", 1),
        ])
        for invalid in ("duplicate", "unlabeled", "approved"):
            self.assertEqual(self.propose(["miss-a", invalid])["status"], "REJECTED")
        self.assertEqual(self.propose(["miss-a", "other-miss"])["status"], "STAGED")

    def test_replay_passes_only_if_strictly_better_and_positive(self):
        self.seed()
        result = self.pruner.freeze_baseline("sales fixtures", "sales")
        baseline = result["baseline_id"]
        self.conn.execute("UPDATE outcome_ledger SET outcome=1 WHERE decision_id='miss-a'")
        good = self.pruner.evaluate_replay(baseline, {"miss-a": 0, "miss-b": 1, "hit": 1})
        self.assertTrue(good["passed"])
        self.assertEqual(good["candidate_bss"], 1)
        self.assertEqual(good["baseline_bss"], result["baseline_bss"])
        zero = self.pruner.evaluate_replay(baseline, {"miss-a": .5, "miss-b": .5, "hit": .5})
        self.assertGreater(zero["delta_bss"], 0)
        self.assertFalse(zero["passed"])
        tie = self.pruner.evaluate_replay(baseline, {"miss-a": .8, "miss-b": .1, "hit": .8})
        self.assertEqual(tie["delta_bss"], 0)
        self.assertFalse(tie["passed"])
        for p in (float("nan"), float("inf"), True, -1, 1.1):
            self.assertFalse(self.pruner.evaluate_replay(baseline, {"miss-a": p, "miss-b": 1, "hit": 1})["ok"])
        self.assertFalse(self.pruner.evaluate_replay(baseline, {"miss-a": 0, "miss-b": 1})["ok"])

    def test_perfect_twin_yields_undefined_score_and_cannot_pass(self):
        self.add("perfect-ref", .1, 1, p_twin=1)
        result = self.pruner.freeze_baseline("perfect reference")
        self.assertTrue(result["ok"])
        self.assertIsNone(result["baseline_bss"])
        self.assertFalse(self.pruner.evaluate_replay(result["baseline_id"], {"perfect-ref": 1})["passed"])

    def seed_audit(self):
        for index in range(10):
            item = "keep" if index % 2 else "bad"
            self.add(str(index), .9 if item == "keep" else .1, 1,
                     metadata={"heuristic_ids": [item], "tool_ids": [item], "seat_ids": [item]})
        self.add("old", .9, 1, days=31,
                 metadata={"heuristic_ids": ["idle"], "tool_ids": ["idle"], "seat_ids": ["idle"]})

    def audit(self, **kwargs):
        return self.pruner.audit_prune(tool_ids=["keep", "bad", "idle"], seat_ids=["keep", "bad", "idle"], **kwargs)

    def test_prune_default_persists_review_without_changing_heuristics(self):
        self.seed_audit()
        original = self.heuristics.read_bytes()
        audit = self.audit()
        self.assertTrue(audit["dry_run"])
        self.assertEqual(audit["window_days"], 30)
        self.assertEqual(audit["heuristics_total"], 3)
        self.assertEqual(audit["heuristics_keep"], 1)
        self.assertEqual(set(audit["heuristics_prune_candidates"]), {"bad", "idle"})
        self.assertEqual(audit["tools_zero_outcome"], ["idle"])
        self.assertEqual(set(audit["tools_prune_candidates"]), {"bad", "idle"})
        self.assertEqual(set(audit["council_prune_candidates"]), {"bad", "idle"})
        self.assertEqual(audit["council_mode"], "1_adversary_pass")
        self.assertEqual(audit["gaps"], [])
        row = self.conn.execute("SELECT report_json FROM prune_audits WHERE audit_id=?", (audit["audit_id"],)).fetchone()
        self.assertEqual(json.loads(row[0]), audit)
        self.assertFalse(self.audit(apply=True)["ok"])
        approved = self.audit(apply=True, review_id=audit["audit_id"])
        self.assertEqual(approved["status"], "APPROVED_FOR_RETIREMENT")
        self.assertEqual(self.heuristics.read_bytes(), original)

    def test_prune_changing_evidence_invalidates_review(self):
        self.seed_audit()
        audit = self.audit()
        self.conn.execute("UPDATE outcome_ledger SET claim='changed' WHERE decision_id='0'")
        self.assertFalse(self.audit(apply=True, review_id=audit["audit_id"])["ok"])

    def test_prune_changing_heuristic_content_invalidates_review(self):
        self.seed_audit()
        audit = self.audit()
        data = json.loads(self.heuristics.read_text())
        data["heuristics"][1]["rule_text"] = "changed rule"
        self.heuristics.write_text(json.dumps(data))
        self.assertFalse(self.audit(apply=True, review_id=audit["audit_id"])["ok"])

    def test_inflight_use_and_unscored_outcome_do_not_justify_retirement(self):
        self.seed_audit()
        self.add("inflight", .5, None,
                 metadata={"heuristic_ids": ["idle"], "tool_ids": ["idle"], "seat_ids": ["idle"]})
        self.conn.execute("UPDATE outcome_ledger SET skill_delta=NULL WHERE decision_id='0'")
        audit = self.audit()
        self.assertEqual(audit["heuristics_prune_candidates"], [])
        self.assertEqual(audit["tools_prune_candidates"], [])
        self.assertEqual(audit["tools_zero_outcome"], ["idle"])
        self.assertIn("heuristics: resolved uses missing skill_delta", audit["gaps"])

    def test_prune_fails_closed_on_missing_telemetry_or_insufficient_rows(self):
        self.seed_audit()
        self.assertEqual(self.audit(min_rows=11)["heuristics_prune_candidates"], [])
        self.add("unattributed", .5, 1)
        audit = self.audit()
        self.assertEqual(audit["heuristics_prune_candidates"], [])
        self.assertIn("heuristics: insufficient complete attributed outcomes", audit["gaps"])

    def test_standalone_missing_tables(self):
        self.conn.executescript("DROP TABLE outcome_ledger; DROP TABLE gate_d_diffs;")
        self.assertFalse(self.pruner.freeze_baseline("none")["ok"])
        self.assertEqual(self.propose(["missing-a", "missing-b"])["status"], "REJECTED")
        audit = self.audit()
        self.assertIn("outcome_ledger unavailable", audit["gaps"])
        self.assertEqual(audit["heuristics_prune_candidates"], [])

    def test_connector_setting_persists_and_protects_sales_floor(self):
        path = self.root / "policy.json"
        for policy in (None, path):
            pruner = ReplayPruner(self.state, self.heuristics, policy)
            self.assertEqual(pruner.get_connector_policy(), DEFAULT_CONNECTOR_POLICY)
            self.assertFalse(pruner.set_connector_mode("github", "on_demand")["ok"])
            self.assertFalse(pruner.set_connector_mode("imaginary", "active")["ok"])
            self.assertTrue(pruner.set_connector_mode("arxiv", "active")["ok"])
            reopened = ReplayPruner(self.state, self.heuristics, policy)
            self.assertIn("arxiv", reopened.get_connector_policy()["active_sales_connectors"])
            self.assertNotIn("arxiv", reopened.get_connector_policy()["on_demand_parked_connectors"])
            self.assertTrue(reopened.set_connector_mode("arxiv", "on_demand")["ok"])
            self.assertEqual(set(DEFAULT_CONNECTOR_POLICY["on_demand_parked_connectors"]),
                             set(reopened.get_connector_policy()["on_demand_parked_connectors"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
