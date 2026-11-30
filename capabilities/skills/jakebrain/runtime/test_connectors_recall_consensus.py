#!/usr/bin/env python3
"""Comprehensive Test Suite for RecallConnector & ConsensusConnector (Slice 2/6).

Covers:
1. Mocked HTTP & Streamable-HTTP / SSE MCP unit tests (Recall & Consensus)
2. Real local ~/.jake/recall offline search, list_cards, and get_card verification
3. Secret-hygiene & redaction assertions (synthetic canaries + live secret non-leakage,
   0600 token permission enforcement, error-body Bearer scrubbing)
4. Rate-limit (429), missing-key, session-expiry re-init, read-only guard, & bridge fallback
5. Temporary JakeBrainState sync_to_jakebrain integration (upsert_entity + record_episode + idempotency)
6. Live read-only health() probes for both RecallConnector and ConsensusConnector
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, List

import httpx

RUNTIME_DIR = Path(__file__).resolve().parent
if str(RUNTIME_DIR) not in sys.path:
    sys.path.insert(0, str(RUNTIME_DIR))

from connectors_recall_consensus import (  # noqa: E402
    ConsensusConnector,
    RecallConnector,
    parse_consensus_markdown_papers,
)
from state_engine import JakeBrainState  # noqa: E402

SAMPLE_CONSENSUS_MARKDOWN = """Found 42 papers, showing top 3. This plan allows up to 750 per search (page_size).

[1] [The critical role of [retrieval] practice in long-term retention](https://consensus.app/papers/details/w:3d7a91d7-072e-4c73-b100-9f70b5cbc28d/?utm_source=unknown) (Henry Lederer Roediger III, Andrew C. Butler, and Jane Q. Researcher, 2010-10-18, 2,388 citations (71 influential), Trends in Cognitive Sciences, SJR Q1, DOI: 10.1016/j.tics.2010.09.003)
  id: w:3d7a91d7-072e-4c73-b100-9f70b5cbc28d · full text available
  Study: systematic review
  Institutions: Washington University in St. Louis and Duke University
  Retrieval practice produces large gains in long-term retention relative to repeated studying across educational contexts.

Copyright © 2010 Elsevier Ltd. All rights reserved.

[2] [Spaced Retrieval in Clinical Education](https://consensus.app/papers/details/w:99887766-1111-2222-3333-444455556666/) (Alice M. Nguyen and Robert K. Patel, 2023-04-12, 54 citations (6 influential), Medical Education, SJR Q1, DOI: 10.1111/medu.15001)
  id: w:99887766-1111-2222-3333-444455556666
  Study: rct
  Randomized controlled trial demonstrating durable clinical diagnostic accuracy after spaced retrieval modules.

[3] [Preliminary Preprint on Flashcards](https://consensus.app/papers/details/w:preprint-001/) (Sam Early, 2025-01-10, 1 citation, preprint, DOI: 10.48550/arXiv.2501.00001)
  id: w:preprint-001
  Early unrefereed preprint draft exploring flashcard intervals.
"""


class IsolatedStateMixin:
    """Helper mixin creating an isolated temporary JakeBrainState."""

    def make_temp_state(self, base_dir: Path) -> JakeBrainState:
        db_dir = base_dir / "jb_state"
        db_dir.mkdir(parents=True, exist_ok=True)
        return JakeBrainState(data_dir=db_dir)


class TestRecallConnectorUnit(unittest.TestCase, IsolatedStateMixin):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="jb_recall_test_")
        self.tmp_dir = Path(self._tmp.name)
        self.mirror_dir = self.tmp_dir / "recall_mirror"
        (self.mirror_dir / "cards").mkdir(parents=True)

        self.canary_key = "rk_live_CANARY_RECALL_987654321_SECRET"
        self.env_file = self.tmp_dir / ".env"
        self.env_file.write_text(f'OTHER_VAR=1\nRECALL_API_KEY="{self.canary_key}"\n', encoding="utf-8")

        self.sample_index = [
            {
                "id": "card-alpha-001",
                "title": "Agentic Harness Engineering Guide",
                "created_at": "2026-09-15T12:00:00+00:00",
                "tags": [{"tag_id": "t1", "name": "AI Engineering", "path": "AI/Engineering"}],
                "image": "",
                "source_url": "https://example.com/agentic-harness",
            },
            {
                "id": "card-beta-002",
                "title": "SQLite WAL Concurrency Tuning",
                "created_at": "2026-06-01T08:30:00+00:00",
                "tags": [{"tag_id": "t2", "name": "Databases", "path": "Infra/Databases"}],
                "image": "",
                "source_url": "https://example.com/sqlite-wal",
            },
        ]
        (self.mirror_dir / "index.json").write_text(json.dumps(self.sample_index), encoding="utf-8")
        (self.mirror_dir / "cards" / "card-alpha-001.json").write_text(
            json.dumps(
                {
                    "card_id": "card-alpha-001",
                    "title": "Agentic Harness Engineering Guide",
                    "created_at": "2026-09-15T12:00:00+00:00",
                    "source_url": "https://example.com/agentic-harness",
                    "tags": [{"name": "AI Engineering", "path": "AI/Engineering"}],
                    "chunks": [
                        {"chunk_id": "c1", "content": "Deterministic verification gates prevent agent drift.", "timestamps": []},
                        {"chunk_id": "c2", "content": "Goldfish verifiers inspect artifacts with zero prior context.", "timestamps": []},
                    ],
                }
            ),
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _assert_no_canary(self, obj: Any) -> None:
        serialized = json.dumps(obj)
        self.assertNotIn(self.canary_key, serialized, "Canary Recall API key leaked in output!")

    def test_health_and_secret_hygiene(self) -> None:
        conn = RecallConnector(mirror_root=self.mirror_dir, env_file=self.env_file)
        h = conn.health()
        self._assert_no_canary(h)
        self.assertTrue(h["ok"])
        self.assertTrue(h["api_key_present"])
        self.assertEqual(h["index_card_count"], 2)
        self.assertEqual(h["mirrored_card_count"], 1)
        self.assertIsNotNone(h["index_mtime"])
        self.assertTrue(str(h["index_mtime_iso"]).endswith("Z"))

    def test_live_search_and_offline_fallback_plus_redaction(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.headers.get("Authorization"), f"Bearer {self.canary_key}")
            if request.url.path.endswith("/search"):
                if request.url.params.get("q") == "trigger_error":
                    # Intentionally echo secret in upstream error text to prove scrubbing
                    return httpx.Response(503, text=f"Upstream failed for Bearer {self.canary_key}")
                return httpx.Response(
                    200,
                    json={
                        "total_chunks": 2,
                        "documents": [
                            {
                                "card_id": "card-alpha-001",
                                "title": "Agentic Harness Engineering Guide",
                                "created_at": "2026-09-15T12:00:00+00:00",
                                "chunks": [{"chunk_id": "c1", "content": "Live semantic hit on verification gates."}],
                            }
                        ],
                    },
                )
            if request.url.path.endswith("/cards/card-remote-999"):
                return httpx.Response(
                    200,
                    json={
                        "card_id": "card-remote-999",
                        "title": "Remote Only Card",
                        "created_at": "2026-10-01T00:00:00+00:00",
                        "source_url": "https://example.com/remote",
                        "chunks": [{"chunk_id": "rc1", "content": "Fetched from live Recall API."}],
                    },
                )
            return httpx.Response(404, json={"detail": "Not found"})

        client = httpx.Client(transport=httpx.MockTransport(handler))
        try:
            conn = RecallConnector(mirror_root=self.mirror_dir, env_file=self.env_file, http_client=client)

            # 1. Live search enriches tags/source_url from local index.json
            res_live = conn.search("verification", mode="focused", tag="Engineering", since="2026-09-01", limit=5)
            self._assert_no_canary(res_live)
            self.assertTrue(res_live["ok"])
            self.assertEqual(res_live["source"], "live")
            self.assertFalse(res_live["fallback_used"])
            self.assertEqual(res_live["count"], 1)
            self.assertIn("AI/Engineering", res_live["results"][0]["tags"])
            self.assertEqual(res_live["results"][0]["source_url"], "https://example.com/agentic-harness")

            # 2. Live HTTP 503 automatically falls back to local mirror & scrubs leaked secret
            res_fb = conn.search("trigger_error", offline_fallback=True)
            self._assert_no_canary(res_fb)
            self.assertTrue(res_fb["ok"])
            self.assertEqual(res_fb["source"], "mirror")
            self.assertTrue(res_fb["fallback_used"])

            # 3. Offline mirror search matches chunk body ("Goldfish")
            res_off = conn.search("Goldfish verifiers", mode="offline", limit=5)
            self._assert_no_canary(res_off)
            self.assertTrue(res_off["ok"])
            self.assertEqual(res_off["count"], 1)
            self.assertEqual(res_off["results"][0]["card_id"], "card-alpha-001")

            # 4. get_card uses mirror offline-first without hitting HTTP, and live for missing card
            local_card = conn.get_card("card-alpha-001")
            self.assertTrue(local_card["ok"])
            self.assertEqual(local_card["source"], "mirror")

            remote_card = conn.get_card("card-remote-999")
            self._assert_no_canary(remote_card)
            self.assertTrue(remote_card["ok"])
            self.assertEqual(remote_card["source"], "live")

            # 5. Path traversal guard
            bad_card = conn.get_card("../etc/passwd")
            self.assertFalse(bad_card["ok"])
            self.assertEqual(bad_card["error_code"], "invalid_card_id")

            # 6. list_cards filtering
            listed = conn.list_cards(tag="Databases", limit=10)
            self.assertTrue(listed["ok"])
            self.assertEqual(listed["count"], 1)
            self.assertEqual(listed["cards"][0]["card_id"], "card-beta-002")
        finally:
            client.close()

    def test_sync_to_jakebrain_state(self) -> None:
        state = self.make_temp_state(self.tmp_dir)
        try:
            empty_env = self.tmp_dir / ".empty.env"
            empty_env.write_text("", encoding="utf-8")
            conn = RecallConnector(mirror_root=self.mirror_dir, env_file=empty_env)

            sync1 = conn.sync_to_jakebrain(state, query="Goldfish", limit=5)
            self.assertTrue(sync1["ok"])
            self.assertEqual(sync1["entities_upserted"], 1)
            self.assertEqual(sync1["episodes_recorded"], 1)

            sem_hits = state.search_semantic("Goldfish", limit=5)
            self.assertEqual(len(sem_hits), 1)
            self.assertEqual(sem_hits[0]["entity_type"], "recall_card")
            self.assertIn("app.recall.it:mirror:card-alpha-001", sem_hits[0]["source"])

            ep_hits = state.search_episodes("card-alpha-001", limit=5)
            self.assertEqual(len(ep_hits), 1)

            # Re-syncing identical data is idempotent and does not spam duplicate episodes
            sync2 = conn.sync_to_jakebrain(state, query="Goldfish", limit=5)
            self.assertTrue(sync2["ok"])
            self.assertEqual(sync2["entities_upserted"], 1)
            self.assertEqual(sync2["episodes_recorded"], 0)
            self.assertEqual(sync2["episodes_skipped_duplicate"], 1)
        finally:
            state.close()


class TestConsensusConnectorUnit(unittest.TestCase, IsolatedStateMixin):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="jb_consensus_test_")
        self.tmp_dir = Path(self._tmp.name)
        self.canary_token = "cs_secret_CANARY_CONSENSUS_TOKEN_777888999"
        self.token_file = self.tmp_dir / "consensus.token"
        self.token_file.write_text(self.canary_token + "\n", encoding="utf-8")
        os.chmod(self.token_file, 0o600)

        self._saved_env_key = os.environ.pop("CONSENSUS_API_KEY", None)

    def tearDown(self) -> None:
        if self._saved_env_key is not None:
            os.environ["CONSENSUS_API_KEY"] = self._saved_env_key
        else:
            os.environ.pop("CONSENSUS_API_KEY", None)
        self._tmp.cleanup()

    def _assert_no_canary(self, obj: Any) -> None:
        serialized = json.dumps(obj)
        self.assertNotIn(self.canary_token, serialized, "Canary Consensus token leaked in output!")

    def test_markdown_parser_edge_cases(self) -> None:
        papers, meta = parse_consensus_markdown_papers(SAMPLE_CONSENSUS_MARKDOWN, limit=10)
        self.assertEqual(meta["total_found"], 42)
        self.assertEqual(len(papers), 3)

        p1 = papers[0]
        self.assertEqual(p1["title"], "The critical role of [retrieval] practice in long-term retention")
        self.assertEqual(p1["paper_id"], "w:3d7a91d7-072e-4c73-b100-9f70b5cbc28d")
        self.assertEqual(len(p1["authors"]), 3)
        self.assertEqual(p1["year"], 2010)
        self.assertEqual(p1["doi"], "10.1016/j.tics.2010.09.003")
        self.assertEqual(p1["citation_count"], 2388)
        self.assertEqual(p1["influential_citations"], 71)
        self.assertEqual(p1["sjr_quartile"], "Q1")
        self.assertEqual(p1["study_type"], "systematic review")
        self.assertTrue(p1["full_text_available"])
        self.assertFalse(p1["is_preprint"])
        self.assertIn("Retrieval practice produces large gains", p1["summary"])

        p3 = papers[2]
        self.assertTrue(p3["is_preprint"])
        self.assertFalse(p3["consensus_meter"]["peer_reviewed"])

    def test_token_permission_guard_and_missing_key(self) -> None:
        insecure_file = self.tmp_dir / "bad_perms.token"
        insecure_file.write_text(self.canary_token, encoding="utf-8")
        os.chmod(insecure_file, 0o644)

        conn_bad = ConsensusConnector(
            token_file=insecure_file,
            env_key_var="NONEXISTENT_CONSENSUS_KEY_TEST",
            allow_keychain=False,
            allow_bridge_fallback=False,
        )
        h_bad = conn_bad.health()
        self._assert_no_canary(h_bad)
        self.assertFalse(h_bad["ok"])
        self.assertFalse(h_bad["token_file_mode_ok"])
        self.assertEqual(h_bad["error_code"], "insecure_token_permissions")

        s_bad = conn_bad.search("metformin")
        self._assert_no_canary(s_bad)
        self.assertFalse(s_bad["ok"])
        self.assertEqual(s_bad["error_code"], "insecure_token_permissions")

        missing_file = self.tmp_dir / "missing.token"
        conn_missing = ConsensusConnector(
            token_file=missing_file,
            env_key_var="NONEXISTENT_CONSENSUS_KEY_TEST",
            allow_keychain=False,
            allow_bridge_fallback=False,
        )
        s_missing = conn_missing.search("metformin")
        self.assertFalse(s_missing["ok"])
        self.assertEqual(s_missing["error_code"], "missing_api_key")

    def test_streamable_http_sse_session_reinit_rate_limit_and_sync(self) -> None:
        state_tracker = {"inits": 0, "expired_once": False, "last_search_args": None, "last_ft_args": None}

        def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.headers.get("Authorization"), f"Bearer {self.canary_token}")
            msg = json.loads(request.content.decode("utf-8"))
            method = msg.get("method")

            if method == "initialize":
                state_tracker["inits"] += 1
                sse_body = (
                    "event: message\n"
                    + "data: "
                    + json.dumps(
                        {
                            "jsonrpc": "2.0",
                            "id": msg["id"],
                            "result": {"protocolVersion": "2024-11-05", "serverInfo": {"name": "Consensus"}},
                        }
                    )
                    + "\n\n"
                )
                return httpx.Response(
                    200,
                    headers={
                        "Content-Type": "text/event-stream",
                        "Mcp-Session-Id": f"sid-{state_tracker['inits']}",
                    },
                    text=sse_body,
                )

            if method == "notifications/initialized":
                return httpx.Response(202, text="")

            if method == "tools/call":
                params = msg["params"]
                tname = params["name"]
                targs = params["arguments"]

                # Simulate stale session 404 once to verify transparent re-initialization
                if tname == "search" and targs.get("query") == "reinit_test" and not state_tracker["expired_once"]:
                    state_tracker["expired_once"] = True
                    return httpx.Response(404, text="Session expired")

                if tname == "search" and targs.get("query") == "rate_limit_me":
                    return httpx.Response(
                        429,
                        headers={"Retry-After": "15"},
                        text=f"Rate limited for Bearer {self.canary_token}",
                    )

                if tname == "search":
                    state_tracker["last_search_args"] = targs
                    return httpx.Response(
                        200,
                        headers={"Content-Type": "application/json"},
                        json={
                            "jsonrpc": "2.0",
                            "id": msg["id"],
                            "result": {"content": [{"text": SAMPLE_CONSENSUS_MARKDOWN}], "isError": False},
                        },
                    )

                if tname == "get_full_text":
                    state_tracker["last_ft_args"] = targs
                    return httpx.Response(
                        200,
                        headers={"Content-Type": "application/json"},
                        json={
                            "jsonrpc": "2.0",
                            "id": msg["id"],
                            "result": {
                                "content": [
                                    {
                                        "text": '# Full Paper Markdown\nMethods and results...\nContinue: get_full_text(cursor="cur_next_2")'
                                    }
                                ],
                                "isError": False,
                            },
                        },
                    )

                if tname == "find_threads":
                    return httpx.Response(
                        200,
                        headers={"Content-Type": "application/json"},
                        json={
                            "jsonrpc": "2.0",
                            "id": msg["id"],
                            "result": {
                                "content": [
                                    {
                                        "text": json.dumps(
                                            {
                                                "threads": [
                                                    {
                                                        "thread_id": "th_123",
                                                        "title": "Retrieval Practice Synthesis",
                                                        "status": "idle",
                                                        "url": "https://consensus.app/search/th_123/",
                                                    }
                                                ]
                                            }
                                        )
                                    }
                                ],
                                "isError": False,
                            },
                        },
                    )

                if tname == "get_thread":
                    return httpx.Response(
                        200,
                        headers={"Content-Type": "application/json"},
                        json={
                            "jsonrpc": "2.0",
                            "id": msg["id"],
                            "result": {
                                "content": [
                                    {
                                        "text": json.dumps(
                                            {
                                                "thread_id": targs["thread_id"],
                                                "title": "Retrieval Practice Synthesis",
                                                "status": "idle",
                                                "url": "https://consensus.app/search/th_123/",
                                                "interactions": [{"interaction_id": "i1", "document": "Cited synthesis [1]."}],
                                            }
                                        )
                                    }
                                ],
                                "isError": False,
                            },
                        },
                    )

            return httpx.Response(400, text="Unhandled")

        client = httpx.Client(transport=httpx.MockTransport(handler))
        state = self.make_temp_state(self.tmp_dir)
        try:
            conn = ConsensusConnector(
                token_file=self.token_file,
                env_key_var="NONEXISTENT_CONSENSUS_KEY_TEST",
                allow_keychain=False,
                http_client=client,
                allow_bridge_fallback=False,
            )

            # 1. Search with filters & SSE session init
            s_res = conn.search("retrieval practice", limit=5, year_min=2010, study_types=["rct", "systematic review"])
            self._assert_no_canary(s_res)
            self.assertTrue(s_res["ok"])
            self.assertEqual(s_res["count"], 3)
            self.assertEqual(state_tracker["last_search_args"]["page_size"], 5)
            self.assertEqual(state_tracker["last_search_args"]["year_min"], 2010)
            self.assertEqual(s_res["consensus_meter"]["peer_reviewed_count"], 2)

            # 2. Stale session 404 triggers transparent re-init
            s_reinit = conn.search("reinit_test", limit=2)
            self.assertTrue(s_reinit["ok"])
            self.assertEqual(state_tracker["inits"], 2)

            # 3. Rate limit 429 structured reporting + secret scrubbing
            s_rl = conn.search("rate_limit_me")
            self._assert_no_canary(s_rl)
            self.assertFalse(s_rl["ok"])
            self.assertEqual(s_rl["error_code"], "rate_limited")
            self.assertEqual(s_rl["retry_after"], "15")

            # 4. get_full_text routes DOI to `dois` and paper ID to `paper_ids`
            ft_doi = conn.get_full_text("10.1016/j.tics.2010.09.003")
            self.assertTrue(ft_doi["ok"])
            self.assertEqual(state_tracker["last_ft_args"], {"dois": ["10.1016/j.tics.2010.09.003"]})
            self.assertEqual(ft_doi["next_cursor"], "cur_next_2")

            ft_id = conn.get_full_text("w:3d7a91d7-072e-4c73-b100-9f70b5cbc28d")
            self.assertTrue(ft_id["ok"])
            self.assertEqual(state_tracker["last_ft_args"], {"paper_ids": ["w:3d7a91d7-072e-4c73-b100-9f70b5cbc28d"]})

            # 5. find_threads & get_thread
            th_list = conn.find_threads("Retrieval")
            self.assertTrue(th_list["ok"])
            self.assertEqual(th_list["count"], 1)
            self.assertEqual(th_list["threads"][0]["thread_id"], "th_123")

            th_doc = conn.get_thread("th_123")
            self.assertTrue(th_doc["ok"])
            self.assertEqual(th_doc["status"], "idle")
            self.assertEqual(len(th_doc["interactions"]), 1)

            # 6. Read-only guard blocks mutating MCP tools
            blocked = conn._call_tool("create_thread", {"input_message": "mutate"})
            self.assertFalse(blocked["ok"])
            self.assertEqual(blocked["error_code"], "write_forbidden")

            # 7. sync_to_jakebrain ingests peer-reviewed papers (skips preprint #3)
            sync = conn.sync_to_jakebrain(state, query="retrieval practice", limit=5)
            self._assert_no_canary(sync)
            self.assertTrue(sync["ok"])
            self.assertEqual(sync["entities_upserted"], 2)
            self.assertEqual(sync["episodes_recorded"], 2)

            sem_papers = state.search_semantic("Roediger", limit=5)
            self.assertEqual(len(sem_papers), 1)
            self.assertEqual(sem_papers[0]["entity_type"], "consensus_paper")
            self.assertEqual(sem_papers[0]["attributes"]["doi"], "10.1016/j.tics.2010.09.003")

            ep_papers = state.search_episodes("Clinical", limit=5)
            self.assertEqual(len(ep_papers), 1)
            self.assertEqual(ep_papers[0]["payload"]["doi"], "10.1111/medu.15001")

            # Re-sync idempotency
            sync_again = conn.sync_to_jakebrain(state, query="retrieval practice", limit=5)
            self.assertTrue(sync_again["ok"])
            self.assertEqual(sync_again["episodes_recorded"], 0)
            self.assertEqual(sync_again["episodes_skipped_duplicate"], 2)
        finally:
            state.close()
            client.close()

    def test_stdio_bridge_fallback_when_http_transport_fails(self) -> None:
        def failing_http(_request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError("Simulated network unreachable")

        def mock_bridge(msgs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
            call_msg = next(m for m in msgs if m.get("method") == "tools/call")
            return [
                {"jsonrpc": "2.0", "id": 1, "result": {"protocolVersion": "2024-11-05"}},
                {
                    "jsonrpc": "2.0",
                    "id": call_msg["id"],
                    "result": {"content": [{"text": SAMPLE_CONSENSUS_MARKDOWN}], "isError": False},
                },
            ]

        client = httpx.Client(transport=httpx.MockTransport(failing_http))
        try:
            conn = ConsensusConnector(
                token_file=self.token_file,
                env_key_var="NONEXISTENT_CONSENSUS_KEY_TEST",
                allow_keychain=False,
                http_client=client,
                bridge_runner=mock_bridge,
                allow_bridge_fallback=True,
            )
            res = conn.search("spaced retrieval", limit=2)
            self._assert_no_canary(res)
            self.assertTrue(res["ok"])
            self.assertEqual(res["transport"], "stdio_bridge")
            self.assertEqual(res["count"], 2)
        finally:
            client.close()


class TestLiveHostMirrorAndHealthProbes(unittest.TestCase):
    """Live read-only verification against real ~/.jake/recall mirror and Consensus health."""

    def _collect_live_secrets_in_memory_only(self) -> List[str]:
        """Load any real host keys strictly in-memory to prove zero leakage in live outputs."""
        secrets: List[str] = []
        hermes_env = Path.home() / ".hermes" / ".env"
        if hermes_env.is_file():
            for line in hermes_env.read_text(encoding="utf-8", errors="replace").splitlines():
                if line.startswith("RECALL_API_KEY="):
                    v = line.split("=", 1)[1].strip().strip("\"'")
                    if len(v) >= 6:
                        secrets.append(v)
        tok_file = Path.home() / ".rig" / "secrets" / "consensus-mcp.token"
        if tok_file.is_file() and (tok_file.stat().st_mode & 0o077) == 0:
            v = tok_file.read_text(encoding="utf-8", errors="replace").strip()
            if len(v) >= 6:
                secrets.append(v)
        env_cs = os.environ.get("CONSENSUS_API_KEY", "").strip()
        if len(env_cs) >= 6:
            secrets.append(env_cs)
        try:
            proc = subprocess.run(
                ["security", "find-generic-password", "-s", "com.rig.env.CONSENSUS_API_KEY", "-w"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if proc.returncode == 0 and len(proc.stdout.strip()) >= 6:
                secrets.append(proc.stdout.strip())
        except Exception:
            pass
        return secrets

    def test_live_recall_health_and_real_mirror_offline_search(self) -> None:
        live_secrets = self._collect_live_secrets_in_memory_only()
        recall = RecallConnector()

        h = recall.health()
        h_json = json.dumps(h)
        for sec in live_secrets:
            self.assertNotIn(sec, h_json, "Live secret leaked in RecallConnector.health()!")

        self.assertTrue(h["ok"])
        self.assertTrue(h["index_exists"])
        self.assertGreater(h["index_card_count"], 100)
        self.assertGreater(h["mirrored_card_count"], 100)
        self.assertIsNotNone(h["index_mtime"])

        # Real offline search against ~/.jake/recall
        off_res = recall.search("Claude Code", mode="offline", limit=5)
        off_json = json.dumps(off_res)
        for sec in live_secrets:
            self.assertNotIn(sec, off_json, "Live secret leaked in RecallConnector.search()!")
        self.assertTrue(off_res["ok"])
        self.assertEqual(off_res["source"], "mirror")
        self.assertGreater(off_res["count"], 0)
        first = off_res["results"][0]
        self.assertTrue(first["card_id"])
        self.assertTrue(first["title"])

        # Real list_cards & get_card on local mirror
        listed = recall.list_cards(limit=3)
        self.assertTrue(listed["ok"])
        self.assertEqual(listed["count"], 3)

        card_detail = recall.get_card(first["card_id"])
        self.assertTrue(card_detail["ok"])
        self.assertEqual(card_detail["card"]["card_id"], first["card_id"])

    def test_live_consensus_health_and_streamable_http_probe(self) -> None:
        live_secrets = self._collect_live_secrets_in_memory_only()
        consensus = ConsensusConnector()

        h = consensus.health()
        h_json = json.dumps(h)
        for sec in live_secrets:
            self.assertNotIn(sec, h_json, "Live secret leaked in ConsensusConnector.health()!")

        self.assertEqual(h["connector"], "consensus")
        self.assertTrue(h["bridge_exists"])
        self.assertTrue(h["bridge_executable"])
        self.assertTrue(h["ok"], f"Expected Consensus token to be configured on host: {h}")
        self.assertTrue(h["token_present"])

        # Lightweight live Streamable-HTTP read-only probe (find_threads limit=1)
        threads_res = consensus.find_threads(limit=1)
        threads_json = json.dumps(threads_res)
        for sec in live_secrets:
            self.assertNotIn(sec, threads_json, "Live secret leaked in ConsensusConnector.find_threads()!")
        self.assertTrue(threads_res["ok"], f"Live Consensus find_threads failed: {threads_res}")
        self.assertIn(threads_res["transport"], {"streamable_http", "stdio_bridge"})


def main() -> int:
    recall_health = RecallConnector().health()
    consensus_health = ConsensusConnector().health()
    print("LIVE_HEALTH_RECALL:", json.dumps(recall_health, sort_keys=True))
    print("LIVE_HEALTH_CONSENSUS:", json.dumps(consensus_health, sort_keys=True))

    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
