#!/usr/bin/env python3
"""JakeBrain Unified 90-Layer Ladder Orchestrator (`versions/ladder_runner.py`).

Dynamically discovers and loads `v22` through `v30` (`versions/vXX/engine.py`),
executes individual layers, runs per-version self-tests, enforces the sequential
promotion gate (`v21 -> v22 -> ... -> v30`), executes the 9-version cross-layer
co-founder scenario, and emits deterministic reproducible ProofPacket JSON.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

THIS_FILE = Path(__file__).resolve()
VERSIONS_DIR = THIS_FILE.parent
SKILL_ROOT = VERSIONS_DIR.parent

if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

from versions.v30 import engine as v30_engine  # noqa: E402


def _normalize_version_arg(raw_ver: str) -> str:
    cleaned = str(raw_ver).strip().lower()
    if cleaned.isdigit():
        cleaned = f"v{cleaned}"
    return cleaned


def _normalize_layer_arg(raw_layer: str) -> int:
    cleaned = str(raw_layer).strip()
    if cleaned.isdigit():
        return int(cleaned)
    m = re.search(r"L?0*(\d+)$", cleaned, flags=re.IGNORECASE)
    if m:
        return int(m.group(1))
    raise ValueError(f"Cannot parse layer number from {raw_layer!r}; expected 1..10 or L01..L10")


def _print_output(data: Dict[str, Any], as_json: bool, human_lines: Optional[List[str]] = None) -> None:
    if as_json or not human_lines:
        print(json.dumps(data, indent=2, sort_keys=True, default=str))
    else:
        for line in human_lines:
            print(line)


def cmd_inventory(versions_dir: Path, as_json: bool) -> int:
    r1 = v30_engine.run_layer(1, {"versions_dir": str(versions_dir)})
    graph = r1["result"]

    versions_list: List[Dict[str, Any]] = []
    for ver in v30_engine.EXPECTED_VERSIONS:
        vinfo = graph["versions"][ver]
        versions_list.append(
            {
                "version": ver,
                "domain": vinfo["domain"],
                "title": vinfo["title"],
                "status": vinfo["status"],
                "layer_count": vinfo["layer_count"],
                "layers": vinfo["layers"],
                "missing_layers": vinfo["missing_layers"],
                "errors": vinfo["errors"],
            }
        )

    out = {
        "ok": bool(r1.get("ok")) and len(graph["invalid_versions"]) == 0,
        "command": "inventory",
        "versions_dir": str(versions_dir),
        "expected": v30_engine.EXPECTED_TOTAL_LAYERS,
        "expected_layers": v30_engine.EXPECTED_TOTAL_LAYERS,
        "expected_versions": len(v30_engine.EXPECTED_VERSIONS),
        "discovered_versions": graph["loaded_versions"],
        "pending_versions": graph["pending_versions"],
        "invalid_versions": graph["invalid_versions"],
        "discovered_version_count": graph["loaded_version_count"],
        "discovered_layers": graph["loaded_layer_count"],
        "missing_layer_count": len(graph["missing_layers"]),
        "all_90_present": graph["all_90_present"],
        "graph_digest": graph["graph_digest"],
        "versions": versions_list,
    }

    human = [
        f"JakeBrain Ladder Inventory ({out['discovered_layers']}/{out['expected']} layers across {out['discovered_version_count']}/{out['expected_versions']} versions)",
    ]
    for v in versions_list:
        human.append(f"  - {v['version']} [{v['status'].upper()}] ({v['layer_count']}/10 layers): {v['title']}")

    _print_output(out, as_json, human)
    return 0 if out["ok"] else 1


def cmd_run_single_layer(
    versions_dir: Path,
    version_raw: str,
    layer_raw: str,
    payload_raw: Optional[str],
    as_json: bool,
) -> int:
    ver = _normalize_version_arg(version_raw)
    try:
        layer_num = _normalize_layer_arg(layer_raw)
    except ValueError as exc:
        err = {"ok": False, "command": "run_layer", "version": ver, "error": str(exc)}
        _print_output(err, True)
        return 2

    if payload_raw is not None:
        try:
            parsed_payload = json.loads(payload_raw)
            if not isinstance(parsed_payload, dict):
                raise ValueError("--payload JSON must decode to an object/dict")
        except Exception as exc:
            err = {"ok": False, "command": "run_layer", "version": ver, "layer_num": layer_num, "error": f"Invalid --payload JSON: {exc}"}
            _print_output(err, True)
            return 2
    else:
        parsed_payload = None

    try:
        mod = v30_engine._load_version_module(ver, versions_dir)
    except FileNotFoundError as exc:
        err = {"ok": False, "command": "run_layer", "version": ver, "layer_num": layer_num, "status": "MISSING_VERSION", "error": str(exc)}
        _print_output(err, True)
        return 2
    except Exception as exc:
        err = {"ok": False, "command": "run_layer", "version": ver, "layer_num": layer_num, "status": "IMPORT_ERROR", "error": str(exc)}
        _print_output(err, True)
        return 1

    used_default_fixture = False
    call_payload = dict(parsed_payload) if parsed_payload is not None else {}
    if ver == "v30" and "versions_dir" not in call_payload and versions_dir != VERSIONS_DIR:
        call_payload["versions_dir"] = str(versions_dir)

    res = mod.run_layer(layer_num, call_payload)
    if parsed_payload is None and not bool(res.get("ok")):
        default_builder = getattr(mod, "_default_pipeline_payloads", None)
        if callable(default_builder):
            try:
                defaults = default_builder(None)
                if isinstance(defaults, dict) and layer_num in defaults and isinstance(defaults[layer_num], dict):
                    res = mod.run_layer(layer_num, dict(defaults[layer_num]))
                    used_default_fixture = True
            except Exception:
                pass

    out = {
        "ok": bool(res.get("ok")),
        "command": "run_layer",
        "version": ver,
        "layer_num": layer_num,
        "used_default_fixture_payload": used_default_fixture,
        "execution": res,
    }
    human = [
        f"[{ 'PASS' if out['ok'] else 'FAIL' }] {ver}.L{layer_num:02d} ({res.get('name', 'unknown')}) in {res.get('duration_ms', 0.0)} ms"
    ]
    _print_output(out, as_json, human)
    return 0 if out["ok"] else 1


def cmd_test_version(versions_dir: Path, version_raw: str, as_json: bool) -> int:
    ver = _normalize_version_arg(version_raw)
    t0 = time.perf_counter()
    try:
        mod = v30_engine._load_version_module(ver, versions_dir)
    except FileNotFoundError as exc:
        err = {"ok": False, "command": "test_version", "version": ver, "status": "MISSING_VERSION", "error": str(exc)}
        _print_output(err, True)
        return 2
    except Exception as exc:
        err = {"ok": False, "command": "test_version", "version": ver, "status": "IMPORT_ERROR", "error": str(exc)}
        _print_output(err, True)
        return 1

    raw_st = mod.self_test()
    dur_ms = (time.perf_counter() - t0) * 1000.0
    norm = v30_engine._normalize_self_test_result(ver, raw_st, dur_ms)
    out = {
        "ok": norm["ok"],
        "command": "test_version",
        "version": ver,
        "title": getattr(mod, "TITLE", ver),
        "layers_passed": norm["layers_passed"],
        "layers_failed": norm["layers_failed"],
        "layers_total": norm["layers_total"],
        "invariants_count": norm["invariants_count"],
        "duration_ms": norm["duration_ms"],
        "failing_layers": norm["failing_layers"],
        "self_test": raw_st,
    }
    human = [
        f"[{ 'PASS' if out['ok'] else 'FAIL' }] {ver} self_test: {out['layers_passed']}/{out['layers_total']} layers passed ({out['duration_ms']} ms)"
    ]
    _print_output(out, as_json, human)
    return 0 if out["ok"] else 1


def cmd_check_all(versions_dir: Path, strict_v30: bool, as_json: bool) -> int:
    t0 = time.perf_counter()
    shared_memo: Dict[str, Any] = {}
    graph_res, st_map = v30_engine._evaluate_all_discovered_self_tests(versions_dir, state=None, memo=shared_memo)

    # For v30 inside check-all, run the full v30.self_test() when default versions_dir is used
    if "v30" in graph_res["loaded_versions"] and versions_dir.resolve() == VERSIONS_DIR.resolve():
        t30 = time.perf_counter()
        st_v30_raw = v30_engine.self_test()
        st_map["v30"] = v30_engine._normalize_self_test_result("v30", st_v30_raw, (time.perf_counter() - t30) * 1000.0)

    telemetry_res, _ = v30_engine.cognitive_telemetry_profiler(
        {"versions_dir": str(versions_dir), "_memo": shared_memo},
    )
    regression_res, _ = v30_engine.cross_version_regression_matrix(
        {
            "versions_dir": str(versions_dir),
            "self_test_map": st_map,
            "loaded_versions": graph_res["loaded_versions"],
            "pending_versions": graph_res["pending_versions"],
        }
    )
    promo_res, _ = v30_engine.sequential_ladder_promotion_gate(
        {"versions_dir": str(versions_dir), "self_test_map": st_map}
    )
    cmd_str = f"python3 {THIS_FILE} --check-all" + (" --strict-v30" if strict_v30 else "") + (" --json" if as_json else "")
    proof_res, _ = v30_engine.reproducible_proof_packager(
        {
            "versions_dir": str(versions_dir),
            "graph": graph_res,
            "self_test_map": st_map,
            "executed_commands": [cmd_str],
        }
    )
    seal_res, _ = v30_engine.v30_apex_readiness_seal(
        {
            "versions_dir": str(versions_dir),
            "self_test_map": st_map,
            "packet_sha256": proof_res["packet_sha256"],
        }
    )

    if strict_v30:
        exit_ok = (
            seal_res["seal"] == "CERTIFIED_V30"
            and promo_res["v30_promoted"] is True
            and seal_res["passed_layers"] == v30_engine.EXPECTED_TOTAL_LAYERS
            and seal_res["failing_layer_count"] == 0
            and seal_res["missing_layer_count"] == 0
        )
    else:
        exit_ok = (
            seal_res["failing_layer_count"] == 0
            and not regression_res["regression_detected"]
            and len(graph_res["invalid_versions"]) == 0
            and len(graph_res["loaded_versions"]) >= 1
        )

    out = {
        "ok": exit_ok,
        "command": "check_all",
        "strict_v30": strict_v30,
        "seal": seal_res["seal"],
        "certified_v30": seal_res["certified_v30"],
        "passed_layers": seal_res["passed_layers"],
        "expected_layers": v30_engine.EXPECTED_TOTAL_LAYERS,
        "missing_layers": seal_res["missing_layers"],
        "failing_layers": seal_res["failing_layers"],
        "highest_certified_version": promo_res["highest_certified_version"],
        "promotion": promo_res,
        "regression_matrix": regression_res,
        "telemetry": telemetry_res,
        "proof_packet": proof_res,
        "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
    }

    human = [
        f"JakeBrain Ladder Gate: seal={out['seal']} | passed={out['passed_layers']}/{out['expected_layers']} layers | highest_promoted={out['highest_certified_version']} | strict_v30={strict_v30} -> {'PASS' if exit_ok else 'FAIL'}",
        f"ProofPacket Subject: {proof_res['subject']} | SHA-256: {proof_res['packet_sha256']}",
    ]
    _print_output(out, as_json, human)
    return 0 if exit_ok else 1


def cmd_run_scenario(versions_dir: Path, payload_raw: Optional[str], as_json: bool) -> int:
    t0 = time.perf_counter()
    scenario_payload: Dict[str, Any] = {"versions_dir": str(versions_dir)}
    if payload_raw is not None:
        try:
            extra = json.loads(payload_raw)
            if not isinstance(extra, dict):
                raise ValueError("--payload JSON must decode to a dict")
            scenario_payload.update(extra)
        except Exception as exc:
            err = {"ok": False, "command": "run_scenario", "error": f"Invalid --payload JSON: {exc}"}
            _print_output(err, True)
            return 2

    l08_res = v30_engine.run_layer(8, scenario_payload)
    spine_res = v30_engine.run_layer(2, {"versions_dir": str(versions_dir)})
    proof_res = v30_engine.run_layer(
        9,
        {
            "versions_dir": str(versions_dir),
            "executed_commands": [f"python3 {THIS_FILE} --run-scenario" + (" --json" if as_json else "")],
        },
    )

    ok = bool(l08_res.get("ok")) and bool(l08_res.get("result", {}).get("scenario_passed")) and bool(spine_res.get("ok"))
    out = {
        "ok": ok,
        "command": "run_scenario",
        "scenario": l08_res.get("result", {}),
        "cognitive_spine": spine_res.get("result", {}),
        "proof_packet": proof_res.get("result", {}),
        "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
    }
    human = [
        f"[{ 'PASS' if ok else 'FAIL' }] E2E Co-Founder Scenario: {out['scenario'].get('stages_passed', 0)}/{out['scenario'].get('stages_total', 9)} stages passed",
        f"Live engines invoked: {out['scenario'].get('live_engines_invoked', [])}",
        f"Brief: {out['scenario'].get('cofounder_brief', '')}",
    ]
    _print_output(out, as_json, human)
    return 0 if ok else 1


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ladder_runner.py",
        description="JakeBrain Unified 90-Layer Ladder Orchestrator (v22..v30)",
    )
    parser.add_argument("--inventory", action="store_true", help="List discovered versions v22..v30 and their 10 layers (expected: 90).")
    parser.add_argument("--version", type=str, default=None, help="Target version (e.g. v24 or v30) for single-layer execution.")
    parser.add_argument("--layer", type=str, default=None, help="Layer number (1..10 or L01..L10) to run with --version.")
    parser.add_argument("--payload", type=str, default=None, help="JSON object payload string for --layer or --run-scenario.")
    parser.add_argument("--test-version", type=str, default=None, help="Run self_test() for a specific version (e.g. v30).")
    parser.add_argument("--check-all", action="store_true", help="Run sequential promotion gate v21 -> v22 -> ... -> v30 across all 90 layers.")
    parser.add_argument("--strict-v30", action="store_true", help="With --check-all, exit 0 ONLY if all 9 versions x 10 layers = 90/90 pass.")
    parser.add_argument("--run-scenario", action="store_true", help="Run v30.L08 end-to-end cognitive scenario across all loaded versions.")
    parser.add_argument("--versions-dir", type=str, default=None, help="Optional override path for versions/ root directory.")
    parser.add_argument("--json", action="store_true", help="Emit deterministic structured JSON output.")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    vdir = Path(args.versions_dir).expanduser().resolve() if args.versions_dir else VERSIONS_DIR

    if args.inventory:
        return cmd_inventory(vdir, args.json)
    if args.test_version:
        return cmd_test_version(vdir, args.test_version, args.json)
    if args.check_all:
        return cmd_check_all(vdir, args.strict_v30, args.json)
    if args.run_scenario:
        return cmd_run_scenario(vdir, args.payload, args.json)
    if args.version and args.layer is not None:
        return cmd_run_single_layer(vdir, args.version, args.layer, args.payload, args.json)
    if args.version and args.layer is None:
        parser.error("--version requires --layer N (or use --test-version vXX)")

    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
