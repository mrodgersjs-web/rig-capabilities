#!/usr/bin/env python3
"""Comprehensive test suite for JakeBrain v27 (Continuous Self-Learning, RLM Trajectory Mining & Skill Evolution)."""
from __future__ import annotations

import json
import math
import sys
import unittest
from pathlib import Path

V27_DIR = Path(__file__).resolve().parent
VERSIONS_DIR = V27_DIR.parent
if str(VERSIONS_DIR) not in sys.path:
    sys.path.insert(0, str(VERSIONS_DIR))

from v27 import LAYER_SPECS, TITLE, VERSION, run_all_layers, run_layer, self_test  # noqa: E402
from v27.engine import (  # noqa: E402
    CANONICAL_FAILURE_MODES,
    REQUIRED_RLM_MCP_TOOLS,
    _default_pipeline_payloads,
)


class TestJakeBrainV27(unittest.TestCase):
    def test_contract_metadata_manifest_and_hygiene(self) -> None:
        self.assertEqual(VERSION, "v27")
        self.assertEqual(TITLE, "Continuous Self-Learning, RLM Trajectory Mining & Skill Evolution")
        self.assertEqual(len(LAYER_SPECS), 10)
        for idx, spec in enumerate(LAYER_SPECS, start=1):
            self.assertEqual(spec["id"], f"v27.L{idx:02d}")
            self.assertEqual(spec["layer_num"], idx)
            self.assertTrue(callable(spec["handler"]))

        manifest = json.loads((V27_DIR / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], "v27")
        self.assertEqual(manifest["layer_count"], 10)
        self.assertTrue(manifest["stdlib_only"])
        self.assertFalse(manifest["mutates_live_skills"])
        self.assertEqual(len(manifest["layers"]), 10)
        for spec, m_layer in zip(LAYER_SPECS, manifest["layers"]):
            self.assertEqual(spec["id"], m_layer["id"])
            self.assertEqual(spec["layer_num"], m_layer["layer_num"])
            self.assertEqual(spec["name"], m_layer["name"])

        # Invalid layer numbers and non-dict payloads fail cleanly
        self.assertFalse(run_layer(0, {})["ok"])
        self.assertFalse(run_layer(11, {})["ok"])
        self.assertFalse(run_layer(True, {})["ok"])  # type: ignore[arg-type]
        self.assertFalse(run_layer(1, "not-a-dict")["ok"])  # type: ignore[arg-type]

        # Ensure zero placeholder markers in shipped v27 files
        for fname in ("__init__.py", "SPEC.md", "manifest.json", "engine.py"):
            content = (V27_DIR / fname).read_text(encoding="utf-8")
            for forbidden in ("TODO", "TBD", "NotImplementedError"):
                self.assertNotIn(forbidden, content, f"Found {forbidden} in {fname}")

    def test_l01_postmortem_trace_parser(self) -> None:
        raw_log = "\n".join(
            [
                "2026-11-18T09:00:00Z user: No, do not modify live skills without approval.",
                json.dumps({"role": "tool", "tool": "bash", "exit_code": 2, "message": "Command failed with exit_code=2"}),
                "2026-11-18T09:01:00Z [tool:pytest] 3 failed AssertionError: expected STAGED",
                "2026-11-18T09:02:00Z [tool:fetch] request took 8.4s",
                "2026-11-18T09:03:00Z [tool:read] completed duration_ms=120",
            ]
        )
        out = run_layer(
            1,
            {
                "session_id": "sess-test-01",
                "raw_log": raw_log,
                "entries": [{"type": "latency_spike", "duration_ms": 6200, "summary": "Slow SQLite query"}],
                "latency_threshold_ms": 5000.0,
            },
        )
        self.assertTrue(out["ok"])
        res = out["result"]
        self.assertEqual(res["total_records_scanned"], 6)
        self.assertEqual(res["event_counts_by_type"]["user_correction"], 1)
        self.assertGreaterEqual(res["event_counts_by_type"]["tool_error"], 1)
        self.assertGreaterEqual(res["event_counts_by_type"]["test_failure"], 1)
        self.assertEqual(res["event_counts_by_type"]["latency_spike"], 2)
        self.assertEqual(len(res["trace_sha256"]), 64)

        # Negative cases
        self.assertFalse(run_layer(1, {})["ok"])
        self.assertFalse(run_layer(1, {"raw_log": "   "})["ok"])
        self.assertFalse(run_layer(1, {"raw_log": "line", "latency_threshold_ms": 0})["ok"])

    def test_l02_root_cause_taxonomy_tagger(self) -> None:
        events = [
            {"event_id": "e1", "summary": "Missed standing rule because of stale memory and context rot after compaction"},
            {"event_id": "e2", "summary": "FileNotFoundError on assumed manifest path; schema mismatch reality gap"},
            {"event_id": "e3", "summary": "Claimed done with ungrounded claim and silent-zero false clean"},
            {"event_id": "e4", "summary": "Worker spawned with unpinned model and missing model_pin fallback"},
            {"event_id": "e5", "summary": "Parallel swarm scope collision: overlapping write scope clobbered file"},
            {
                "event_id": "e6",
                "summary": "Assumed code bug when HTTP 402 Payment Required classifier unreachable happened",
                "metadata": {"http_status": 402},
            },
            {"event_id": "e7", "summary": "Routine heartbeat message"},
        ]
        out = run_layer(2, {"events": events})
        self.assertTrue(out["ok"])
        res = out["result"]
        self.assertEqual(res["total_events_tagged"], 7)
        for mode in CANONICAL_FAILURE_MODES:
            self.assertEqual(res["mode_histogram"][mode], 1, f"Expected count 1 for {mode}")
        self.assertEqual(res["mode_histogram"]["unclassified"], 1)
        self.assertEqual(res["unclassified_event_ids"], ["e7"])

        # Provider outage takes precedence even when generic error words appear
        out_prio = run_layer(
            2,
            {
                "events": [
                    {
                        "event_id": "eprio",
                        "summary": "AssertionError after HTTP 503 service unavailable from hosted Jev provider",
                        "metadata": {"http_status": 503},
                    }
                ]
            },
        )
        self.assertTrue(out_prio["ok"])
        self.assertEqual(out_prio["result"]["tagged_events"][0]["primary_mode"], "provider_outage_misdiagnosis")

        # Negative case
        self.assertFalse(run_layer(2, {"events": "bad"})["ok"])

    def test_l03_bayesian_heuristic_scorer(self) -> None:
        out = run_layer(
            3,
            {
                "reference_time": "2026-11-19T12:00:00Z",
                "half_life_days": 30.0,
                "min_decay_floor": 0.15,
                "heuristics": [
                    {
                        "id": "h-fresh",
                        "rule": "Verify outputs on disk before reporting done.",
                        "successes": 19,
                        "failures": 1,
                        "last_verified_at": "2026-11-19T12:00:00Z",
                    },
                    {
                        "id": "h-30d",
                        "rule": "Verify outputs on disk before reporting done.",
                        "successes": 19,
                        "failures": 1,
                        "last_verified_at": "2026-10-20T12:00:00Z",
                    },
                    {
                        "id": "h-ancient",
                        "rule": "Old rule from last year.",
                        "successes": 19,
                        "failures": 1,
                        "last_verified_at": "2025-01-01T12:00:00Z",
                    },
                ],
            },
        )
        self.assertTrue(out["ok"])
        by_id = {h["id"]: h for h in out["result"]["scored_heuristics"]}

        expected_mean = 20.0 / 22.0
        self.assertAlmostEqual(by_id["h-fresh"]["posterior_mean"], expected_mean, places=5)
        self.assertAlmostEqual(by_id["h-fresh"]["recency_decay"], 1.0, places=5)
        self.assertEqual(by_id["h-fresh"]["confidence_band"], "HIGH")

        self.assertAlmostEqual(by_id["h-30d"]["recency_decay"], 0.5, places=2)
        self.assertAlmostEqual(by_id["h-30d"]["effective_confidence"], expected_mean * 0.5, places=2)

        # Clamped at min_decay_floor
        self.assertAlmostEqual(by_id["h-ancient"]["recency_decay"], 0.15, places=5)
        self.assertGreater(by_id["h-fresh"]["effective_confidence"], by_id["h-30d"]["effective_confidence"])
        self.assertGreater(by_id["h-30d"]["effective_confidence"], by_id["h-ancient"]["effective_confidence"])
        self.assertLessEqual(by_id["h-fresh"]["conservative_lcb"], by_id["h-fresh"]["posterior_mean"])

        # Negative cases
        self.assertFalse(run_layer(3, {"heuristics": []})["ok"])
        self.assertFalse(run_layer(3, {"heuristics": [{"id": "x", "rule": "r", "successes": -2}]})["ok"])
        self.assertFalse(run_layer(3, {"heuristics": [{"id": "x", "rule": "r", "prior_alpha": 0}]})["ok"])
        self.assertFalse(run_layer(3, {"heuristics": [{"id": "x", "rule": "r"}], "half_life_days": -5})["ok"])

    def test_l04_stage1_heuristic_injector(self) -> None:
        out = run_layer(
            4,
            {
                "task_query": "Spawn parallel swarm subagents with pinned models and disjoint scopes",
                "task_tags": ["swarm", "model_pin"],
                "top_k": 2,
                "min_score": 0.05,
                "scored_heuristics": [
                    {
                        "id": "h-pin",
                        "rule": "Pin model_pin and fallback chain on every parallel swarm subagent spawn.",
                        "severity": "critical",
                        "effective_confidence": 0.92,
                        "tags": ["swarm", "model_pin"],
                    },
                    {
                        "id": "h-scope",
                        "rule": "Enforce disjoint write scopes for parallel swarm workers.",
                        "severity": "high",
                        "effective_confidence": 0.85,
                        "tags": ["swarm", "write_scope"],
                    },
                    {
                        "id": "h-weak-pin",
                        "rule": "Pin model_pin on swarm subagent spawn.",
                        "severity": "low",
                        "effective_confidence": 0.20,
                        "tags": ["swarm"],
                    },
                    {
                        "id": "h-unrelated",
                        "rule": "Always check DNS MX records before configuring email forwarding.",
                        "severity": "critical",
                        "effective_confidence": 0.99,
                        "tags": ["dns", "email"],
                    },
                ],
            },
        )
        self.assertTrue(out["ok"])
        res = out["result"]
        self.assertEqual(res["selected_count"], 2)
        ids = [h["id"] for h in res["selected_heuristics"]]
        self.assertEqual(ids[0], "h-pin")
        self.assertNotIn("h-unrelated", ids)
        self.assertIn("[STAGE-1 HEURISTICS", res["injection_block"])
        self.assertGreaterEqual(res["selected_heuristics"][0]["rank_score"], res["selected_heuristics"][1]["rank_score"])

        # Negative cases
        self.assertFalse(run_layer(4, {"task_query": "", "scored_heuristics": [{"id": "a", "rule": "b"}]})["ok"])
        self.assertFalse(run_layer(4, {"task_query": "test", "top_k": 0, "scored_heuristics": [{"id": "a", "rule": "b"}]})["ok"])

    def test_l05_win_pattern_crystallizer(self) -> None:
        episodes = [
            {"episode_id": "e1", "steps": ["Probe provider", "Check status", "Emit DEFERRED"], "verified": True, "quality_score": 0.92},
            {"episode_id": "e2", "steps": ["Probe provider", "Check status", "Emit DEFERRED"], "verified": True, "quality_score": 0.88},
            {"episode_id": "e3", "steps": ["Probe provider", "Check status", "Emit DEFERRED"], "verified": True, "quality_score": 0.85},
            # Only 2 verified runs -> rejected
            {"episode_id": "e4", "steps": ["Read file", "Edit file"], "verified": True, "quality_score": 0.95},
            {"episode_id": "e5", "steps": ["Read file", "Edit file"], "verified": True, "quality_score": 0.94},
            # 3 runs but 1 is unverified -> only 2 verified -> rejected
            {"episode_id": "e6", "steps": ["Draft post", "Check slop"], "verified": True, "quality_score": 0.91},
            {"episode_id": "e7", "steps": ["Draft post", "Check slop"], "verified": True, "quality_score": 0.90},
            {"episode_id": "e8", "steps": ["Draft post", "Check slop"], "verified": False, "quality_score": 0.99},
            # 3 verified runs but quality 0.84 (< 0.85) -> rejected
            {"episode_id": "e9", "steps": ["Run lint", "Parse json"], "verified": True, "quality_score": 0.84},
            {"episode_id": "e10", "steps": ["Run lint", "Parse json"], "verified": True, "quality_score": 0.84},
            {"episode_id": "e11", "steps": ["Run lint", "Parse json"], "verified": True, "quality_score": 0.84},
        ]
        out = run_layer(5, {"episodes": episodes})
        self.assertTrue(out["ok"])
        res = out["result"]
        self.assertEqual(res["crystallized_count"], 1)
        self.assertEqual(res["rejected_count"], 3)
        cand = res["skill_candidates"][0]
        self.assertEqual(cand["verified_run_count"], 3)
        self.assertGreaterEqual(cand["min_observed_quality"], 0.85)
        self.assertEqual(cand["crystallization_status"], "ELIGIBLE_FOR_STAGING")

        # Doctrine floor protection: cannot weaken below 3 runs or 0.85 quality
        self.assertFalse(run_layer(5, {"episodes": episodes, "min_verified_runs": 2})["ok"])
        self.assertFalse(run_layer(5, {"episodes": episodes, "min_quality": 0.70})["ok"])

    def test_l06_staged_skill_diff_generator(self) -> None:
        out = run_layer(
            6,
            {
                "auto_apply": True,
                "requested_status": "LIVE",
                "skill_candidates": [
                    {
                        "candidate_id": "cand-abc123",
                        "proposed_skill_name": "provider-probe-defer-flow",
                        "target_skill_path": "skills/user/provider-probe-first/SKILL.md",
                        "current_content": "# provider-probe-first\n\n- Old rule.\n",
                        "proposed_content": "# provider-probe-first\n\n- Probe provider first.\n- Return DEFERRED on 402/503.\n",
                    }
                ],
            },
        )
        self.assertTrue(out["ok"])
        res = out["result"]
        self.assertTrue(res["all_status_staged"])
        self.assertFalse(res["live_skill_mutated"])
        self.assertEqual(res["safety_overrides_enforced"], 1)
        diff = res["staged_diffs"][0]
        self.assertEqual(diff["status"], "STAGED")
        self.assertFalse(diff["live_skill_mutated"])
        self.assertTrue(diff["gate_d_required"])
        self.assertTrue(diff["safety_override_triggered"])
        self.assertIn("--- a/skills/user/provider-probe-first/SKILL.md", diff["unified_diff"])
        self.assertIn("+++ b/skills/user/provider-probe-first/SKILL.md", diff["unified_diff"])
        self.assertEqual(diff["lines_added"], 2)
        self.assertEqual(diff["lines_removed"], 1)
        self.assertEqual(len(diff["diff_sha256"]), 64)

        # Rejects no-op diff
        noop = run_layer(
            6,
            {
                "skill_candidates": [
                    {"proposed_skill_name": "same", "current_content": "abc\n", "proposed_content": "abc\n"}
                ]
            },
        )
        self.assertFalse(noop["ok"])

    def test_l07_outcome_or_death_pruner(self) -> None:
        out = run_layer(
            7,
            {
                "reference_time": "2026-11-19T12:00:00Z",
                "items": [
                    {"id": "k1", "name": "Fresh Bot", "last_outcome_at": "2026-11-10T12:00:00Z"},
                    {"id": "p1", "name": "14d Idle Bot", "last_outcome_at": "2026-11-05T12:00:00Z"},
                    {"id": "p2", "name": "27d Idle Bot", "days_since_last_outcome": 27.5},
                    {"id": "d1", "name": "28d Dead Bot", "last_outcome_at": "2026-10-22T12:00:00Z"},
                    {"id": "d2", "name": "Protected Floor", "days_since_last_outcome": 60, "protected_floor": True},
                ],
            },
        )
        self.assertTrue(out["ok"])
        res = out["result"]
        self.assertFalse(res["auto_deleted"])
        self.assertEqual(res["active_items"], ["k1"])
        self.assertEqual(sorted(res["pause_candidates"]), ["p1", "p2"])
        self.assertEqual(res["prune_candidates"], ["d1"])
        self.assertEqual(res["protected_holds"], ["d2"])

        # Protocol threshold tamper rejected
        self.assertFalse(run_layer(7, {"items": [{"id": "a", "days_since_last_outcome": 5}], "pause_days": 7})["ok"])
        self.assertFalse(run_layer(7, {"items": [{"id": "a", "days_since_last_outcome": -1}]})["ok"])

    def test_l08_hivemind_lesson_sync(self) -> None:
        fake_wfx = "wfx_" + "SecretPayloadToken999999"
        out = run_layer(
            8,
            {
                "sync_timestamp": "2026-11-19T12:00:00Z",
                "jake_heuristics": [
                    {"id": "j-shared", "rule": "Always run aside-memory-lint before writing shared pages.", "successes": 15, "failures": 0, "last_verified_at": "2026-11-18T12:00:00Z"},
                    {"id": "j-dup-int", "rule": "Always run aside-memory-lint before writing shared pages.", "successes": 3, "failures": 0, "last_verified_at": "2026-11-10T12:00:00Z"},
                    {"id": "j-only", "rule": f"Keep token {fake_wfx} out of stdout and use keychain.", "successes": 8, "failures": 0, "last_verified_at": "2026-11-19T00:00:00Z"},
                ],
                "owen_heuristics": [
                    {"id": "o-shared", "rule": "Always run aside-memory-lint before writing shared pages.", "successes": 5, "failures": 0, "last_verified_at": "2026-11-12T12:00:00Z"},
                    {"id": "o-only", "rule": "Stagger rig96gb nightly worker loops between 21:00 and 06:00 MT.", "successes": 12, "failures": 0, "last_verified_at": "2026-11-19T01:00:00Z"},
                ],
            },
        )
        self.assertTrue(out["ok"])
        res = out["result"]
        self.assertEqual(res["jake_host"], "rig128gb")
        self.assertEqual(res["owen_host"], "rig96gb")
        self.assertEqual(res["dedup_stats"]["jake_internal_duplicates_removed"], 1)
        self.assertEqual(res["dedup_stats"]["cross_host_duplicates_reconciled"], 1)
        self.assertEqual(res["secret_redactions_applied"], 1)
        self.assertEqual(res["jake_to_owen_packet"]["lesson_count"], 2)  # j-shared (UPDATE) + j-only (INSERT)
        self.assertEqual(res["owen_to_jake_packet"]["lesson_count"], 1)  # o-only (INSERT)
        self.assertNotIn(fake_wfx, json.dumps(res["jake_to_owen_packet"]))
        self.assertIn("[REDACTED:wfx_token]", json.dumps(res["jake_to_owen_packet"]))
        self.assertEqual(len(res["jake_to_owen_packet"]["packet_sha256"]), 64)
        self.assertEqual(len(res["owen_to_jake_packet"]["packet_sha256"]), 64)

        # Same-host sync rejected
        self.assertFalse(run_layer(8, {"jake_heuristics": [], "owen_heuristics": [], "jake_host": "rig128gb", "owen_host": "rig128gb"})["ok"])

    def test_l09_rlm_mcp_bridge_formatter(self) -> None:
        out = run_layer(
            9,
            {
                "task_description": "Mine weekly postmortem traces and stage procedural skill diffs",
                "agent_id": "jake-rig128gb",
                "timestamp": "2026-11-19T12:00:00Z",
                "events": [{"event_id": "e1"}],
                "tagged_events": [{"event_id": "e1", "primary_mode": "provider_outage_misdiagnosis", "severity": "high"}],
                "mode_histogram": {"provider_outage_misdiagnosis": 1},
                "dominant_root_cause": "provider_outage_misdiagnosis",
                "skill_candidates": [{"candidate_id": "cand-1", "proposed_skill_name": "probe-flow", "verified_run_count": 3, "mean_quality": 0.91}],
                "staged_diffs": [{"proposal_id": "diff-1", "target_skill_path": "skills/user/probe/SKILL.md", "diff_sha256": "a" * 64}],
                "scored_heuristics": [{"id": "h-probe-first"}],
                "outcome": "success",
                "quality_score": 0.93,
            },
        )
        self.assertTrue(out["ok"])
        res = out["result"]
        self.assertTrue(res["dry_run_formatted_only"])
        self.assertEqual(tuple(res["tools_formatted"]), REQUIRED_RLM_MCP_TOOLS)
        self.assertFalse(res["calls_by_tool"]["rlm_improve"]["args"]["auto_apply"])
        self.assertEqual(res["calls_by_tool"]["rlm_improve"]["args"]["gate_d_status"], "STAGED")
        self.assertEqual(len(res["bundle_sha256"]), 64)

        # Determinism check
        out2 = run_layer(
            9,
            {
                "task_description": "Mine weekly postmortem traces and stage procedural skill diffs",
                "agent_id": "jake-rig128gb",
                "timestamp": "2026-11-19T12:00:00Z",
                "events": [{"event_id": "e1"}],
                "tagged_events": [{"event_id": "e1", "primary_mode": "provider_outage_misdiagnosis", "severity": "high"}],
                "mode_histogram": {"provider_outage_misdiagnosis": 1},
                "dominant_root_cause": "provider_outage_misdiagnosis",
                "skill_candidates": [{"candidate_id": "cand-1", "proposed_skill_name": "probe-flow", "verified_run_count": 3, "mean_quality": 0.91}],
                "staged_diffs": [{"proposal_id": "diff-1", "target_skill_path": "skills/user/probe/SKILL.md", "diff_sha256": "a" * 64}],
                "scored_heuristics": [{"id": "h-probe-first"}],
                "outcome": "success",
                "quality_score": 0.93,
            },
        )
        self.assertEqual(res["bundle_sha256"], out2["result"]["bundle_sha256"])

        # Negative cases
        self.assertFalse(run_layer(9, {"task_description": ""})["ok"])
        self.assertFalse(run_layer(9, {"task_description": "x", "outcome": "bogus"})["ok"])
        self.assertFalse(run_layer(9, {"task_description": "x", "quality_score": 1.5})["ok"])

    def test_l10_kaizen_retro_compiler_and_full_pipeline(self) -> None:
        full = run_all_layers()
        self.assertTrue(full["ok"])
        self.assertEqual(full["version"], "v27")
        self.assertEqual(full["layers_passed"], 10)
        self.assertEqual(full["layers_total"], 10)

        l10 = full["results"][-1]["result"]
        self.assertEqual(l10["week_ending"], "2026-11-19")
        self.assertGreaterEqual(len(l10["top_wins"]), 1)
        self.assertGreaterEqual(len(l10["top_graveyard_dead_ends"]), 1)
        self.assertGreaterEqual(len(l10["staged_skill_candidates"]), 1)
        self.assertEqual(l10["improvement_velocity"]["auto_mutated_skills_count"], 0)
        self.assertEqual(l10["slop_violations"], [])
        self.assertIn("# Weekly Kaizen Retrospective (2026-11-19)", l10["markdown_report"])
        self.assertEqual(len(l10["retro_sha256"]), 64)

        # Standalone per-layer fixture payloads all pass
        defaults = _default_pipeline_payloads()
        self.assertEqual(len(defaults), 10)
        for num in range(1, 11):
            r = run_layer(num, defaults[num])
            self.assertTrue(r["ok"], f"Default fixture failed on L{num:02d}: {r}")

        # Negative cases for L10
        self.assertFalse(run_layer(10, {"week_ending": "next-tuesday"})["ok"])
        self.assertFalse(
            run_layer(
                10,
                {
                    "week_ending": "2026-11-19",
                    "staged_diffs": [{"proposal_id": "bad", "status": "APPLIED", "live_skill_mutated": True}],
                },
            )["ok"]
        )

    def test_self_test_entrypoint(self) -> None:
        st = self_test()
        self.assertTrue(st["ok"])
        self.assertEqual(st["version"], "v27")
        self.assertEqual(st["passed"], 10)
        self.assertEqual(st["total"], 10)
        self.assertEqual(len(st["checks"]), 10)
        for idx, chk in enumerate(st["checks"], start=1):
            self.assertEqual(chk["layer"], f"v27.L{idx:02d}")
            self.assertTrue(chk["ok"], chk)


if __name__ == "__main__":
    unittest.main(verbosity=2)
