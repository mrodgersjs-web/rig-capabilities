#!/usr/bin/env python3
"""Comprehensive Automated Test Suite for JakeBrain Phase 4 Runtime.

Covers:
1. Isolated unit & integration tests across all modules using temporary JAKEBRAIN_DATA_DIR
2. Gate-D safety, secret hygiene (0600 stat-only), contradiction provenance, DLQ, Circuit Breakers
3. Council (18) + Roast Room (7) discovery, red-team brief generation, tallying & render-room.mjs check
4. BAMA CLI exit codes (0/1/2/3/4), MCP stdio JSON-RPC, and install-daemon.sh dry-run/isolated staging
5. Live production smoke tests against /Users/rig128gb/.aside/u/0/data/jakebrain/state.db
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RUNTIME_DIR = Path(__file__).resolve().parent
SKILL_ROOT = RUNTIME_DIR.parent
CANONICAL_RULES = SKILL_ROOT / "rules" / "learned-heuristics.json"
LIVE_DATA_DIR = Path("/Users/rig128gb/.aside/u/0/data/jakebrain")
RENDER_ROOM_MJS = Path("/Users/rig128gb/.aside/u/0/skill-library/roast-room/scripts/render-room.mjs")

if str(RUNTIME_DIR) not in sys.path:
    sys.path.insert(0, str(RUNTIME_DIR))

from council_swarm import CouncilSwarm  # noqa: E402
from daemon import run_watchdog_cycle  # noqa: E402
from owen_bridge import GateDBlockError, OwenBridge  # noqa: E402
from self_healer import SelfHealer  # noqa: E402
from self_learner import REQUIRED_HEURISTIC_FIELDS, SelfLearner  # noqa: E402
from state_engine import JakeBrainState, REQUIRED_TABLES  # noqa: E402


class IsolatedRuntimeTestCase(unittest.TestCase):
    """Base test case providing a clean temporary JAKEBRAIN_DATA_DIR per test."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="jakebrain_test_")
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


class TestStateEngine(IsolatedRuntimeTestCase):
    def test_wal_schema_and_hash_chained_event_log(self) -> None:
        conn = self.state.connect()
        jmode = str(conn.execute("PRAGMA journal_mode;").fetchone()[0]).lower()
        fk = int(conn.execute("PRAGMA foreign_keys;").fetchone()[0])
        self.assertEqual(jmode, "wal")
        self.assertEqual(fk, 1)

        tables = {
            r[0]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type IN ('table', 'view')").fetchall()
        }
        for req in REQUIRED_TABLES:
            self.assertIn(req, tables)

        self.state.append_event("test.one", {"k": 1}, actor="tester")
        self.state.append_event("test.two", {"k": 2}, actor="tester")
        chain = self.state.verify_event_log()
        self.assertTrue(chain["ok"])
        self.assertGreaterEqual(chain["events"], 3)

    def test_tier1_working_memory_ttl_and_queues(self) -> None:
        self.state.set_working_memory("focus", {"goal": "phase4"}, namespace="session", ttl_sec=3600)
        got = self.state.get_working_memory("focus", namespace="session")
        self.assertIsNotNone(got)
        self.assertEqual(got["payload"]["goal"], "phase4")  # type: ignore[index]

        # Expired entry auto-prunes
        past_iso = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=120)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        self.state.connect().execute(
            "INSERT INTO working_memory (key, namespace, payload_json, owner, updated_at, ttl_sec) VALUES (?, ?, ?, ?, ?, ?)",
            ("stale", "session", '{"x":1}', "Jake", past_iso, 10),
        )
        self.assertIsNone(self.state.get_working_memory("stale", namespace="session"))

        q_item = self.state.enqueue_jake_to_owen("task-101", "Plan", {"summary": "stage plan"}, priority=2)
        self.assertEqual(q_item["status"], "staged")
        staged = self.state.list_jake_to_owen(status="staged")
        self.assertEqual(len(staged), 1)

        tel1 = self.state.record_owen_telemetry(401, "task-101", "inbox_message", {"body": "status update"}, verified_on_rig96gb=False)
        self.assertFalse(tel1["verified_on_rig96gb"])
        tel2 = self.state.record_owen_telemetry(401, "task-101", "verified_run", {"body": "wf receipt"}, verified_on_rig96gb=True)
        self.assertEqual(tel1["id"], tel2["id"])
        self.assertTrue(tel2["verified_on_rig96gb"])

    def test_tier2_episodic_and_graveyard_fts5_with_special_chars(self) -> None:
        self.state.record_episode(
            actor="Jake",
            category="deploy",
            summary="Gate-D blocked premature jake-owen send on ch_1m78pfsw0vy2sqpbf",
            payload={"channel": "autark"},
            outcome_score=0.95,
            tags=["gate-d", "owen"],
        )
        # Punctuation, hyphens, colons must not break FTS5 MATCH
        hits = self.state.search_episodes("Gate-D: jake-owen? (ch_1m78pfsw0vy2sqpbf)")
        self.assertEqual(len(hits), 1)
        self.assertIn("Gate-D", hits[0]["summary"])

        g1 = self.state.record_graveyard(
            approach="Direct launchctl load during build",
            failure_reason="Violated inward-only build rule",
            root_cause="Missing --dry-run default",
            never_repeat_rule="Default install-daemon.sh to --dry-run",
        )
        g2 = self.state.record_graveyard(
            approach="Direct launchctl load during build",
            failure_reason="Violated inward-only build rule",
            root_cause="Missing --dry-run default",
            never_repeat_rule="Default install-daemon.sh to --dry-run",
        )
        self.assertEqual(g1["fingerprint"], g2["fingerprint"])
        self.assertEqual(g2["hits"], 2)

        ghits = self.state.search_graveyard("install-daemon.sh --dry-run")
        self.assertEqual(len(ghits), 1)
        self.assertEqual(ghits[0]["hits"], 2)

    def test_tier3_semantic_contradiction_supersedes_with_provenance(self) -> None:
        v1 = self.state.resolve_contradiction(
            entity_type="host",
            name="rig96gb",
            new_attributes={"role": "hermes-gateway", "status": "degraded"},
            source="probe@2026-11-18",
            valid_from="2026-11-18T10:00:00Z",
        )
        self.assertEqual(v1["action"], "created")

        # Idempotent re-assertion of identical fact
        v1_dup = self.state.resolve_contradiction(
            entity_type="host",
            name="rig96gb",
            new_attributes={"role": "hermes-gateway", "status": "degraded"},
            source="probe@2026-11-18",
            confidence=1.0,
        )
        self.assertEqual(v1_dup["action"], "unchanged")
        self.assertEqual(v1_dup["id"], v1["id"])

        # Contradictory update supersedes v1 without deleting history
        v2 = self.state.resolve_contradiction(
            entity_type="host",
            name="rig96gb",
            new_attributes={"role": "hermes-gateway", "status": "healthy"},
            source="probe@2026-11-19",
            valid_from="2026-11-19T12:00:00Z",
        )
        self.assertEqual(v2["action"], "superseded")
        self.assertEqual(v2["superseded_ids"], [v1["id"]])

        history = self.state.get_entity_history("host", "rig96gb")
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["valid_to"], "2026-11-19T12:00:00Z")
        self.assertIsNone(history[1]["valid_to"])
        self.assertEqual(history[1]["attributes"]["status"], "healthy")

        active_hits = self.state.search_semantic("rig96gb", active_only=True)
        self.assertEqual(len(active_hits), 1)
        self.assertEqual(active_hits[0]["id"], v2["id"])

        edges = self.state.connect().execute(
            "SELECT * FROM semantic_edges WHERE src_id = ? AND relation = 'supersedes'",
            (v2["id"],),
        ).fetchall()
        self.assertEqual(len(edges), 1)
        self.assertEqual(edges[0]["dst_id"], v1["id"])

    def test_tier4_procedural_checkpoints_and_hydration(self) -> None:
        synced = self.state.refresh_procedural_skills_from_disk()
        self.assertGreaterEqual(synced["synced"], 70)

        updated = self.state.record_skill_outcome("jakebrain", success=True)
        self.assertIsNotNone(updated)
        self.assertEqual(updated["success_count"], 1)  # type: ignore[index]

        cp = self.state.save_checkpoint(
            task_id="jb-slice-3",
            current_step=42,
            stage=4,
            status="in_progress",
            title="Build durable runtime",
            owner="Jake",
        )
        self.assertEqual(cp["current_step"], 42)
        with self.assertRaises(ValueError):
            self.state.save_checkpoint("bad", current_step=99, stage=1, status="in_progress")
        with self.assertRaises(ValueError):
            self.state.save_checkpoint("bad", current_step=1, stage=9, status="in_progress")

        hyd = self.state.hydrate_context(query="Build durable runtime", limit=5)
        self.assertEqual(len(hyd["active_checkpoints"]), 1)


class TestSelfHealer(IsolatedRuntimeTestCase):
    def test_circuit_breaker_lifecycle_and_backoff(self) -> None:
        healer = SelfHealer(self.state, failure_threshold=2, default_cooldown_sec=30)
        self.assertTrue(healer.allow_request("autark_rpc"))

        b1 = healer.record_failure("autark_rpc", "conn refused 1")
        self.assertEqual(b1["state"], "CLOSED")
        t_open = dt.datetime(2026, 11, 19, 12, 0, 0, tzinfo=dt.timezone.utc)
        b2 = healer.record_failure(
            "autark_rpc",
            "conn refused 2",
            now_iso=t_open.isoformat().replace("+00:00", "Z"),
        )
        self.assertEqual(b2["state"], "OPEN")
        self.assertFalse(healer.allow_request("autark_rpc", now_dt=t_open + dt.timedelta(seconds=10)))

        # Cooldown elapsed -> HALF_OPEN
        self.assertTrue(healer.allow_request("autark_rpc", now_dt=t_open + dt.timedelta(seconds=35)))
        b_half = self.state.get_circuit_breaker("autark_rpc")
        self.assertEqual(b_half["state"], "HALF_OPEN")  # type: ignore[index]

        # Probe pass -> CLOSED
        b_closed = healer.record_success("autark_rpc")
        self.assertEqual(b_closed["state"], "CLOSED")
        self.assertEqual(b_closed["failure_count"], 0)

        # Backoff bounds
        d0 = SelfHealer.compute_backoff(0, base_delay=1.0, max_delay=10.0, jitter_ratio=0.2, seed=7)
        d5 = SelfHealer.compute_backoff(5, base_delay=1.0, max_delay=10.0, jitter_ratio=0.2, seed=7)
        self.assertTrue(0.8 <= d0 <= 1.2)
        self.assertTrue(8.0 <= d5 <= 10.0)

    def test_dlq_replay_and_stale_lock_cleanup(self) -> None:
        healer = SelfHealer(self.state)
        healer.enqueue_dlq("jake_to_owen_queue", "task-dlq-1", {"task_id": "task-dlq-1", "contract_type": "Plan"}, "timeout")
        healer.enqueue_dlq("jake_to_owen_queue", "task-dlq-exhausted", {"task_id": "task-dlq-exhausted"}, "fatal", retry_count=3)

        dry = healer.replay_dlq(dry_run=True, max_retries=3)
        self.assertEqual(len(dry["planned_replay_ids"]), 1)
        self.assertEqual(len(self.state.list_jake_to_owen()), 0)

        live = healer.replay_dlq(dry_run=False, max_retries=3)
        self.assertEqual(len(live["replayed_ids"]), 1)
        self.assertEqual(len(live["exhausted_ids"]), 1)
        self.assertEqual(len(self.state.list_jake_to_owen(status="staged")), 1)

        # Stale lock with dead PID
        lock_file = self.tmp_path / "worker.lock"
        lock_file.write_text("99999999\n", encoding="utf-8")
        p_dry = healer.probe_stale_locks(dry_run=True)
        self.assertEqual(len(p_dry["stale_locks"]), 1)
        self.assertTrue(lock_file.exists())

        p_clean = healer.probe_stale_locks(dry_run=False)
        self.assertEqual(len(p_clean["removed_locks"]), 1)
        self.assertFalse(lock_file.exists())

        cycle = healer.heal_cycle(dry_run=True)
        self.assertTrue(cycle["ok"])


class TestSelfLearner(IsolatedRuntimeTestCase):
    def test_seeded_rules_and_atomic_postmortem_learning(self) -> None:
        canonical_before = CANONICAL_RULES.read_text(encoding="utf-8")
        learner = SelfLearner(self.state)
        rules = learner.load_heuristics()
        self.assertGreaterEqual(len(rules), 12)
        for r in rules:
            for field in REQUIRED_HEURISTIC_FIELDS:
                self.assertIn(field, r)

        # Query ranking check
        oracle_top = learner.top_heuristics("should we apply to oracle recruiter?", limit=3)
        self.assertEqual(oracle_top[0]["id"], "lh-no-oracle-floor")

        res = learner.record_postmortem(
            kind="correction",
            summary="Used unquoted FTS5 hyphenated query",
            root_cause="Raw '-' parsed as column negation in SQLite FTS5",
            rule_text="Sanitize user text into quoted token prefix terms before FTS5 MATCH.",
            source="unit-test",
        )
        self.assertTrue(res["heuristic"]["id"].startswith("lh-"))
        self.assertEqual(len(self.state.list_graveyard()), 1)
        self.assertEqual(len(self.state.search_episodes("FTS5")), 1)

        # Canonical repo file was NOT dirtied by isolated test
        self.assertEqual(CANONICAL_RULES.read_text(encoding="utf-8"), canonical_before)


class TestOwenBridge(IsolatedRuntimeTestCase):
    def test_token_hygiene_contracts_and_gate_d_enforcement(self) -> None:
        bridge = OwenBridge(self.state)
        hygiene = bridge.check_token_hygiene()
        self.assertTrue(hygiene["ok"])
        self.assertEqual(hygiene["mode"], "0600")

        # Bad mode token file must fail check without reading content
        bad_tok = self.tmp_path / "bad-token"
        bad_tok.write_text("placeholder\n", encoding="utf-8")
        os.chmod(bad_tok, 0o644)
        bad_bridge = OwenBridge(self.state, token_path=str(bad_tok))
        self.assertFalse(bad_bridge.check_token_hygiene()["ok"])

        # rig96gb wf proof check
        self.assertFalse(bridge.has_rig96gb_wf_proof("Owen is working on task 5"))
        self.assertTrue(bridge.has_rig96gb_wf_proof("Completed on rig96gb; verified via `wf runs list`"))

        # All 5 contract types validate cleanly
        for ctype in ("Intent", "Plan", "Delegation", "Verification", "Consolidation"):
            enq = bridge.enqueue_contract(f"task-{ctype}", ctype, f"Summary for {ctype}")
            self.assertEqual(enq["queued"]["status"], "staged")

        with self.assertRaises(ValueError):
            bridge.enqueue_contract("task-bad", "InvalidType", "summary")

        # Gate-D default hold
        staged = bridge.stage_outbound_to_owen("task-gate", "Run nightly corpus audit on rig96gb")
        self.assertFalse(staged["sent"])
        self.assertEqual(staged["status"], "staged")

        # Gate-D blocks send when token missing or wrong
        with self.assertRaises(GateDBlockError):
            bridge.stage_outbound_to_owen(
                "task-gate",
                "Run nightly corpus audit on rig96gb",
                approved_send=True,
                approved_token="wrong-hash",
            )

        # Exact token with allow_live_rpc=False stages approved_dry_run (never calls live RPC)
        valid_tok = bridge.compute_approval_token("task-gate", "Run nightly corpus audit on rig96gb")
        approved_dry = bridge.stage_outbound_to_owen(
            "task-gate",
            "Run nightly corpus audit on rig96gb",
            approved_send=True,
            approved_token=valid_tok,
            allow_live_rpc=False,
        )
        self.assertFalse(approved_dry["sent"])
        self.assertEqual(approved_dry["status"], "approved_dry_run")


class TestCouncilSwarm(IsolatedRuntimeTestCase):
    def test_25_seats_redteam_brief_and_roast_room_render_compatibility(self) -> None:
        council = CouncilSwarm(self.state)
        all_seats = council.list_seats("all")
        c_seats = council.list_seats("council")
        r_seats = council.list_seats("roast_room")
        self.assertEqual(len(c_seats), 18)
        self.assertEqual(len(r_seats), 7)
        self.assertEqual(len(all_seats), 25)

        brief_hybrid = council.build_redteam_brief(
            question="Should JakeBrain run a 60s launchd watchdog or pure on-demand CLI?",
            options={"A": "60s launchd watchdog + CLI", "B": "On-demand CLI only"},
            mode="hybrid",
        )
        self.assertEqual(brief_hybrid["seat_count"], 25)

        # Tally 7 Roast-Room seats and verify compatibility with render-room.mjs
        votes = []
        picks = ["A", "A", "A", "B", "A", "A", "B"]
        for idx, seat in enumerate(r_seats):
            pick = picks[idx]
            votes.append(
                {
                    "seat": seat["seat_key"],
                    "name": seat["name"],
                    "pick": pick,
                    "score": 8.5 if pick == "A" else 7.0,
                    "final": {"A": 8.5 if pick == "A" else 6.0, "B": 6.0 if pick == "A" else 7.0},
                    "reason": f"{seat['name']} evaluates operational leverage and maintenance cost.",
                }
            )

        final_json_path = self.tmp_path / "final.json"
        verdict = council.tally_verdict(
            run_id="roast-test-001",
            question="Watchdog vs CLI-only?",
            votes=votes,
            recommendation="Ship Option A with LowPriorityIO and --dry-run installer.",
            strongest_dissent="Two seats warned background daemons must justify every CPU wake.",
            next_step="Verify daemon.py --once latency < 2s before enabling launchd.",
            stop_criterion="Disable daemon if cycle latency > 5s or error rate > 1%.",
            mode="roast",
            output_final_json_path=final_json_path,
        )
        self.assertEqual(verdict["winning_option"], "A")
        self.assertTrue(final_json_path.is_file())

        # Validation rejections
        with self.assertRaises(ValueError):
            council.tally_verdict("dup", "Q?", [votes[0], votes[0]], "rec", "diss", "next", "stop")
        bad_score = dict(votes[0], score=12.0)
        with self.assertRaises(ValueError):
            council.tally_verdict("oob", "Q?", [bad_score], "rec", "diss", "next", "stop")

        # Verify render-room.mjs renders final.json into HTML cleanly if node is installed
        node_bin = shutil.which("node")
        if node_bin and RENDER_ROOM_MJS.is_file():
            out_html = self.tmp_path / "room.html"
            proc = subprocess.run(
                [node_bin, str(RENDER_ROOM_MJS), str(final_json_path), str(out_html)],
                capture_output=True,
                text=True,
                timeout=10.0,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertTrue(out_html.is_file())


class TestCLIDaemonAndInstaller(IsolatedRuntimeTestCase):
    def _run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        env = dict(os.environ, JAKEBRAIN_DATA_DIR=str(self.tmp_path))
        return subprocess.run(
            [sys.executable, str(RUNTIME_DIR / "jakebrain_cli.py"), *args],
            capture_output=True,
            text=True,
            env=env,
            timeout=20.0,
            check=False,
        )

    def test_cli_commands_exit_codes_and_mcp(self) -> None:
        # 1. Usage error -> exit 1
        r_bad = self._run_cli("checkpoint", "--task-id", "t1", "--step", "999", "--stage", "1", "--status", "open", "--json")
        self.assertEqual(r_bad.returncode, 1)
        self.assertEqual(json.loads(r_bad.stdout)["error"]["code"], "USAGE_ERROR")

        # 2. Not found -> exit 4
        r_nf = self._run_cli("resume", "--task-id", "missing-id", "--json")
        self.assertEqual(r_nf.returncode, 4)

        # 3. Checkpoint + resume -> exit 0
        r_cp = self._run_cli("checkpoint", "--task-id", "t-alpha", "--step", "15", "--stage", "2", "--status", "in_progress", "--title", "Alpha", "--json")
        self.assertEqual(r_cp.returncode, 0)
        r_res = self._run_cli("resume", "--latest", "--json")
        self.assertEqual(r_res.returncode, 0)
        self.assertEqual(json.loads(r_res.stdout)["checkpoint"]["task_id"], "t-alpha")

        # 4. Gate-D policy block -> exit 3
        r_gate = self._run_cli(
            "handoff-to-owen",
            "--task-id",
            "t-alpha",
            "--type",
            "Delegation",
            "--summary",
            "Unapproved live send attempt",
            "--send",
            "--json",
        )
        self.assertEqual(r_gate.returncode, 3)
        self.assertEqual(json.loads(r_gate.stdout)["error"]["code"], "GATE_D_BLOCKED")

        # 5. Stage handoff draft -> exit 0
        r_ho = self._run_cli(
            "handoff-to-owen",
            "--task-id",
            "t-alpha",
            "--type",
            "Plan",
            "--summary",
            "Draft plan for Owen review",
            "--json",
        )
        self.assertEqual(r_ho.returncode, 0)
        self.assertEqual(json.loads(r_ho.stdout)["gate_d"], "STAGED_DRAFT_ONLY")

        # 6. Graveyard add + search, learn, hydrate, council-brief, status, heal
        self.assertEqual(
            self._run_cli(
                "graveyard", "add",
                "--approach", "Unbounded sleep",
                "--reason", "120s REPL timeout",
                "--root-cause", "Blocking poll",
                "--rule", "Use launchd interval daemon",
                "--json",
            ).returncode,
            0,
        )
        r_gs = self._run_cli("graveyard", "search", "--query", "launchd", "--json")
        self.assertEqual(r_gs.returncode, 0)
        self.assertEqual(json.loads(r_gs.stdout)["count"], 1)

        r_learn = self._run_cli(
            "learn",
            "--kind", "failure",
            "--summary", "Missing busy_timeout under concurrent WAL readers",
            "--root-cause", "Default lock timeout too short",
            "--rule", "Set PRAGMA busy_timeout=10000 on every SQLite WAL connection.",
            "--json",
        )
        self.assertEqual(r_learn.returncode, 0)

        r_hyd = self._run_cli("hydrate", "--query", "busy_timeout launchd", "--limit", "5", "--json")
        self.assertEqual(r_hyd.returncode, 0)
        self.assertGreaterEqual(json.loads(r_hyd.stdout)["summary_counts"]["heuristics"], 1)

        r_cb = self._run_cli("council-brief", "--question", "Prioritize A or B?", "--mode", "roast", "--options", "A:Fast|B:Safe", "--json")
        self.assertEqual(r_cb.returncode, 0)
        self.assertEqual(json.loads(r_cb.stdout)["seat_count"], 7)

        r_heal = self._run_cli("heal", "--dry-run", "--json")
        self.assertEqual(r_heal.returncode, 0)
        self.assertTrue(json.loads(r_heal.stdout)["dry_run"])

        # 7. MCP stdio initialize + tools/list
        mcp_in = (
            '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}\n'
            '{"jsonrpc":"2.0","id":2,"method":"tools/list"}\n'
        )
        mcp_proc = subprocess.run(
            [sys.executable, str(RUNTIME_DIR / "jakebrain_cli.py"), "mcp"],
            input=mcp_in,
            capture_output=True,
            text=True,
            env=dict(os.environ, JAKEBRAIN_DATA_DIR=str(self.tmp_path)),
            timeout=10.0,
            check=False,
        )
        self.assertEqual(mcp_proc.returncode, 0)
        mcp_lines = [json.loads(x) for x in mcp_proc.stdout.splitlines() if x.strip()]
        self.assertEqual(len(mcp_lines), 2)
        tool_names = [t["name"] for t in mcp_lines[1]["result"]["tools"]]
        self.assertEqual(len(tool_names), 29)
        self.assertIn("ladder", tool_names)
        self.assertIn("doctor", tool_names)
        self.assertIn("appliance", tool_names)
        self.assertIn("jb_appliance_health", tool_names)
        self.assertIn("jb_appliance_council", tool_names)
        self.assertIn("jb_appliance_cluster", tool_names)
        for new_tool in ("scrape", "recall", "consensus", "notebooklm", "libraries", "databases", "intel", "v60"):
            self.assertIn(new_tool, tool_names)

    def test_install_daemon_dry_run_and_isolated_staging(self) -> None:
        installer = RUNTIME_DIR / "install-daemon.sh"
        dry = subprocess.run(
            ["/bin/bash", str(installer), "--dry-run", "--json"],
            capture_output=True,
            text=True,
            timeout=5.0,
            check=False,
        )
        self.assertEqual(dry.returncode, 0, msg=dry.stderr)
        dry_data = json.loads(dry.stdout)
        self.assertTrue(dry_data["dry_run"])

        # Test --yes inside isolated temp dirs so real ~/Library/LaunchAgents is untouched
        fake_la = self.tmp_path / "LaunchAgents"
        fake_audit = self.tmp_path / "council" / "actions.jsonl"
        fake_logs = self.tmp_path / "logs"
        env = dict(
            os.environ,
            LAUNCH_AGENTS_DIR=str(fake_la),
            COUNCIL_ACTIONS_LOG=str(fake_audit),
            JAKEBRAIN_LOG_DIR=str(fake_logs),
        )
        staged = subprocess.run(
            ["/bin/bash", str(installer), "--yes", "--json"],
            capture_output=True,
            text=True,
            env=env,
            timeout=5.0,
            check=False,
        )
        self.assertEqual(staged.returncode, 0, msg=staged.stderr)
        self.assertTrue((fake_la / "com.jakebrain.daemon.plist").is_file())
        self.assertTrue(fake_audit.is_file())
        audit_rec = json.loads(fake_audit.read_text(encoding="utf-8").strip())
        self.assertEqual(audit_rec["label"], "com.jakebrain.daemon")
        self.assertFalse(audit_rec["launchd_loaded"])


class TestLiveProductionSmoke(unittest.TestCase):
    """Smoke tests against live /Users/rig128gb/.aside/u/0/data/jakebrain/state.db."""

    def test_live_daemon_once_boot_doctor_and_plist(self) -> None:
        env = dict(os.environ)
        env.pop("JAKEBRAIN_DATA_DIR", None)
        env.pop("JAKEBRAIN_RULES_PATH", None)

        # 1. plist lint
        p_lint = subprocess.run(
            ["/usr/bin/plutil", "-lint", str(RUNTIME_DIR / "com.jakebrain.daemon.plist")],
            capture_output=True,
            text=True,
            timeout=5.0,
            check=False,
        )
        self.assertEqual(p_lint.returncode, 0, msg=p_lint.stderr)

        # 2. daemon --once --json
        d_proc = subprocess.run(
            [sys.executable, str(RUNTIME_DIR / "daemon.py"), "--once", "--json"],
            capture_output=True,
            text=True,
            env=env,
            timeout=25.0,
            check=False,
        )
        self.assertEqual(d_proc.returncode, 0, msg=d_proc.stderr)
        d_json = json.loads(d_proc.stdout)
        self.assertTrue(d_json["ok"])
        self.assertTrue((LIVE_DATA_DIR / "state.db").is_file())
        self.assertTrue((LIVE_DATA_DIR / "events.jsonl").is_file())

        # 3. jakebrain_cli.py boot --agent aside --json
        b_proc = subprocess.run(
            [sys.executable, str(RUNTIME_DIR / "jakebrain_cli.py"), "boot", "--agent", "aside", "--json"],
            capture_output=True,
            text=True,
            env=env,
            timeout=25.0,
            check=False,
        )
        self.assertEqual(b_proc.returncode, 0, msg=b_proc.stderr)
        b_json = json.loads(b_proc.stdout)
        self.assertTrue(b_json["ok"])
        self.assertEqual(b_json["council_roster"]["total_seats"], 25)
        self.assertTrue(b_json["caveman_mode_available"])

        # 4. jakebrain_cli.py doctor --json
        doc_proc = subprocess.run(
            [sys.executable, str(RUNTIME_DIR / "jakebrain_cli.py"), "doctor", "--json"],
            capture_output=True,
            text=True,
            env=env,
            timeout=25.0,
            check=False,
        )
        self.assertEqual(doc_proc.returncode, 0, msg=doc_proc.stdout + doc_proc.stderr)
        doc_json = json.loads(doc_proc.stdout)
        self.assertTrue(doc_json["ok"])
        self.assertEqual(doc_json["failed_checks"], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
