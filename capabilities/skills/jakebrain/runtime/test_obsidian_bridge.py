#!/usr/bin/env python3
"""Unit and read-only live health tests for JakeBrain v60 ObsidianBridge.

All write/ingest tests run strictly inside `tempfile.TemporaryDirectory()` for both
`vault_root` and `JakeBrainState(data_dir=...)` so the production Obsidian vault
and production `state.db` are never modified by unit tests.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
RUNTIME_DIR = Path(__file__).resolve().parent
SKILL_ROOT = RUNTIME_DIR.parent
sys.path.insert(0, str(RUNTIME_DIR))

from obsidian_bridge import (  # noqa: E402
    DEFAULT_VAULT_ROOT,
    ObsidianBridge,
    _atomic_write_inside_jakebrain,
    parse_markdown_note,
    redact_secrets,
)
from state_engine import JakeBrainState  # noqa: E402


class TestObsidianBridge(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tmp.name)
        self.vault_root = self.tmp_path / "TempVault"
        (self.vault_root / ".obsidian").mkdir(parents=True, exist_ok=True)
        # Pre-seed an external folder to prove write confinement leaves it untouched
        (self.vault_root / "Projects").mkdir(parents=True, exist_ok=True)
        self.outside_file = self.vault_root / "CRITICAL_FACTS.md"
        self.outside_file.write_text("# Critical Facts\nDo not touch.\n", encoding="utf-8")

        self.state = JakeBrainState(data_dir=self.tmp_path / "state")
        self.bridge = ObsidianBridge(state=self.state, vault_root=self.vault_root)

    def tearDown(self) -> None:
        self.state.close()
        self.tmp.cleanup()

    def _seed_v60_state(self) -> None:
        # 1. Seed outcome predictions (resolved + active)
        self.state.upsert_entity(
            entity_type="outcome_prediction",
            name="pred-gtm-teaser-01",
            attributes={
                "prediction_id": "pred-gtm-teaser-01",
                "claim": "Buyer-safe teaser converts above 15% reply rate",
                "status": "resolved",
                "p_jake": 0.8,
                "p_twin": 0.5,
                "outcome": 1.0,
            },
            source="test",
        )
        self.state.upsert_entity(
            entity_type="outcome_prediction",
            name="pred-pricing-sprint-02",
            attributes={
                "prediction_id": "pred-pricing-sprint-02",
                "claim": "Tiered recurring retainer closes within 14 days",
                "status": "active",
                "p_jake": 0.7,
                "p_twin": 0.45,
                "outcome": None,
            },
            source="test",
        )

        # 2. Seed Graveyard dead-end
        self.state.record_graveyard(
            approach="Auto-sending unapproved outbound sequence",
            failure_reason="Blocked by Gate-D exact-text approval invariant",
            root_cause="Missing human Gate-D signoff",
            never_repeat_rule="Never dispatch outward messages without Mike's exact-text Gate-D approval",
        )

        # 3. Seed MiroFish forecast
        self.state.upsert_entity(
            entity_type="mirofish_forecast",
            name="mf-sim-denver-service-01",
            attributes={
                "sim_id": "mf-sim-denver-service-01",
                "scenario": "Denver B2B service firm response to free conversion audit teaser",
                "horizon": "30d",
                "expected_impact": "+22% qualified discovery calls when proof precedes CTA",
                "confidence": 0.78,
                "dissent": "Skeptical CFO persona requires hard ROI denominator before booking",
            },
            source="test",
        )

        # 4. Seed Commercial Pipeline deal
        self.state.upsert_entity(
            entity_type="commercial_deal",
            name="deal-acme-01",
            attributes={
                "deal_id": "deal-acme-01",
                "account": "Acme Industrial",
                "stage": "03_Teaser_Drafted",
                "offer": "RIG Conversion & AI Ops System",
                "mrr_usd": 4500,
                "next_gate": "Gate-D Exact-Text Approval",
                "owner": "Jake",
            },
            source="test",
        )

    def test_full_bidirectional_loop_export_ingest_dedup_and_search(self) -> None:
        self._seed_v60_state()

        # Step 1: Health before export
        h_before = self.bridge.health()
        self.assertTrue(h_before["ok"])
        self.assertTrue(h_before["obsidian_config_exists"])
        self.assertFalse(h_before["jakebrain_dir_exists"])

        # Step 2: Export (`sync_to_vault`)
        sync_res = self.bridge.sync_to_vault()
        self.assertTrue(sync_res["ok"])
        self.assertEqual(len(sync_res["files_written"]), 6)
        self.assertEqual(len(sync_res["sha256_manifest"]), 6)

        jb_dir = self.vault_root / "JakeBrain"
        self.assertTrue((jb_dir / "00-JakeBrain-v60-Dashboard.md").is_file())
        self.assertTrue((jb_dir / "01-Outcome-Ledger.md").is_file())
        self.assertTrue((jb_dir / "02-Graveyard-MOC.md").is_file())
        self.assertTrue((jb_dir / "03-MiroFish-Forecasts.md").is_file())
        self.assertTrue((jb_dir / "04-Commercial-Pipeline.md").is_file())
        self.assertTrue((jb_dir / "Inbox" / "README.md").is_file())

        # Verify frontmatter, wikilinks, Brier Skill Score, and SIMULATED_FORECAST tag
        dash_text = (jb_dir / "00-JakeBrain-v60-Dashboard.md").read_text(encoding="utf-8")
        self.assertTrue(dash_text.startswith("---\n"))
        self.assertIn("[[01-Outcome-Ledger]]", dash_text)
        self.assertIn("Brier Skill Score", dash_text)

        ledger_text = (jb_dir / "01-Outcome-Ledger.md").read_text(encoding="utf-8")
        self.assertIn("pred-gtm-teaser-01", ledger_text)
        self.assertIn("0.21", ledger_text)  # skill_delta = (0.5-1)^2 - (0.8-1)^2 = 0.25 - 0.04 = 0.21

        gy_text = (jb_dir / "02-Graveyard-MOC.md").read_text(encoding="utf-8")
        self.assertIn("[!danger]", gy_text)
        self.assertIn("Never dispatch outward messages", gy_text)

        mf_text = (jb_dir / "03-MiroFish-Forecasts.md").read_text(encoding="utf-8")
        self.assertIn("SIMULATED_FORECAST", mf_text)
        self.assertIn("mf-sim-denver-service-01", mf_text)

        comm_text = (jb_dir / "04-Commercial-Pipeline.md").read_text(encoding="utf-8")
        self.assertIn("[[Acme Industrial]]", comm_text)
        self.assertIn("03_Teaser_Drafted", comm_text)

        # Step 3: Drop a note in Inbox with frontmatter, [[wikilinks]], #tags, and a secret to redact
        inbox_note = jb_dir / "Inbox" / "2026-11-26-Field-Intel.md"
        inbox_note.write_text(
            "---\n"
            "id: field-intel-2026-11-26\n"
            "type: field_note\n"
            "tags: [gtm, pricing, inbox-note]\n"
            "---\n\n"
            "# Field Intel on Denver Pricing\n\n"
            "Linked to [[04-Commercial-Pipeline]] and [[Acme Industrial|Acme]].\n"
            "Also see #b2b-pricing and secret api_key=SUPER_SECRET_TOKEN_999999.\n",
            encoding="utf-8",
        )

        # Also add a tagged note outside Inbox to test `scan_tagged=True`
        tagged_note = self.vault_root / "Projects" / "Tagged-Strategy-Note.md"
        tagged_note.write_text(
            "# Tagged Strategy Note\n\n"
            "Sync this into JakeBrain #jakebrain-ingest with link to [[01-Outcome-Ledger]].\n",
            encoding="utf-8",
        )

        # Step 4: Ingest from vault (`ingest_from_vault`)
        ing_res1 = self.bridge.ingest_from_vault(scan_inbox=True, scan_tagged=True, max_files=50)
        self.assertTrue(ing_res1["ok"])
        self.assertEqual(ing_res1["scanned"], 2)
        self.assertEqual(ing_res1["ingested"], 2)
        self.assertEqual(ing_res1["skipped_unchanged"], 0)
        self.assertEqual(ing_res1["edges_added"], 3)  # 2 links in inbox note + 1 link in tagged note

        # Verify entities and secret redaction in state.db
        sem_hits = self.state.search_semantic("Denver Pricing", limit=10)
        self.assertTrue(any(h["name"] == "field-intel-2026-11-26" for h in sem_hits))
        field_entity = next(h for h in sem_hits if h["name"] == "field-intel-2026-11-26")
        self.assertNotIn("SUPER_SECRET_TOKEN_999999", json.dumps(field_entity["attributes"]))
        self.assertEqual(field_entity["attributes"]["evidence_class"], "UNTRUSTED_EVIDENCE")

        # Step 5: Re-ingest without changes -> must deduplicate via SHA-256
        ing_res2 = self.bridge.ingest_from_vault(scan_inbox=True, scan_tagged=True, max_files=50)
        self.assertTrue(ing_res2["ok"])
        self.assertEqual(ing_res2["scanned"], 2)
        self.assertEqual(ing_res2["ingested"], 0)
        self.assertEqual(ing_res2["skipped_unchanged"], 2)
        self.assertEqual(ing_res2["edges_added"], 0)

        # Step 6: Edit inbox note -> must re-ingest and supersede previous version
        inbox_note.write_text(
            inbox_note.read_text(encoding="utf-8") + "\nUpdated with [[03-MiroFish-Forecasts]].\n",
            encoding="utf-8",
        )
        ing_res3 = self.bridge.ingest_from_vault(scan_inbox=True, scan_tagged=True, max_files=50)
        self.assertTrue(ing_res3["ok"])
        self.assertEqual(ing_res3["ingested"], 1)
        self.assertEqual(ing_res3["skipped_unchanged"], 1)
        self.assertEqual(ing_res3["edges_added"], 3)

        history = self.state.get_entity_history("obsidian_note", "field-intel-2026-11-26")
        self.assertEqual(len(history), 2)
        self.assertIsNotNone(history[0]["valid_to"])
        self.assertIsNone(history[1]["valid_to"])

        # Step 7: Search vault (`search_vault`)
        search_res = self.bridge.search_vault("Acme Industrial", limit=5)
        self.assertTrue(search_res["ok"])
        self.assertGreaterEqual(search_res["count"], 2)
        rel_paths = [r["rel_path"] for r in search_res["results"]]
        self.assertIn("JakeBrain/04-Commercial-Pipeline.md", rel_paths)
        self.assertIn("JakeBrain/Inbox/2026-11-26-Field-Intel.md", rel_paths)

        # Verify outside file was never modified
        self.assertEqual(
            self.outside_file.read_text(encoding="utf-8"),
            "# Critical Facts\nDo not touch.\n",
        )
        self.assertTrue(self.state.verify_event_log()["ok"])

    def test_write_confinement_blocks_path_traversal(self) -> None:
        jb_dir = self.vault_root / "JakeBrain"
        jb_dir.mkdir(parents=True, exist_ok=True)
        with self.assertRaises(PermissionError):
            _atomic_write_inside_jakebrain(jb_dir, "../CRITICAL_FACTS.md", "overwrite attempt")

    def test_secret_redaction_and_parser(self) -> None:
        raw = "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9 and sk-1234567890abcdefghijklmnop"
        cleaned = redact_secrets(raw)
        self.assertNotIn("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9", cleaned)
        self.assertNotIn("sk-1234567890abcdefghijklmnop", cleaned)
        parsed = parse_markdown_note("---\nid: n1\ntags: [a, b]\n---\n# Title\nBody [[Link1]] #tag2")
        self.assertEqual(parsed["title"], "Title")
        self.assertEqual(parsed["wikilinks"], ["Link1"])
        self.assertIn("a", parsed["tags"])
        self.assertIn("tag2", parsed["tags"])

    def test_meta_22_markdown_exists_and_valid(self) -> None:
        meta_22 = SKILL_ROOT / "metaskills" / "meta-22-outcome-spine-mirofish-obsidian.md"
        self.assertTrue(meta_22.is_file(), f"Missing {meta_22}")
        content = meta_22.read_text(encoding="utf-8")
        self.assertGreater(len(content), 1500)
        self.assertIn("id: meta-22", content)
        self.assertIn("SIMULATED_FORECAST", content)
        self.assertIn("ObsidianBridge", content)

    def test_live_jakestudio_vault_health_readonly(self) -> None:
        live_bridge = ObsidianBridge(state=None, vault_root=DEFAULT_VAULT_ROOT)
        h = live_bridge.health()
        self.assertTrue(h["ok"], f"Live vault health failed: {h}")
        self.assertTrue(h["vault_exists"])
        self.assertTrue(h["obsidian_config_exists"])
        self.assertGreater(h["note_count"], 50)
        print("\nLIVE_VAULT_HEALTH " + json.dumps(h))


if __name__ == "__main__":
    unittest.main(verbosity=2)
