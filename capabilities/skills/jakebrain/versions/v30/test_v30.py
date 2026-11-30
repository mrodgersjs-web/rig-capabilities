#!/usr/bin/env python3
"""Comprehensive Unit & Integration Test Suite for JakeBrain v30 & `ladder_runner.py`.

Tests:
1. Uniform engine contract (`VERSION`, `TITLE`, `LAYER_SPECS`, `run_layer`, `run_all_layers`, `self_test`).
2. Individual positive + negative invariants across all 10 layers (`v30.L01`..`v30.L10`).
3. Isolated mock 90-layer ladder (`v22..v30` in `tempfile.TemporaryDirectory`) proving:
   - Full 90/90 sequential promotion (`CERTIFIED_V30`, `--check-all --strict-v30` exits `0`).
   - Partial ladder honesty (`PARTIAL_LADDER`, `--check-all --strict-v30` exits `1`).
   - Mid-ladder failure blocking downstream promotion (`v25` fail holds ladder at `v24`).
   - Broken contract detection (`!= 10` layers flagged as `invalid`).
4. Live `versions/` CLI verification via `ladder_runner.py` subprocess calls.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent
VERSIONS_DIR = THIS_DIR.parent
SKILL_ROOT = VERSIONS_DIR.parent

if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

from versions.v30 import (  # noqa: E402
    LAYER_SPECS,
    TITLE,
    VERSION,
    engine,
    run_all_layers,
    run_layer,
    self_test,
)

RUNNER_PATH = VERSIONS_DIR / "ladder_runner.py"


def _write_mock_version(root: Path, ver: str, *, num_layers: int = 10, fail_layer: int = 0, invariants_per_layer: int = 2) -> None:
    """Create a synthetic version package inside a temp directory for full-ladder gate tests."""
    vdir = root / ver
    vdir.mkdir(parents=True, exist_ok=True)
    layers_meta = [
        {
            "id": f"{ver}.L{i:02d}",
            "layer_num": i,
            "name": f"mock_layer_{i:02d}",
            "summary": f"Synthetic layer {i} for {ver}",
        }
        for i in range(1, num_layers + 1)
    ]
    manifest = {
        "version": ver,
        "title": f"Synthetic {ver} Engine",
        "layer_count": num_layers,
        "stdlib_only": True,
        "mutates_live_services": False,
        "entrypoints": {
            "run_layer": "engine:run_layer",
            "run_all_layers": "engine:run_all_layers",
            "self_test": "engine:self_test",
        },
        "layers": layers_meta,
    }
    (vdir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (vdir / "__init__.py").write_text(
        "from .engine import VERSION, TITLE, LAYER_SPECS, run_layer, run_all_layers, self_test\n",
        encoding="utf-8",
    )

    invs_repr = repr([f"inv_{k}" for k in range(1, invariants_per_layer + 1)])
    code = textwrap.dedent(
        f"""\
        from __future__ import annotations

        VERSION = {ver!r}
        TITLE = "Synthetic {ver} Engine"
        LAYER_SPECS = {layers_meta!r}
        FAIL_LAYER = {fail_layer}

        def run_layer(layer_num: int, payload: dict, state=None) -> dict:
            if not isinstance(layer_num, int) or layer_num < 1 or layer_num > len(LAYER_SPECS):
                return {{"ok": False, "version": VERSION, "layer": f"{{VERSION}}.L??", "error": "bad layer"}}
            ok = (layer_num != FAIL_LAYER)
            return {{
                "ok": ok,
                "version": VERSION,
                "layer": f"{{VERSION}}.L{{layer_num:02d}}",
                "name": LAYER_SPECS[layer_num - 1]["name"],
                "result": {{"echo": payload, "verdict": "ALLOW" if "exfiltrate" not in str(payload) else "BLOCK"}},
                "invariants_checked": {invs_repr} if ok else [],
                "duration_ms": 0.25,
            }}

        def run_all_layers(payload: dict | None = None, state=None) -> dict:
            results = [run_layer(i, payload or {{}}, state=state) for i in range(1, len(LAYER_SPECS) + 1)]
            passed = sum(1 for r in results if r["ok"])
            return {{
                "ok": passed == len(LAYER_SPECS),
                "version": VERSION,
                "title": TITLE,
                "layers_passed": passed,
                "layers_total": len(LAYER_SPECS),
                "results": results,
            }}

        def self_test(state=None) -> dict:
            pipe = run_all_layers(state=state)
            checks = [
                {{"layer": r["layer"], "name": r["name"], "ok": r["ok"], "invariants_checked": r["invariants_checked"]}}
                for r in pipe["results"]
            ]
            return {{
                "ok": pipe["ok"],
                "version": VERSION,
                "passed": pipe["layers_passed"],
                "total": len(LAYER_SPECS),
                "checks": checks,
            }}
        """
    )
    (vdir / "engine.py").write_text(code, encoding="utf-8")
    pycache_dir = vdir / "__pycache__"
    if pycache_dir.is_dir():
        for pyc in pycache_dir.glob("*.pyc"):
            pyc.unlink(missing_ok=True)


class TestJakeBrainV30(unittest.TestCase):
    def test_01_uniform_contract_and_manifest(self) -> None:
        self.assertEqual(VERSION, "v30")
        self.assertIn("Unified Apex Meta-Cognition", TITLE)
        self.assertEqual(len(LAYER_SPECS), 10)
        expected_ids = [f"v30.L{i:02d}" for i in range(1, 11)]
        self.assertEqual([s["id"] for s in LAYER_SPECS], expected_ids)
        self.assertEqual([s["layer_num"] for s in LAYER_SPECS], list(range(1, 11)))

        # LAYER_SPECS must be directly JSON-serializable
        encoded = json.dumps(LAYER_SPECS)
        self.assertIn("v30.L10", encoded)

        manifest = json.loads((THIS_DIR / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], "v30")
        self.assertEqual(manifest["layer_count"], 10)
        self.assertEqual([m["id"] for m in manifest["layers"]], expected_ids)

    def test_02_self_test_and_all_10_layers_standalone(self) -> None:
        st = self_test()
        self.assertTrue(st["ok"], f"v30 self_test failed: {st}")
        self.assertEqual(st["passed"], 10)
        self.assertEqual(st["total"], 10)

        all_res = run_all_layers()
        self.assertTrue(all_res["ok"])
        self.assertEqual(all_res["layers_passed"], 10)
        self.assertEqual(len(all_res["results"]), 10)

        bad = run_layer(0, {})
        self.assertFalse(bad["ok"])
        bad_bool = run_layer(True, {})  # bool is subclass of int in Python; must be rejected!
        self.assertFalse(bad_bool["ok"])

    def test_03_rewoo_reflection_react_controller_guards(self) -> None:
        # Clean auto-revision when verification step is omitted
        r_rev = run_layer(
            3,
            {
                "auto_revise": True,
                "plan": [
                    {"id": "S1", "var": "#E1", "tool": "local_read", "args": {}, "depends_on": [], "tokens": 100}
                ],
            },
        )
        self.assertTrue(r_rev["ok"])
        self.assertEqual(r_rev["result"]["critique_verdict"], "REVISED")
        self.assertEqual(r_rev["result"]["execution_status"], "GOAL_MET")
        self.assertEqual(r_rev["result"]["plan_step_count"], 2)

        # Parallel write-scope collision rejected by Reflection pre-flight
        r_col = run_layer(
            3,
            {
                "plan": [
                    {
                        "id": "S1",
                        "var": "#E1",
                        "tool": "edit_a",
                        "depends_on": [],
                        "write_scope": ["versions/v30"],
                        "tokens": 50,
                    },
                    {
                        "id": "S2",
                        "var": "#E2",
                        "tool": "edit_b",
                        "depends_on": [],
                        "write_scope": ["versions/v30/engine.py"],
                        "tokens": 50,
                    },
                ]
            },
        )
        self.assertTrue(r_col["ok"])
        self.assertEqual(r_col["result"]["critique_verdict"], "REJECTED")
        self.assertEqual(r_col["result"]["execution_status"], "HALTED_BY_REFLECTION")

        # Token budget ceiling enforced
        r_tok = run_layer(3, {"max_steps": 10, "max_tokens": 300})
        self.assertTrue(r_tok["ok"])
        self.assertEqual(r_tok["result"]["execution_status"], "BUDGET_HALT_MAX_TOKENS")
        self.assertLessEqual(r_tok["result"]["budget"]["tokens_used"], 300)

    def test_04_swarm_adjudicator_partition_and_race_modes(self) -> None:
        # Race mode picks highest invariants_passed then lowest latency
        r_race = run_layer(
            7,
            {
                "mode": "race",
                "workers": [
                    {"worker_id": "cand-slow", "model_pin": "aside/claude-opus-4-7", "status": "PASS", "exit_code": 0, "invariants_passed": 25, "duration_ms": 900.0, "write_scope": ["/tmp/w1"]},
                    {"worker_id": "cand-fast", "model_pin": "openai/gpt-5.4", "status": "PASS", "exit_code": 0, "invariants_passed": 25, "duration_ms": 310.0, "write_scope": ["/tmp/w2"]},
                    {"worker_id": "cand-weak", "model_pin": "aside/gemini-4-carbon", "status": "PASS", "exit_code": 0, "invariants_passed": 12, "duration_ms": 100.0, "write_scope": ["/tmp/w3"]},
                ],
                "goldfish_verifier": {
                    "verifier_id": "gf-race",
                    "model_pin": "aside/claude-sonnet-4-6",
                    "tool_path": "readonly_cli",
                    "context_shared": False,
                    "read_only": True,
                    "verdict": "PASS",
                },
            },
        )
        self.assertTrue(r_race["ok"])
        self.assertEqual(r_race["result"]["merge_verdict"], "MERGE_APPROVED")
        self.assertEqual(r_race["result"]["winning_candidate"], "cand-fast")

        # Silent fallback downgrade is blocked
        r_down = run_layer(
            7,
            {
                "mode": "partition",
                "workers": [
                    {"worker_id": "w-down", "model_pin": "aside/gemini-4-carbon", "downgraded": True, "status": "PASS", "exit_code": 0, "write_scope": ["/tmp/a"]}
                ],
            },
        )
        self.assertEqual(r_down["result"]["merge_verdict"], "HOLD_WORKER_FAILURE")

    def test_05_mock_90_layer_full_and_partial_ladder_certification(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            troot = Path(tmp) / "versions"
            troot.mkdir(parents=True, exist_ok=True)

            # Build v22..v29 mocks + copy real v30 files so all 9 versions (90 layers) exist
            for ver in ("v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29"):
                _write_mock_version(troot, ver, num_layers=10, fail_layer=0, invariants_per_layer=3)

            v30_dst = troot / "v30"
            v30_dst.mkdir(parents=True, exist_ok=True)
            for fname in ("__init__.py", "manifest.json", "SPEC.md", "engine.py"):
                (v30_dst / fname).write_text((THIS_DIR / fname).read_text(encoding="utf-8"), encoding="utf-8")

            # 1) Full 90/90 ladder must earn CERTIFIED_V30 and exit 0 under --check-all --strict-v30
            proc_ok = subprocess.run(
                [sys.executable, str(RUNNER_PATH), "--check-all", "--strict-v30", "--versions-dir", str(troot), "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_ok.returncode, 0, f"Expected 0 on 90/90 ladder, stderr={proc_ok.stderr}, out={proc_ok.stdout}")
            data_ok = json.loads(proc_ok.stdout)
            self.assertEqual(data_ok["seal"], "CERTIFIED_V30")
            self.assertEqual(data_ok["passed_layers"], 90)
            self.assertTrue(data_ok["promotion"]["v30_promoted"])
            self.assertEqual(data_ok["highest_certified_version"], "v30")

            # 2) Inject failure into v25.L04 -> must block v25..v30 and exit 1
            _write_mock_version(troot, "v25", num_layers=10, fail_layer=4, invariants_per_layer=3)
            proc_fail = subprocess.run(
                [sys.executable, str(RUNNER_PATH), "--check-all", "--strict-v30", "--versions-dir", str(troot), "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_fail.returncode, 1)
            data_fail = json.loads(proc_fail.stdout)
            self.assertEqual(data_fail["seal"], "PARTIAL_LADDER")
            self.assertEqual(data_fail["highest_certified_version"], "v24")
            self.assertIn("v25.L04", data_fail["failing_layers"])

            # 3) Broken 8-layer version contract -> caught by L01
            _write_mock_version(troot, "v26", num_layers=8)
            inv_l01 = engine.run_layer(1, {"versions_dir": str(troot)})["result"]
            self.assertIn("v26", inv_l01["invalid_versions"])

    def test_06_live_ladder_runner_cli_commands(self) -> None:
        # --inventory --json
        p_inv = subprocess.run(
            [sys.executable, str(RUNNER_PATH), "--inventory", "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(p_inv.returncode, 0, p_inv.stderr)
        inv = json.loads(p_inv.stdout)
        self.assertEqual(inv["expected"], 90)
        self.assertIn("v30", inv["discovered_versions"])

        # --version v30 --layer 3 --json
        p_layer = subprocess.run(
            [sys.executable, str(RUNNER_PATH), "--version", "v30", "--layer", "3", "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(p_layer.returncode, 0, p_layer.stderr)
        layer_out = json.loads(p_layer.stdout)
        self.assertTrue(layer_out["ok"])
        self.assertEqual(layer_out["execution"]["layer"], "v30.L03")

        # --test-version v30 --json
        p_tv = subprocess.run(
            [sys.executable, str(RUNNER_PATH), "--test-version", "v30", "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(p_tv.returncode, 0, p_tv.stderr)
        tv_out = json.loads(p_tv.stdout)
        self.assertTrue(tv_out["ok"])
        self.assertEqual(tv_out["layers_passed"], 10)

        # --run-scenario --json
        p_sc = subprocess.run(
            [sys.executable, str(RUNNER_PATH), "--run-scenario", "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(p_sc.returncode, 0, p_sc.stderr)
        sc_out = json.loads(p_sc.stdout)
        self.assertTrue(sc_out["ok"])
        self.assertTrue(sc_out["scenario"]["scenario_passed"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
