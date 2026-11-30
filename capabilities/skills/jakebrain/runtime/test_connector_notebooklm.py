#!/usr/bin/env python3
"""Tests for connector_notebooklm (temp dirs only; live paths read-only via health())."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from connector_notebooklm import NotebookLMConnector, DEFAULT_NOTEBOOK_ID  # noqa: E402
from state_engine import JakeBrainState  # noqa: E402


class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.c = NotebookLMConnector(registry_path=d / "reg.json", pack_dir=d / "packs")
        self.state = JakeBrainState(data_dir=d / "state")

    def tearDown(self):
        self.state.close()
        self.tmp.cleanup()

    def test_default_notebook_listed(self):
        r = self.c.list_notebooks()
        self.assertEqual(r["notebooks"][0]["notebook_id"], DEFAULT_NOTEBOOK_ID)

    def test_register_persist_update(self):
        r = self.c.register_notebook("abc123", "Test", topic="t", tags=["x", "x"])
        self.assertEqual(r["action"], "created")
        self.assertEqual(r["notebook"]["tags"], ["x"])
        self.assertEqual(self.c.register_notebook("abc123", "T2")["action"], "updated")
        c2 = NotebookLMConnector(registry_path=self.c.registry_path, pack_dir=self.c.pack_dir)
        self.assertEqual(c2.list_notebooks()["count"], 2)
        self.assertFalse(self.c.register_notebook("bad id!", "x")["ok"])
        self.assertFalse(self.c.register_notebook("abcd", "x", url="https://evil.com/")["ok"])

    def test_compile_pack_and_handoff(self):
        r = self.c.compile_source_pack("Daily", [
            {"title": "A", "url": "https://a.example", "content": "hello api_key=SUPERSECRET123"},
            {"title": "B", "content": "world"}])
        self.assertTrue(r["ok"])
        text = Path(r["pack_path"]).read_text()
        self.assertIn("[S1] A", text)
        self.assertIn("## Citations", text)
        self.assertNotIn("SUPERSECRET123", text)
        plan = r["browser_handoff_plan"]
        self.assertEqual(plan["status"], "staged")
        self.assertFalse(plan["auto_execute"])
        self.assertTrue(plan["url"].endswith(DEFAULT_NOTEBOOK_ID))
        self.assertEqual(len(plan["sha256"]), 64)
        self.assertEqual(r["char_count"], len(text))
        self.assertEqual(self.c.list_packs()["count"], 1)

    def test_chunking(self):
        big = [{"title": f"S{i}", "content": ("line of text\n" * 400)} for i in range(5)]
        r = self.c.compile_source_pack("Big", big, max_chars=5000)
        self.assertGreater(r["part_count"], 1)
        for p in r["parts"]:
            self.assertLessEqual(p["char_count"], 5000)
            self.assertTrue(Path(p["path"]).exists())

    def test_empty_sources(self):
        self.assertFalse(self.c.compile_source_pack("x", [])["ok"])

    def test_build_from_jakebrain(self):
        self.state.upsert_entity("project", "notebooklm-connector", {"note": "pricing offer ladder"}, source="t")
        self.state.record_episode("Jake", "decision", "pricing offer ladder chosen")
        self.state.record_graveyard("pricing via discounts", "churn", "cheap anchor", "never discount pricing")
        r = self.c.build_from_jakebrain(self.state, "pricing")
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["counts"], {"semantic": 1, "episodic": 1, "graveyard": 1})
        self.assertFalse(self.c.build_from_jakebrain(self.state, "zzqqxx")["ok"])

    def test_ingest_export(self):
        export = ("# Briefing Doc\nIntro text\n## Key Themes\n- Theme one\n- Theme two\n"
                  "## FAQ\nQ: What is it?\nA: A connector.\n")
        r = self.c.ingest_export(export, DEFAULT_NOTEBOOK_ID, self.state, export_kind="briefing_doc")
        self.assertTrue(r["ok"])
        self.assertEqual(r["section_count"], 3)
        hits = self.state.search_semantic("Theme", limit=5)
        self.assertTrue(any(h["entity_type"] == "notebooklm_section" for h in hits))
        self.assertEqual(self.state.search_episodes("NotebookLM", limit=5)[0]["category"], "notebooklm_ingest")
        f = Path(self.tmp.name) / "audio.md"
        f.write_text("# Audio Overview\nHost: hello world transcript\n")
        r2 = self.c.ingest_export(str(f), DEFAULT_NOTEBOOK_ID, self.state, export_kind="audio_transcript")
        self.assertEqual(r2["provenance"]["source_path"], str(f))
        self.assertFalse(self.c.ingest_export("", DEFAULT_NOTEBOOK_ID, self.state)["ok"])
        self.assertTrue(self.state.verify_event_log()["ok"])

    def test_live_health_readonly(self):
        h = NotebookLMConnector().health()
        self.assertTrue(h["daily_pack_script_exists"])
        self.assertGreaterEqual(h["notebook_count"], 1)
        print("\nLIVE_HEALTH " + json.dumps(h))


if __name__ == "__main__":
    unittest.main(verbosity=2)
