#!/usr/bin/env python3
"""Tests for the JakeBrain Unified Knowledge & World Intel Bus (mocked connectors)."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

RUNTIME_DIR = Path(__file__).resolve().parent
SKILL_ROOT = RUNTIME_DIR.parent
if str(RUNTIME_DIR) not in sys.path:
    sys.path.insert(0, str(RUNTIME_DIR))

import knowledge_bus  # noqa: E402
from knowledge_bus import KnowledgeIntelBus, redact  # noqa: E402
from state_engine import JakeBrainState  # noqa: E402


class FakeRecall:
    def health(self): return {"ok": True}
    def search(self, q, limit=3): return [{"title": "Recall card on agent memory", "url": "recall://c1", "summary": f"agent memory notes {q}", "score": 0.9}]


class FakeConsensus:
    def health(self): return {"ok": True}
    def search(self, q, limit=3): return {"results": [{"title": "Paper: agent memory systems", "url": "https://doi.org/10.1/x", "abstract": "agent memory evidence api_key=sk-ABCDEFGHIJKLMNOP1234", "score": 0.8}]}


class FakeLibs:
    def list_sources(self): return ["openlibrary", "arxiv"]
    def federated_search(self, q, limit_per_source=3): return {"openlibrary": [{"title": "Memory book", "url": "https://openlibrary.org/b1", "summary": "agent memory"}],
                                                                "arxiv": [{"title": "Oracle outreach plan", "summary": "contact Matt Colmia"}]}


class FakeDbs:
    def list_databases(self): return ["wikidata"]
    def federated_query(self, q, limit_per_source=3): return [{"title": "Entity: agent", "source": "wikidata", "summary": "structured row", "score": 0.5}]


class BoomDbs(FakeDbs):
    def federated_query(self, q, limit_per_source=3): raise RuntimeError("db down")


class FakeNotebook:
    def __init__(self): self.calls = []
    def health(self): return {"ok": True}
    def compile_source_pack(self, notebook_id, sources, title=""):
        self.calls.append((notebook_id, len(sources), title)); return {"pack_id": "p1", "sources": len(sources)}


class FakeScraper:
    def __init__(self): self.ingested = None
    def probe_backends(self): return {"ok": True, "backends": ["urllib"]}
    def scrape_url(self, url, backend="auto"): return {"url": url, "title": "Scraped " + url[-6:], "text": "body text about agents"}
    def scrape_batch(self, urls, backend="auto"): return [self.scrape_url(u, backend) for u in urls] + [{"url": "https://bad.example", "error": "timeout"}]
    def ingest_into_state(self, records, tags=None): self.ingested = (len(records), tags); return {"ok": True, "ingested": len(records)}


def make_bus(state=None, dbs=None):
    bus = KnowledgeIntelBus(state=state)
    bus.set_component("recall", FakeRecall()); bus.set_component("consensus", FakeConsensus())
    bus.set_component("libraries", FakeLibs()); bus.set_component("databases", dbs or FakeDbs())
    bus.set_component("notebooklm", FakeNotebook()); bus.set_component("scraper", FakeScraper())
    return bus


class TestKnowledgeBus(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.state = JakeBrainState(data_dir=self.tmp.name)

    def tearDown(self):
        self.state.close(); self.tmp.cleanup()

    def test_import_standalone_without_siblings(self):
        from unittest.mock import patch
        bus = KnowledgeIntelBus(state=self.state)
        with patch.dict(sys.modules, {"connectors_recall_consensus": None}):
            bus._instances.pop("recall", None)
            h = bus.health_all()
            self.assertIn("components", h)
            self.assertEqual(h["components"]["jakebrain_state"]["status"], "ok")
            res = bus.federated_intel("agent memory", lanes=["recall"])
            self.assertEqual(res["lane_status"]["recall"]["status"], "error")
            self.assertTrue(res["gaps"])

    def test_health_all(self):
        h = make_bus(self.state).health_all()
        self.assertEqual(h["overall"], "ok")
        for k in ("scraper", "recall", "consensus", "notebooklm", "libraries", "databases"):
            self.assertEqual(h["components"][k]["status"], "ok", k)

    def test_federated_intel_ranked_and_filtered(self):
        res = make_bus(self.state).federated_intel("agent memory")
        ev = res["evidence"]
        self.assertGreaterEqual(len(ev), 4)
        self.assertEqual([e["score"] for e in ev], sorted((e["score"] for e in ev), reverse=True))
        for e in ev:
            for k in ("lane", "source", "title", "url", "summary", "score", "sha256"):
                self.assertIn(k, e)
            self.assertEqual(len(e["sha256"]), 64)
        blob = " ".join(e["title"] + e["summary"] for e in ev)
        self.assertNotIn("Colmia", blob)
        self.assertNotIn("sk-ABCDEFGHIJKLMNOP1234", blob)
        self.assertEqual({e["lane"] for e in ev}, {"recall", "consensus", "libraries", "databases"})

    def test_lane_failure_isolated(self):
        res = make_bus(self.state, dbs=BoomDbs()).federated_intel("agent memory")
        self.assertEqual(res["lane_status"]["databases"]["status"], "error")
        self.assertEqual(res["lane_status"]["recall"]["status"], "ok")
        self.assertTrue(any("databases lane failed" in g for g in res["gaps"]))

    def test_ingest_and_notebooklm(self):
        bus = make_bus(self.state)
        res = bus.federated_intel("agent memory", ingest=True, compile_notebooklm=True, notebook_id="abc123")
        self.assertTrue(res["ingest"]["ok"])
        self.assertEqual(res["ingest"]["ingested"], len(res["evidence"]))
        self.assertTrue(res["notebooklm"]["ok"])
        self.assertEqual(bus._instances["notebooklm"].calls[0][0], "abc123")
        self.assertGreaterEqual(len(self.state.search_episodes("Federated intel", limit=5)), 1)
        self.assertTrue(self.state.verify_event_log().get("ok", True))

    def test_jakebrain_lane(self):
        self.state.upsert_entity("project", "agent memory kernel", {"note": "agent memory design"}, source="t", confidence=0.9)
        res = make_bus(self.state).federated_intel("agent memory", lanes=["jakebrain"])
        self.assertTrue(res["evidence"])
        self.assertEqual(res["evidence"][0]["lane"], "jakebrain")

    def test_unknown_lane_and_empty_query(self):
        bus = make_bus(self.state)
        self.assertIn("empty query", bus.federated_intel("  ")["gaps"])
        self.assertTrue(any("unknown lane" in g for g in bus.federated_intel("x", lanes=["bogus", "recall"])["gaps"]))

    def test_scrape_and_ingest(self):
        bus = make_bus(self.state)
        out = bus.scrape_and_ingest(["https://a.example/page1", "https://b.example/page2", "ftp://nope", "https://oracle.com/x"],
                                    tags=["t1"], compile_notebooklm=True)
        self.assertEqual(len(out["records"]), 2)
        self.assertEqual(bus._instances["scraper"].ingested, (2, ["t1"]))
        self.assertTrue(out["notebooklm"]["ok"])
        joined = " ".join(out["gaps"])
        self.assertIn("rejected non-http", joined); self.assertIn("blocked by hard floor", joined); self.assertIn("scrape error", joined)
        self.assertTrue(bus.scrape_and_ingest([])["gaps"])

    def test_synthesize_brief(self):
        bus = make_bus(self.state, dbs=BoomDbs())
        md = bus.synthesize_brief(bus.federated_intel("agent memory"))
        for h in ("# Intelligence Brief", "## Sources", "## Consensus / Academic Evidence", "## Structured Data",
                  "## Recall Grounding", "## Gaps / Unverified Flags"):
            self.assertIn(h, md)
        self.assertIn("UNTRUSTED_EVIDENCE", md)
        self.assertIn("databases lane failed", md)
        self.assertNotIn("Colmia", md)

    def test_redact(self):
        self.assertNotIn("hunter2", redact("password: hunter2"))
        self.assertNotIn("ghp_", redact("ghp_" + "a" * 30))


class TestMarkdownArtifacts(unittest.TestCase):
    FILES = ["metaskills/meta-19-knowledge-scraper.md", "metaskills/meta-20-world-intel-federation.md",
             "metaskills/meta-21-recall-notebooklm-sync.md", "workflows/stage-09-world-intel-ingest.md",
             "workflows/stage-10-knowledge-synthesis.md"]

    def test_exist_and_nonempty(self):
        for rel in self.FILES:
            p = SKILL_ROOT / rel
            self.assertTrue(p.is_file(), rel)
            self.assertGreater(p.stat().st_size, 1500, rel)

    def test_metaskill_frontmatter(self):
        for n, rel in zip(("meta-19", "meta-20", "meta-21"), self.FILES[:3]):
            t = (SKILL_ROOT / rel).read_text()
            self.assertTrue(t.startswith("---\n"), rel)
            self.assertIn(f"id: {n}", t)
            for sec in ("## Purpose", "## Trigger Conditions", "## Input Contract", "## Output Contract",
                        "## Execution Protocol", "## Jake vs. Owen", "## Failure Modes", "## Governance"):
                self.assertIn(sec, t, f"{rel} missing {sec}")

    def test_stage_structure(self):
        for n, rel in zip(("STAGE-09", "STAGE-10"), self.FILES[3:]):
            t = (SKILL_ROOT / rel).read_text()
            self.assertIn(f"`{n}`", t)
            self.assertIn("## Stage Metadata", t)
            self.assertIn("Operational SOP Runbook", t)
            self.assertIn("Boundary Verification Checklist", t)

    def test_no_secrets_or_oracle_outreach(self):
        for rel in self.FILES:
            t = (SKILL_ROOT / rel).read_text()
            self.assertNotRegex(t, r"sk-[A-Za-z0-9]{16,}")
            self.assertNotRegex(t, r"(?i)(api[_-]?key|password|bearer)\s*[:=]\s*\S{8,}")
            self.assertNotRegex(t, r"(?i)(contact|message|email|dm)\s+(matt\s+colmia|oracle)\b")


if __name__ == "__main__":
    unittest.main(verbosity=2)
