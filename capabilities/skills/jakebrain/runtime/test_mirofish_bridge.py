"""Tests for MiroFishBridge: health, seed, live (mocked HTTP) + fallback, calibration, persistence."""
import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mirofish_bridge import MAX_ROUNDS_CAP, MiroFishBridge  # noqa: E402
from state_engine import JakeBrainState  # noqa: E402

FAKE_ZEP = "zep_SECRET_DO_NOT_LEAK_123"
FAKE_LLM = "llm_SECRET_DO_NOT_LEAK_456"
GOOD = dict(
    title="Fixed-price AI ops pilot",
    proposal=("Offer a 4 week pilot for $4,500 that delivers one automated workflow with a receipt and a "
              "case study metric, scope limited to one team, deliver within 30 days with proof of result."),
    target_audience="Denver service firm owners with 10 to 50 staff",
    desired_impact="Book 3 paid pilots within 60 days",
)


class MockMiroFish(BaseHTTPRequestHandler):
    calls = []
    start_body = None

    def log_message(self, *a):
        pass

    def _send(self, obj, code=200):
        raw = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n) if n else b""

    def do_GET(self):
        MockMiroFish.calls.append(("GET", self.path))
        if self.path == "/health":
            return self._send({"status": "ok"})
        if self.path.startswith("/api/graph/task/"):
            return self._send({"success": True, "data": {"status": "completed"}})
        if self.path.endswith("/run-status"):
            return self._send({"success": True, "data": {"status": "completed"}})
        if self.path.endswith("/sections"):
            return self._send({"success": True, "data": {"sections": [
                {"content": "Stakeholders adopt and trust the pilot; strong positive engagement and support."}]}})
        self._send({"success": False, "error": "nf"}, 404)

    def do_POST(self):
        raw = self._body()
        MockMiroFish.calls.append(("POST", self.path))
        if self.path == "/api/graph/ontology/generate":
            assert b"multipart/form-data" in self.headers.get("Content-Type", "").encode()
            return self._send({"success": True, "data": {"project_id": "proj_1"}})
        body = json.loads(raw or b"{}")
        if self.path == "/api/graph/build":
            return self._send({"success": True, "data": {"task_id": "t1"}})
        if self.path == "/api/simulation/create":
            return self._send({"success": True, "data": {"simulation_id": "sim_1"}})
        if self.path == "/api/simulation/prepare":
            return self._send({"success": True, "data": {"already_prepared": True}})
        if self.path == "/api/simulation/start":
            MockMiroFish.start_body = body
            return self._send({"success": True, "data": {"runner_status": "running"}})
        if self.path == "/api/report/generate":
            return self._send({"success": True, "data": {"report_id": "rep_1", "already_generated": True}})
        self._send({"success": False, "error": "nf"}, 404)


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.repo = root / "MiroFish"
        self.repo.mkdir()
        (self.repo / ".env").write_text(f"LLM_API_KEY={FAKE_LLM}\nZEP_API_KEY={FAKE_ZEP}\nFLASK_PORT=5001\n")
        self.state = JakeBrainState(data_dir=root / "jb")
        MockMiroFish.calls = []
        MockMiroFish.start_body = None

    def tearDown(self):
        self.state.close()
        self.tmp.cleanup()

    def dead_bridge(self):
        return MiroFishBridge(self.state, backend_url="http://127.0.0.1:1", repo_dir=self.repo)

    def with_server(self):
        srv = HTTPServer(("127.0.0.1", 0), MockMiroFish)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        b = MiroFishBridge(self.state, backend_url=f"http://127.0.0.1:{srv.server_address[1]}", repo_dir=self.repo)
        b.poll_interval = 0.01
        return b

    def test_health_no_secret_leak(self):
        h = self.dead_bridge().health()
        blob = json.dumps(h)
        self.assertNotIn(FAKE_ZEP, blob)
        self.assertNotIn(FAKE_LLM, blob)
        self.assertTrue(h["repo_present"] and h["env_file_present"])
        self.assertEqual(h["keys_present"], {"ZEP_API_KEY": True, "LLM_API_KEY": True})
        self.assertFalse(h["backend_reachable"])
        self.assertEqual(h["mode_if_run_now"], "local_impact_rehearsal")
        self.assertEqual(h["simulation_count"], 0)

    def test_health_live_and_missing_keys(self):
        b = self.with_server()
        self.assertTrue(b.health()["live_ready"])
        (self.repo / ".env").write_text("ZEP_API_KEY=\nLLM_API_KEY=x\n")
        h = b.health()
        self.assertTrue(h["backend_reachable"])
        self.assertFalse(h["live_ready"])
        self.assertEqual(h["mode_if_run_now"], "local_impact_rehearsal")

    def test_build_seed(self):
        b = self.dead_bridge()
        s = b.build_scenario_seed(GOOD["title"], GOOD["proposal"], GOOD["target_audience"],
                                  GOOD["desired_impact"], constraints=["no outward send"],
                                  out_dir=Path(self.tmp.name) / "seeds")
        self.assertTrue(Path(s["seed_path"]).is_file() and Path(s["spec_path"]).is_file())
        import hashlib
        self.assertEqual(s["seed_sha256"], hashlib.sha256(Path(s["seed_path"]).read_bytes()).hexdigest())
        spec = json.loads(Path(s["spec_path"]).read_text())
        self.assertEqual(spec["evidence_class"], "SIMULATED_FORECAST")
        self.assertTrue(spec["not_real_world_fact"])
        self.assertIn("no outward send", Path(s["seed_path"]).read_text())
        self.assertEqual(len(spec["stakeholders"]), 5)

    def test_predict_local_fallback_and_persistence(self):
        b = self.dead_bridge()
        r = b.predict_impact(**GOOD, max_rounds=500)
        self.assertTrue(r["ok"])
        self.assertEqual(r["mode"], "local_impact_rehearsal")
        self.assertEqual(r["evidence_class"], "SIMULATED_FORECAST")
        self.assertIs(r["not_real_world_fact"], True)
        self.assertLessEqual(r["max_rounds"], MAX_ROUNDS_CAP)
        self.assertIn(r["impact_verdict"], ("HIGH_IMPACT", "MIXED_IMPACT", "LOW_IMPACT_REVISE"))
        self.assertEqual(len(r["stakeholder_reactions"]), 5)
        self.assertIn("start_live_command", r)
        self.assertTrue(Path(r["seed_path"]).is_file())
        self.assertNotIn(FAKE_ZEP, json.dumps(r))
        row = self.state.connect().execute("SELECT * FROM mirofish_simulations WHERE sim_id=?", (r["sim_id"],)).fetchone()
        self.assertEqual(row["evidence_class"], "SIMULATED_FORECAST")
        self.assertEqual(row["mode"], "local_impact_rehearsal")
        self.assertEqual(b.health()["simulation_count"], 1)
        self.assertEqual(len(b.list_simulations()), 1)
        self.assertTrue(self.state.search_episodes("SIMULATED_FORECAST"))
        self.assertTrue(self.state.verify_event_log()["ok"])
        self.assertIn("mirofish.prediction", self.state.events_path.read_text())

    def test_rehearsal_discriminates(self):
        b = self.dead_bridge()
        good = b.predict_impact(**GOOD, prefer_live=False)
        bad = b.predict_impact("Revolutionary game-changing AI", "guaranteed 10x disrupt unlock synergy, send email "
                               "and post on linkedin to everyone, unlimited custom bespoke 24/7", "", "win",
                               prefer_live=False)
        self.assertGreater(good["predicted_probability"], bad["predicted_probability"])
        self.assertEqual(bad["impact_verdict"], "LOW_IMPACT_REVISE")
        self.assertTrue(bad["failure_modes"] and bad["adjustments"])

    def test_predict_live_mocked(self):
        b = self.with_server()
        r = b.predict_impact(**GOOD, max_rounds=99)
        self.assertEqual(r["mode"], "live_mirofish")
        self.assertEqual(r["evidence_class"], "SIMULATED_FORECAST")
        self.assertIs(r["not_real_world_fact"], True)
        self.assertEqual(MockMiroFish.start_body["max_rounds"], MAX_ROUNDS_CAP)
        self.assertEqual(r["mirofish"]["mirofish_simulation_id"], "sim_1")
        paths = [p for _, p in MockMiroFish.calls]
        for p in ("/api/graph/ontology/generate", "/api/graph/build", "/api/simulation/create",
                  "/api/simulation/prepare", "/api/simulation/start", "/api/report/generate"):
            self.assertIn(p, paths)
        row = self.state.connect().execute("SELECT mirofish_simulation_id, mode FROM mirofish_simulations").fetchone()
        self.assertEqual((row[0], row[1]), ("sim_1", "live_mirofish"))

    def test_live_failure_falls_back(self):
        b = self.with_server()
        b.http_timeout = 2
        orig = b._run_live
        b._run_live = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom"))
        r = b.predict_impact(**GOOD)
        self.assertEqual(r["mode"], "local_impact_rehearsal")
        self.assertIn("boom", r["live_fallback_reason"])
        b._run_live = orig

    def test_register_outcome_with_ledger(self):
        b = self.dead_bridge()
        self.state.connect().execute(
            "CREATE TABLE outcome_ledger (id INTEGER PRIMARY KEY, decision_id TEXT, claim TEXT, "
            "predicted_probability REAL, deadline TEXT, source TEXT, created_at TEXT, status TEXT)")
        r = b.predict_impact(**GOOD, register_outcome_prediction=True, deadline="2026-12-31")
        self.assertTrue(r["decision_id"].startswith("mirofish:"))
        row = self.state.connect().execute("SELECT * FROM outcome_ledger").fetchone()
        self.assertEqual(row["decision_id"], r["decision_id"])
        self.assertAlmostEqual(row["predicted_probability"], r["predicted_probability"])
        self.assertIn("SIMULATED_FORECAST", row["claim"])

    def test_register_outcome_without_ledger_still_links(self):
        r = self.dead_bridge().predict_impact(**GOOD, register_outcome_prediction=True)
        self.assertTrue(r["decision_id"])
        self.assertIn("mirofish.outcome_prediction_pending", self.state.events_path.read_text())

    def test_compare_to_reality(self):
        b = self.dead_bridge()
        r = b.predict_impact(**GOOD)
        p = r["predicted_probability"]
        c = b.compare_to_reality(r["sim_id"], 1, notes="closed 2 of 3")
        self.assertTrue(c["ok"])
        self.assertAlmostEqual(c["calibration_error"], (p - 1) ** 2, places=5)
        row = self.state.connect().execute(
            "SELECT actual_outcome, calibration_error, resolved_at FROM mirofish_simulations").fetchone()
        self.assertEqual(row[0], 1)
        self.assertIsNotNone(row[2])
        self.assertTrue(self.state.search_episodes("calibration"))
        self.assertFalse(b.compare_to_reality("nope", 1)["ok"])
        self.assertFalse(b.compare_to_reality(r["sim_id"], 5)["ok"])
        self.assertTrue(self.state.verify_event_log()["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
