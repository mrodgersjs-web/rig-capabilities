#!/usr/bin/env python3
"""Unit tests for JakeBrain v60 Era 2: CommercialLoop & Pre-Gate-D Reject Filter."""
from __future__ import annotations

import datetime as dt
import sys
import tempfile
import unittest
from pathlib import Path

RUNTIME_DIR = Path(__file__).resolve().parent
if str(RUNTIME_DIR) not in sys.path:
    sys.path.insert(0, str(RUNTIME_DIR))

from commercial_loop import BANNED_WORDS, VALID_STATES, CommercialLoop  # noqa: E402
from state_engine import JakeBrainState, sha256_hex  # noqa: E402


class TestCommercialLoop(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.state = JakeBrainState(data_dir=self.tmp.name)
        self.loop = CommercialLoop(self.state)

    def tearDown(self) -> None:
        self.state.close()
        self.tmp.cleanup()

    def test_exports_and_standalone_tables(self) -> None:
        self.assertEqual(
            VALID_STATES,
            ("drafted", "approved", "sent", "replied", "met", "invoiced", "dead"),
        )
        self.assertEqual(
            BANNED_WORDS,
            ("unlock", "empower", "synergy", "leverage", "disrupt", "hustle", "utilize", "iterate", "optimize"),
        )
        # Standalone state has neither gate_d_diffs nor outcome_ledger; prefilter & scorecard must work cleanly
        clean = self.loop.prefilter_draft(
            "Hi Dana, saw Apex Dental misses after-hours web leads. Client Relay answers in 45 seconds. Worth a quick look?",
            prospect="Dana Kim",
            company="Apex Dental",
        )
        self.assertTrue(clean["ok"])
        self.assertTrue(clean["passed"])
        self.assertEqual(clean["verdict"], "PASS")
        self.assertEqual(clean["blocks"], [])
        self.assertEqual(clean["warnings"], [])
        self.assertEqual(clean["graveyard_hits"], [])
        self.assertEqual(clean["diff_pattern_hits"], [])

    def test_no_oracle_and_matt_colmia_hard_floor_with_ats_carveout(self) -> None:
        # 1. Direct Oracle company blocks
        r_oracle = self.loop.prefilter_draft(
            "Hi Alex, built a 24/7 intake relay for your clinic ops.",
            prospect="Alex Rivera",
            company="Oracle Health",
        )
        self.assertEqual(r_oracle["verdict"], "BLOCK")
        self.assertFalse(r_oracle["passed"])
        self.assertTrue(any("no_oracle" in b for b in r_oracle["blocks"]))

        # 2. Matt Colmia blocked even under another company or blank company
        r_matt = self.loop.prefilter_draft(
            "Hi Matt, wanted to show you Client Relay 24/7.",
            prospect="Matt Colmia",
            company="Independent Advisory LLC",
        )
        self.assertEqual(r_matt["verdict"], "BLOCK")
        self.assertTrue(any("Matt Colmia" in b for b in r_matt["blocks"]))

        r_matt_body = self.loop.prefilter_draft(
            "Looping in Colmia, Matt on this operational handoff.",
            prospect="Chris Lee",
            company="Northstar Health",
        )
        self.assertEqual(r_matt_body["verdict"], "BLOCK")

        # 3. Oracle email domain blocked
        r_email = self.loop.prefilter_draft(
            "Sending teardown to pat@oracle.com.",
            prospect="Pat",
            company="Acme",
        )
        self.assertEqual(r_email["verdict"], "BLOCK")

        # 4. Carve-out: oraclecloud ATS hosts allowed when employer is NOT Oracle
        r_ucsf = self.loop.prefilter_draft(
            "Hi Jordan, noticed UCSF hiring intake coordinators via UCSF-OracleCloud.",
            prospect="Jordan Patel",
            company="UCSF-OracleCloud",
        )
        self.assertEqual(r_ucsf["verdict"], "PASS", r_ucsf)

        r_jpmc = self.loop.prefilter_draft(
            "Saw the workflow role posted at https://jpmc.fa.oraclecloud.com/hcmUI/CandidateExperience.",
            prospect="Morgan Wu",
            company="JPMorganChase",
        )
        self.assertEqual(r_jpmc["verdict"], "PASS", r_jpmc)

        # 5. Oracle's own oraclecloud ATS or Oracle employer with oraclecloud still blocked
        r_oracle_ats = self.loop.prefilter_draft(
            "Saw posting at https://eeho.fa.us2.oraclecloud.com/hcmUI.",
            prospect="Sam",
            company="Oracle Corporation",
        )
        self.assertEqual(r_oracle_ats["verdict"], "BLOCK")

    def test_banned_slop_words_and_create_deal_block(self) -> None:
        for word in BANNED_WORDS:
            res = self.loop.prefilter_draft(
                f"Hi Taylor, our system helps teams {word} inbound response times.",
                prospect="Taylor",
                company="Summit HVAC",
            )
            self.assertEqual(res["verdict"], "BLOCK", f"Failed to block '{word}'")
            self.assertIn(word, res["banned_words_found"])

        # Inflections caught; lookalikes ("literate", "coracle") allowed
        inflected = self.loop.prefilter_draft(
            "We are leveraging synergies and optimizing workflows.",
            prospect="Taylor",
            company="Summit HVAC",
        )
        self.assertEqual(inflected["verdict"], "BLOCK")
        self.assertEqual(set(inflected["banned_words_found"]), {"leverage", "synergy", "optimize"})

        lookalike = self.loop.prefilter_draft(
            "Our data-literate crew built a wooden coracle for the river festival.",
            prospect="Robin",
            company="River Craft Co",
        )
        self.assertEqual(lookalike["verdict"], "PASS", lookalike)

        # create_deal refuses BLOCK verdicts
        blocked_deal = self.loop.create_deal(
            prospect="Matt Colmia",
            company="Oracle",
            draft_text="Let us unlock synergy together.",
        )
        self.assertFalse(blocked_deal["ok"])
        self.assertTrue(blocked_deal["blocked"])
        self.assertEqual(blocked_deal["prefilter"]["verdict"], "BLOCK")
        self.assertEqual(len(self.loop.list_deals()), 0)

    def test_graveyard_and_gate_d_diffs_prefilter(self) -> None:
        self.state.record_graveyard(
            approach="unsolicited calendly link in cold intro",
            failure_reason="0% reply rate across 40 sends",
            root_cause="premature calendar ask before establishing problem fit",
            never_repeat_rule="Never drop an unsolicited calendly link in first touch",
        )

        gy_hit = self.loop.prefilter_draft(
            "Hi Nina, grab 15 minutes on my calendly link tomorrow to chat.",
            prospect="Nina",
            company="Peak Legal",
        )
        self.assertEqual(gy_hit["verdict"], "BLOCK")
        self.assertGreaterEqual(len(gy_hit["graveyard_hits"]), 1)

        # Create optional gate_d_diffs table and verify frequent rejection tag detection
        conn = self.state.connect()
        conn.execute(
            """
            CREATE TABLE gate_d_diffs (
                draft_id TEXT PRIMARY KEY,
                decision_id TEXT,
                approved INTEGER NOT NULL,
                rejection_reason_tag TEXT
            )
            """
        )
        conn.executemany(
            "INSERT INTO gate_d_diffs (draft_id, decision_id, approved, rejection_reason_tag) VALUES (?, ?, ?, ?)",
            [
                ("d1", "dec-1", 0, "generic_opener"),
                ("d2", "dec-2", 0, "generic_opener"),
                ("d3", "dec-3", 0, "rare_single_tag"),
                ("d4", "dec-4", 1, "approved_note_tag"),
            ],
        )

        warn_res = self.loop.prefilter_draft(
            "Hi Casey, I hope this email finds you well. Saw your clinic expanded to two Denver sites.",
            prospect="Casey",
            company="Mile High Orthodontics",
        )
        self.assertEqual(warn_res["verdict"], "WARN")
        self.assertTrue(warn_res["passed"])
        self.assertEqual(len(warn_res["diff_pattern_hits"]), 1)
        self.assertEqual(warn_res["diff_pattern_hits"][0]["tag"], "generic_opener")

    def test_state_transitions_and_strict_gate_d_hashes(self) -> None:
        draft = "Hi Elena, Client Relay 24/7 captures missed evening calls with signed audit receipts. Worth a 2-min demo?"
        exact_hash = sha256_hex(draft)

        created = self.loop.create_deal(
            prospect="Elena Rostova",
            company="Front Range Plumbing",
            offer="client-relay-247",
            channel="email",
            draft_text=draft,
            template_id="tpl_pain_direct",
            decision_id="dec-elena-1",
        )
        self.assertTrue(created["ok"])
        deal_id = created["deal_id"]
        self.assertEqual(created["state"], "drafted")

        # Cannot skip from drafted -> sent even with a hash
        skip_sent = self.loop.transition(deal_id, "sent", mike_exact_text_hash=exact_hash)
        self.assertFalse(skip_sent["ok"])
        self.assertTrue(skip_sent.get("gate_d_blocked"))

        # Cannot transition to approved without non-empty mike_exact_text_hash
        no_hash = self.loop.transition(deal_id, "approved", mike_exact_text_hash="")
        self.assertFalse(no_hash["ok"])
        self.assertTrue(no_hash.get("gate_d_blocked"))

        none_hash = self.loop.transition(deal_id, "approved", mike_exact_text_hash=None)
        self.assertFalse(none_hash["ok"])

        # Valid approval with exact-text hash
        approved = self.loop.transition(deal_id, "approved", mike_exact_text_hash=exact_hash, notes="Mike Gate-D OK")
        self.assertTrue(approved["ok"])
        self.assertEqual(approved["state"], "approved")

        # Cannot transition approved -> replied (skipping sent)
        skip_replied = self.loop.transition(deal_id, "replied")
        self.assertFalse(skip_replied["ok"])

        # Cannot transition approved -> sent with missing or mismatched hash
        missing_send_hash = self.loop.transition(deal_id, "sent")
        self.assertFalse(missing_send_hash["ok"])
        self.assertTrue(missing_send_hash.get("gate_d_blocked"))

        wrong_send_hash = self.loop.transition(deal_id, "sent", mike_exact_text_hash="tampered_sha256")
        self.assertFalse(wrong_send_hash["ok"])
        self.assertTrue(wrong_send_hash.get("gate_d_blocked"))

        # Valid sent with matching hash -> replied -> met -> invoiced
        sent = self.loop.transition(deal_id, "sent", mike_exact_text_hash=exact_hash)
        self.assertTrue(sent["ok"])
        self.assertEqual(sent["state"], "sent")

        # Cannot jump sent -> invoiced
        self.assertFalse(self.loop.transition(deal_id, "invoiced")["ok"])

        replied = self.loop.transition(deal_id, "replied", notes="Asked for pricing")
        self.assertTrue(replied["ok"])
        met = self.loop.transition(deal_id, "met", notes="20-min live walkthrough")
        self.assertTrue(met["ok"])
        invoiced = self.loop.transition(deal_id, "invoiced", amount_usd=2500.0, notes="Pilot retainer")
        self.assertTrue(invoiced["ok"])
        self.assertEqual(invoiced["deal"]["amount_usd"], 2500.0)

        # Terminal state cannot transition further
        self.assertFalse(self.loop.transition(deal_id, "dead")["ok"])
        self.assertFalse(self.loop.transition(deal_id, "bogus_state")["ok"])

    def test_14_day_cycle_scorecard_continue_kill_and_signed(self) -> None:
        # Empty pilot -> KILL_REVIEW
        empty_sc = self.loop.cycle_scorecard(offer="empty-pilot", cycle_days=14)
        self.assertEqual(empty_sc["status"], "KILL_REVIEW")

        # Stale 15-day pilot with 0 replies/meetings/invoices -> KILL_REVIEW
        stale = self.loop.create_deal(
            prospect="Ben",
            company="Old Town Auto",
            offer="stale-pilot",
            draft_text="Hi Ben, quick note on intake coverage.",
            template_id="tpl_stale",
        )
        stale_id = stale["deal_id"]
        self.loop.transition(stale_id, "approved", mike_exact_text_hash="h_stale")
        self.loop.transition(stale_id, "sent", mike_exact_text_hash="h_stale")
        old_iso = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=15)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        self.state.connect().execute(
            "UPDATE commercial_deals SET created_at = ?, updated_at = ? WHERE deal_id = ?",
            (old_iso, old_iso, stale_id),
        )
        stale_sc = self.loop.cycle_scorecard(offer="stale-pilot", cycle_days=14)
        self.assertEqual(stale_sc["status"], "KILL_REVIEW")

        # Active client-relay-247 pilot: 2 templates, test CONTINUE then SIGNED
        # tpl_winner: 2 sent, 2 replied (1.0 yield), 1 met
        # tpl_loser:  2 sent, 0 replied (0.0 yield), 1 dead
        ids = []
        for idx, (prospect, tpl) in enumerate(
            [
                ("P1", "tpl_winner"),
                ("P2", "tpl_winner"),
                ("P3", "tpl_loser"),
                ("P4", "tpl_loser"),
            ]
        ):
            c = self.loop.create_deal(
                prospect=prospect,
                company=f"Clinic {idx}",
                offer="client-relay-247",
                draft_text=f"Hi {prospect}, fast intake triage for Clinic {idx}.",
                template_id=tpl,
            )
            did = c["deal_id"]
            h = f"hash_{idx}"
            self.loop.transition(did, "approved", mike_exact_text_hash=h)
            self.loop.transition(did, "sent", mike_exact_text_hash=h)
            ids.append(did)

        self.loop.transition(ids[0], "replied")
        self.loop.transition(ids[0], "met")
        self.loop.transition(ids[1], "replied")
        self.loop.transition(ids[3], "dead", notes="Not hiring")

        cont_sc = self.loop.cycle_scorecard(offer="client-relay-247", cycle_days=14)
        self.assertEqual(cont_sc["status"], "CONTINUE")
        self.assertEqual(cont_sc["sent_count"], 4)
        self.assertEqual(cont_sc["replied_count"], 2)
        self.assertAlmostEqual(cont_sc["reply_rate"], 0.5)
        self.assertAlmostEqual(cont_sc["meeting_rate"], 0.25)
        self.assertEqual(cont_sc["dead_count"], 1)
        self.assertEqual(cont_sc["top_template_id"], "tpl_winner")
        self.assertEqual(cont_sc["bottom_template_id"], "tpl_loser")

        # Invoice ids[0] -> status flips to SIGNED with invoiced_revenue
        self.loop.transition(ids[0], "invoiced", amount_usd=3200.0)
        signed_sc = self.loop.cycle_scorecard(offer="client-relay-247", cycle_days=14)
        self.assertEqual(signed_sc["status"], "SIGNED")
        self.assertEqual(signed_sc["invoiced_revenue"], 3200.0)
        self.assertEqual(signed_sc["state_counts"]["invoiced"], 1)
        self.assertEqual(len(self.loop.list_deals(offer="client-relay-247", state_filter="invoiced")), 1)

    def test_outcome_ledger_link_and_event_log_integrity(self) -> None:
        conn = self.state.connect()
        conn.execute(
            """
            CREATE TABLE outcome_ledger (
                decision_id TEXT PRIMARY KEY,
                actual_outcome INTEGER,
                resolved_at TEXT
            )
            """
        )
        conn.execute("INSERT INTO outcome_ledger (decision_id, actual_outcome, resolved_at) VALUES ('dec-link-1', NULL, NULL)")
        deal = self.loop.create_deal(
            prospect="Kira",
            company="Alpine Med",
            draft_text="Hi Kira, fast intake triage for Alpine Med.",
            decision_id="dec-link-1",
        )
        did = deal["deal_id"]
        self.loop.transition(did, "approved", mike_exact_text_hash="h_kira")
        self.loop.transition(did, "sent", mike_exact_text_hash="h_kira")
        self.loop.transition(did, "replied")

        row = conn.execute("SELECT actual_outcome, resolved_at FROM outcome_ledger WHERE decision_id = 'dec-link-1'").fetchone()
        self.assertEqual(row["actual_outcome"], 1)
        self.assertIsNotNone(row["resolved_at"])
        sc = self.loop.cycle_scorecard()
        self.assertEqual(sc["linked_outcomes_count"], 1)
        self.assertTrue(self.state.verify_event_log()["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
