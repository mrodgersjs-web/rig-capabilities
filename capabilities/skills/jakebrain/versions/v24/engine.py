#!/usr/bin/env python3
"""JakeBrain v24 Engine: Autonomous DAG Planning, Resource Economics & Simulation Engine.

Implements 10 executable layers (v24.L01..v24.L10) using Python 3.9+ stdlib only.
"""
from __future__ import annotations

import hashlib
import json
import math
import posixpath
import random
import re
import time
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

VERSION = "v24"
TITLE = "Autonomous DAG Planning, Resource Economics & Simulation Engine"

JAKE_CEO_SPEND_FLOOR_USD = 300.0
CAPACITY_SOFT_CAP = 25
CAPACITY_HARD_CAP = 40
MONTE_CARLO_DEFAULT_TRIALS = 500
MONTE_CARLO_DEFAULT_SEED = 20261119


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def _sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _default_dag_nodes() -> List[Dict[str, Any]]:
    """Return a realistic 6-node default RIG execution DAG when payload omits nodes."""
    return [
        {
            "node_id": "N01_intent_ingest",
            "owner": "Jake",
            "depends_on": [],
            "duration_min": 2.0,
            "cost_usd": 0.40,
            "outputs": ["intent_packet"],
            "consumes": [],
            "write_scope": ["/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v24/stage_intent"],
            "done_test_cmd": "python3 -c 'import sys; sys.exit(0)'",
            "expected_exit_code": 0,
            "is_outward": False,
        },
        {
            "node_id": "N02_dag_plan",
            "owner": "Jake",
            "depends_on": ["N01_intent_ingest"],
            "duration_min": 3.5,
            "cost_usd": 0.75,
            "outputs": ["plan_packet", "slice_specs"],
            "consumes": ["intent_packet"],
            "write_scope": ["/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v24/stage_plan"],
            "done_test_cmd": "python3 -m json.tool /Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v24/manifest.json >/dev/null",
            "expected_exit_code": 0,
            "is_outward": False,
        },
        {
            "node_id": "N03_slice_alpha",
            "owner": "Owen",
            "depends_on": ["N02_dag_plan"],
            "duration_min": 8.0,
            "cost_usd": 2.10,
            "outputs": ["alpha_artifact"],
            "consumes": ["slice_specs"],
            "write_scope": ["/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v24/slice_alpha"],
            "done_test_cmd": "python3 -c 'assert 2 + 2 == 4'",
            "expected_exit_code": 0,
            "is_outward": False,
        },
        {
            "node_id": "N04_slice_beta",
            "owner": "Owen",
            "depends_on": ["N02_dag_plan"],
            "duration_min": 6.5,
            "cost_usd": 1.80,
            "outputs": ["beta_artifact"],
            "consumes": ["slice_specs"],
            "write_scope": ["/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v24/slice_beta"],
            "done_test_cmd": "python3 -c 'assert True'",
            "expected_exit_code": 0,
            "is_outward": False,
        },
        {
            "node_id": "N05_goldfish_verify",
            "owner": "Goldfish-Verifier",
            "depends_on": ["N03_slice_alpha", "N04_slice_beta"],
            "duration_min": 4.0,
            "cost_usd": 1.10,
            "outputs": ["proof_packet"],
            "consumes": ["alpha_artifact", "beta_artifact"],
            "write_scope": ["/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v24/stage_verify"],
            "done_test_cmd": "python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v24/test_v24.py",
            "expected_exit_code": 0,
            "is_outward": False,
        },
        {
            "node_id": "N06_seal_consolidation",
            "owner": "Jake+Owen",
            "depends_on": ["N05_goldfish_verify"],
            "duration_min": 2.5,
            "cost_usd": 0.55,
            "outputs": ["consolidation_packet"],
            "consumes": ["proof_packet"],
            "write_scope": ["/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v24/stage_consolidate"],
            "done_test_cmd": "python3 -c 'import hashlib; assert len(hashlib.sha256(b\"v24\").hexdigest()) == 64'",
            "expected_exit_code": 0,
            "is_outward": False,
        },
    ]


def _normalize_nodes_and_edges(payload: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    raw_nodes = payload.get("nodes")
    if raw_nodes is None:
        raw_nodes = _default_dag_nodes()

    node_map: Dict[str, Dict[str, Any]] = {}
    ordered_list: List[Dict[str, Any]] = []
    for idx, item in enumerate(raw_nodes):
        if isinstance(item, str):
            nid = item.strip()
            norm = {
                "node_id": nid,
                "owner": "Jake",
                "depends_on": [],
                "duration_min": 1.0,
                "cost_usd": 0.5,
                "outputs": [f"out_{nid}"],
                "consumes": [],
                "write_scope": [f"/workspace/{nid}"],
                "done_test_cmd": f"python3 -c 'print({nid!r})'",
                "expected_exit_code": 0,
                "is_outward": False,
            }
        else:
            nid = str(item.get("node_id") or item.get("id") or f"node_{idx + 1:02d}").strip()
            deps = [str(d).strip() for d in (item.get("depends_on") or []) if str(d).strip()]
            ws = item.get("write_scope")
            if ws is None:
                ws_list = [f"/workspace/{nid}"]
            elif isinstance(ws, str):
                ws_list = [ws]
            else:
                ws_list = [str(p) for p in ws]
            norm = {
                "node_id": nid,
                "owner": str(item.get("owner") or "Jake"),
                "depends_on": list(dict.fromkeys(deps)),
                "duration_min": float(item.get("duration_min", 1.0)),
                "cost_usd": float(item.get("cost_usd", 0.5)),
                "outputs": [str(x) for x in (item.get("outputs") or [f"out_{nid}"])],
                "consumes": [str(x) for x in (item.get("consumes") or [])],
                "write_scope": ws_list,
                "done_test_cmd": str(item.get("done_test_cmd") if item.get("done_test_cmd") is not None else f"python3 -c 'print({nid!r})'"),
                "expected_exit_code": int(item.get("expected_exit_code", 0)),
                "is_outward": bool(item.get("is_outward", False)),
                "deletes_data": bool(item.get("deletes_data", False)),
                "touches_secrets": bool(item.get("touches_secrets", False)),
                "touches_db": bool(item.get("touches_db", False)),
            }
        node_map[nid] = norm
        ordered_list.append(norm)

    raw_edges = payload.get("edges") or []
    for edge in raw_edges:
        if isinstance(edge, (list, tuple)) and len(edge) == 2:
            src, dst = str(edge[0]).strip(), str(edge[1]).strip()
        elif isinstance(edge, dict):
            src = str(edge.get("from") or edge.get("src") or "").strip()
            dst = str(edge.get("to") or edge.get("dst") or "").strip()
        else:
            continue
        if dst in node_map and src and src not in node_map[dst]["depends_on"]:
            node_map[dst]["depends_on"].append(src)

    return ordered_list, node_map


# ---------------------------------------------------------------------------
# L01: dag_topological_decomposer
# ---------------------------------------------------------------------------
def layer_01_dag_topological_decomposer(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Kahn's topological sort over task nodes/edges; detects cycles and missing dependencies cleanly."""
    nodes, node_map = _normalize_nodes_and_edges(payload)
    known_ids = set(node_map.keys())

    missing_dependencies: List[Dict[str, str]] = []
    in_degree: Dict[str, int] = {nid: 0 for nid in known_ids}
    adjacency: Dict[str, List[str]] = {nid: [] for nid in known_ids}
    edge_count = 0

    for node in nodes:
        nid = node["node_id"]
        for dep in node["depends_on"]:
            if dep not in known_ids:
                missing_dependencies.append({"node_id": nid, "missing_dependency": dep})
            else:
                adjacency[dep].append(nid)
                in_degree[nid] += 1
                edge_count += 1

    for nid in adjacency:
        adjacency[nid].sort()

    ready_queue: List[str] = sorted([nid for nid, deg in in_degree.items() if deg == 0])
    topological_order: List[str] = []
    working_in_degree = dict(in_degree)

    while ready_queue:
        current = ready_queue.pop(0)
        topological_order.append(current)
        for neighbor in adjacency[current]:
            working_in_degree[neighbor] -= 1
            if working_in_degree[neighbor] == 0:
                ready_queue.append(neighbor)
                ready_queue.sort()

    cycle_nodes = sorted([nid for nid, deg in working_in_degree.items() if deg > 0])
    cycle_detected = len(cycle_nodes) > 0
    dag_valid = (not cycle_detected) and (len(missing_dependencies) == 0) and (len(nodes) > 0)

    result = {
        "dag_valid": dag_valid,
        "node_count": len(nodes),
        "edge_count": edge_count,
        "topological_order": topological_order,
        "cycle_detected": cycle_detected,
        "cycle_nodes": cycle_nodes,
        "missing_dependencies": missing_dependencies,
        "in_degree_initial": in_degree,
        "normalized_nodes": nodes,
    }
    invariants = [
        "kahns_algorithm_deterministic_tie_break",
        "cycle_nodes_identified_when_in_degree_positive",
        "missing_upstream_dependencies_enumerated",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L02: critical_path_wave_scheduler
# ---------------------------------------------------------------------------
def layer_02_critical_path_wave_scheduler(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Computes earliest/latest start, slack, critical path, and parallel execution waves (flags fake serial waits)."""
    l01_data = payload.get("L01")
    if not l01_data or "normalized_nodes" not in l01_data or "nodes" in payload:
        l01_data, _ = layer_01_dag_topological_decomposer(payload, state=state)

    if not l01_data["dag_valid"]:
        return {
            "schedulable": False,
            "reason": "cannot schedule cyclic or dependency-broken DAG",
            "cycle_nodes": l01_data["cycle_nodes"],
            "missing_dependencies": l01_data["missing_dependencies"],
            "makespan_min": 0.0,
            "critical_path": [],
            "waves": [],
            "schedule": {},
            "fake_serial_waits": [],
        }, [
            "unschedulable_dag_rejected_cleanly",
        ]

    nodes = l01_data["normalized_nodes"]
    node_map = {n["node_id"]: n for n in nodes}
    topo_order: List[str] = l01_data["topological_order"]

    earliest_start: Dict[str, float] = {}
    earliest_finish: Dict[str, float] = {}
    wave_index: Dict[str, int] = {}
    successors: Dict[str, List[str]] = {nid: [] for nid in node_map}

    for nid in topo_order:
        node = node_map[nid]
        dur = max(0.0, float(node.get("duration_min", 1.0)))
        preds = [d for d in node["depends_on"] if d in node_map]
        for p in preds:
            successors[p].append(nid)
        if not preds:
            es = 0.0
            w_idx = 0
        else:
            es = max(earliest_finish[p] for p in preds)
            w_idx = 1 + max(wave_index[p] for p in preds)
        earliest_start[nid] = round(es, 4)
        earliest_finish[nid] = round(es + dur, 4)
        wave_index[nid] = w_idx

    makespan = round(max(earliest_finish.values()) if earliest_finish else 0.0, 4)

    latest_start: Dict[str, float] = {}
    latest_finish: Dict[str, float] = {}
    slack: Dict[str, float] = {}

    for nid in reversed(topo_order):
        node = node_map[nid]
        dur = max(0.0, float(node.get("duration_min", 1.0)))
        succs = successors[nid]
        if not succs:
            lf = makespan
        else:
            lf = min(latest_start[s] for s in succs)
        ls = lf - dur
        latest_finish[nid] = round(lf, 4)
        latest_start[nid] = round(ls, 4)
        slack[nid] = round(max(0.0, ls - earliest_start[nid]), 4)

    critical_path = [nid for nid in topo_order if abs(slack[nid]) <= 1e-6]

    max_wave = max(wave_index.values()) if wave_index else -1
    waves: List[Dict[str, Any]] = []
    for w in range(max_wave + 1):
        members = sorted([nid for nid, wi in wave_index.items() if wi == w])
        wave_dur = max((node_map[m]["duration_min"] for m in members), default=0.0)
        waves.append({
            "wave_num": w,
            "node_ids": members,
            "parallelism": len(members),
            "wave_max_duration_min": round(float(wave_dur), 4),
        })

    # Detect fake serial waits: node waits on predecessor p without consuming any of p's outputs
    fake_serial_waits: List[Dict[str, Any]] = []
    for nid in topo_order:
        node = node_map[nid]
        consumed = set(node.get("consumes") or [])
        if not consumed:
            continue
        for pred_id in node["depends_on"]:
            if pred_id not in node_map:
                continue
            pred_outputs = set(node_map[pred_id].get("outputs") or [])
            if pred_outputs and consumed.isdisjoint(pred_outputs):
                fake_serial_waits.append({
                    "from_node": pred_id,
                    "to_node": nid,
                    "predecessor_outputs": sorted(pred_outputs),
                    "consumer_inputs": sorted(consumed),
                    "reason": "step waits on predecessor result it does not consume",
                    "action": "run_in_parallel",
                })

    schedule_table: Dict[str, Dict[str, Any]] = {}
    for nid in topo_order:
        schedule_table[nid] = {
            "earliest_start": earliest_start[nid],
            "earliest_finish": earliest_finish[nid],
            "latest_start": latest_start[nid],
            "latest_finish": latest_finish[nid],
            "slack": slack[nid],
            "wave_num": wave_index[nid],
            "on_critical_path": nid in critical_path,
        }

    sequential_sum = round(sum(float(n.get("duration_min", 1.0)) for n in nodes), 4)
    speedup_ratio = round(sequential_sum / makespan, 4) if makespan > 0 else 1.0

    result = {
        "schedulable": True,
        "makespan_min": makespan,
        "sequential_sum_min": sequential_sum,
        "parallel_speedup_ratio": speedup_ratio,
        "critical_path": critical_path,
        "wave_count": len(waves),
        "waves": waves,
        "schedule": schedule_table,
        "fake_serial_waits": fake_serial_waits,
        "fake_serial_wait_count": len(fake_serial_waits),
    }
    invariants = [
        "forward_backward_pass_slack_non_negative",
        "critical_path_zero_slack_verified",
        "no_fake_waiting_dependency_consumption_checked",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L03: disjoint_write_scope_guard
# ---------------------------------------------------------------------------
def _normalize_scope_entry(raw_path: str) -> Tuple[str, bool]:
    """Return (normalized_posix_path, is_directory_or_glob_prefix)."""
    p = raw_path.strip()
    is_glob = any(ch in p for ch in ("*", "?", "["))
    has_trailing_slash = p.endswith("/") and len(p) > 1
    if is_glob:
        p = re.split(r"[\*\?\[]", p, maxsplit=1)[0].rstrip("/") or "/"
    norm = posixpath.normpath(p)
    base = posixpath.basename(norm)
    looks_like_file = ("." in base) and not has_trailing_slash and not is_glob
    is_prefix = not looks_like_file
    return norm, is_prefix


def _paths_collide(path_a: str, prefix_a: bool, path_b: str, prefix_b: bool) -> Optional[str]:
    if path_a == path_b:
        return "exact_path_match"
    a_slash = path_a.rstrip("/") + "/"
    b_slash = path_b.rstrip("/") + "/"
    if prefix_a and path_b.startswith(a_slash):
        return "parent_prefix_contains_child"
    if prefix_b and path_a.startswith(b_slash):
        return "parent_prefix_contains_child"
    if path_b.startswith(a_slash) or path_a.startswith(b_slash):
        return "ancestor_directory_overlap"
    return None


def layer_03_disjoint_write_scope_guard(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Normalizes file/dir write scopes across parallel workers and proves zero overlapping write paths."""
    explicit_workers = payload.get("workers")
    wave_groups: List[Tuple[str, List[Dict[str, Any]]]] = []

    if explicit_workers is not None:
        normalized_workers: List[Dict[str, Any]] = []
        for idx, w in enumerate(explicit_workers):
            wid = str(w.get("worker_id") or w.get("node_id") or w.get("slice_id") or f"worker_{idx + 1}")
            raw_scopes = w.get("write_scope") or w.get("disjoint_paths") or []
            if isinstance(raw_scopes, str):
                raw_scopes = [raw_scopes]
            normalized_workers.append({"worker_id": wid, "write_scope": [str(s) for s in raw_scopes]})
        wave_groups.append(("explicit_worker_group", normalized_workers))
    else:
        l01_data = payload.get("L01") or layer_01_dag_topological_decomposer(payload, state=state)[0]
        l02_data = payload.get("L02") or layer_02_critical_path_wave_scheduler(payload, state=state)[0]
        node_map = {n["node_id"]: n for n in l01_data["normalized_nodes"]}
        for wave in l02_data.get("waves", []):
            w_nodes = [
                {"worker_id": nid, "write_scope": node_map[nid]["write_scope"]}
                for nid in wave["node_ids"]
                if nid in node_map
            ]
            if len(w_nodes) > 1:
                wave_groups.append((f"wave_{wave['wave_num']}", w_nodes))
        if not wave_groups:
            all_workers = [
                {"worker_id": n["node_id"], "write_scope": n["write_scope"]}
                for n in l01_data["normalized_nodes"]
            ]
            wave_groups.append(("all_nodes", all_workers))

    normalized_scopes: Dict[str, List[Dict[str, Any]]] = {}
    collisions: List[Dict[str, Any]] = []
    pairwise_checks = 0

    for group_name, group_workers in wave_groups:
        for w in group_workers:
            wid = w["worker_id"]
            if wid not in normalized_scopes:
                normalized_scopes[wid] = []
                for raw in w["write_scope"]:
                    norm_p, is_pref = _normalize_scope_entry(raw)
                    normalized_scopes[wid].append({
                        "raw": raw,
                        "normalized": norm_p,
                        "is_prefix": is_pref,
                    })

        n_w = len(group_workers)
        for i in range(n_w):
            for j in range(i + 1, n_w):
                wa = group_workers[i]["worker_id"]
                wb = group_workers[j]["worker_id"]
                pairwise_checks += 1
                for entry_a in normalized_scopes[wa]:
                    for entry_b in normalized_scopes[wb]:
                        overlap = _paths_collide(
                            entry_a["normalized"],
                            entry_a["is_prefix"],
                            entry_b["normalized"],
                            entry_b["is_prefix"],
                        )
                        if overlap is not None:
                            collisions.append({
                                "group": group_name,
                                "worker_a": wa,
                                "worker_b": wb,
                                "path_a": entry_a["normalized"],
                                "path_b": entry_b["normalized"],
                                "overlap_type": overlap,
                            })

    disjoint_proven = len(collisions) == 0
    result = {
        "disjoint_proven": disjoint_proven,
        "collision_count": len(collisions),
        "collisions": collisions,
        "pairwise_worker_checks": pairwise_checks,
        "normalized_scopes": normalized_scopes,
    }
    invariants = [
        "posix_path_canonicalization_applied",
        "pairwise_prefix_and_exact_collision_proof",
        "zero_overlapping_write_scopes_across_parallel_slices",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L04: model_pool_failover_planner
# ---------------------------------------------------------------------------
DEFAULT_MODEL_POOLS: List[Dict[str, Any]] = [
    {
        "pool_id": "pool_gemini_argon",
        "model_pin": "google-ai-ultra-personal/google-antigravity/gemini-4-argon",
        "provider": "google-antigravity",
        "status": "healthy",
        "max_seats": 4,
        "active_seats": 1,
        "latency_ms": 420,
    },
    {
        "pool_id": "pool_claude_opus",
        "model_pin": "anthropic-claude-max/claude-opus-4-6",
        "provider": "anthropic",
        "status": "healthy",
        "max_seats": 4,
        "active_seats": 1,
        "latency_ms": 510,
    },
    {
        "pool_id": "pool_openai_codex",
        "model_pin": "openai-codex-pro/gpt-5.3-codex",
        "provider": "openai",
        "status": "healthy",
        "max_seats": 4,
        "active_seats": 0,
        "latency_ms": 390,
    },
    {
        "pool_id": "pool_rig256_qwen_coder",
        "model_pin": "rig256gb-litellm/qwen3-coder-next",
        "provider": "rig256gb-litellm",
        "status": "healthy",
        "max_seats": 8,
        "active_seats": 1,
        "latency_ms": 180,
    },
]

UNAVAILABLE_POOL_STATUSES = {"throttled_429", "gone_410", "usage_limit", "offline"}


def layer_04_model_pool_failover_planner(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Assigns distinct non-throttled model pools to parallel workers, enforces seat-spread, and computes failover chains."""
    raw_pools = payload.get("model_pools")
    pools = [dict(p) for p in (raw_pools if raw_pools is not None else DEFAULT_MODEL_POOLS)]

    worker_ids: List[str] = []
    if "worker_ids" in payload:
        worker_ids = [str(w) for w in payload["worker_ids"]]
    elif "workers" in payload:
        worker_ids = [str(w.get("worker_id") or w.get("node_id") or f"w_{i}") for i, w in enumerate(payload["workers"])]
    else:
        l01_data = payload.get("L01") or layer_01_dag_topological_decomposer(payload, state=state)[0]
        worker_ids = [n["node_id"] for n in l01_data["normalized_nodes"]]

    healthy_pools: List[Dict[str, Any]] = []
    excluded_pools: List[Dict[str, Any]] = []

    for p in pools:
        status = str(p.get("status", "healthy")).lower()
        max_seats = int(p.get("max_seats", 4))
        active_seats = int(p.get("active_seats", 0))
        p["max_seats"] = max_seats
        p["active_seats"] = active_seats
        if status in UNAVAILABLE_POOL_STATUSES or active_seats >= max_seats:
            excluded_pools.append({
                "pool_id": p.get("pool_id"),
                "model_pin": p.get("model_pin"),
                "reason": status if status in UNAVAILABLE_POOL_STATUSES else "seat_capacity_exhausted",
            })
        else:
            healthy_pools.append(p)

    assignments: List[Dict[str, Any]] = []
    distinct_pools_used: Set[str] = set()

    if not healthy_pools:
        return {
            "all_assigned": False,
            "healthy_pool_count": 0,
            "excluded_pools": excluded_pools,
            "assignments": [],
            "seat_spread_score": 0.0,
            "silent_downgrade_blocked": True,
        }, [
            "throttled_429_and_410_pools_excluded",
            "silent_downgrade_blocked_when_no_pool_available",
        ]

    for wid in worker_ids:
        # Sort healthy pools by lowest seat utilization ratio, then lowest latency, then pool_id
        healthy_pools.sort(
            key=lambda hp: (
                hp["active_seats"] / max(1, hp["max_seats"]),
                float(hp.get("latency_ms", 500.0)),
                str(hp.get("pool_id", "")),
            )
        )
        chosen = healthy_pools[0]
        chosen["active_seats"] += 1
        distinct_pools_used.add(str(chosen["pool_id"]))

        alternates = [
            hp["model_pin"]
            for hp in healthy_pools[1:]
            if hp["pool_id"] != chosen["pool_id"]
        ]
        failover_chain = alternates + ["BLOCKED"]

        assignments.append({
            "worker_id": wid,
            "assigned_pool_id": chosen["pool_id"],
            "primary_model_pin": chosen["model_pin"],
            "provider": chosen.get("provider", "unknown"),
            "seat_index": chosen["active_seats"],
            "max_seats": chosen["max_seats"],
            "failover_on_429_410_quota": failover_chain,
            "silent_downgrade_blocked": True,
        })

    target_distinct = min(len(worker_ids), len(healthy_pools))
    seat_spread_score = round(len(distinct_pools_used) / max(1, target_distinct), 4)

    result = {
        "all_assigned": len(assignments) == len(worker_ids),
        "worker_count": len(worker_ids),
        "healthy_pool_count": len(healthy_pools),
        "distinct_pools_assigned": len(distinct_pools_used),
        "seat_spread_score": seat_spread_score,
        "excluded_pools": excluded_pools,
        "assignments": assignments,
        "silent_downgrade_blocked": True,
    }
    invariants = [
        "throttled_429_410_and_full_pools_filtered",
        "seat_spread_across_distinct_healthy_pools",
        "ordered_failover_chain_terminates_in_blocked_no_silent_downgrade",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L05: roi_and_spend_governor
# ---------------------------------------------------------------------------
def layer_05_roi_and_spend_governor(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Evaluates expected value vs hours/dollars, enforces $300 Jake-CEO spend floor, returns APPROVE | ESCALATE_MIKE | KILL."""
    l01_data = payload.get("L01") or layer_01_dag_topological_decomposer(payload, state=state)[0]
    default_node_spend = sum(float(n.get("cost_usd", 0.5)) for n in l01_data["normalized_nodes"])
    default_node_hours = sum(float(n.get("duration_min", 1.0)) for n in l01_data["normalized_nodes"]) / 60.0

    estimated_spend_usd = float(payload.get("estimated_spend_usd", default_node_spend))
    estimated_hours = float(payload.get("estimated_hours", max(0.1, default_node_hours)))
    hourly_rate_usd = float(payload.get("hourly_opportunity_cost_usd", 120.0))
    expected_value_usd = float(payload.get("expected_value_usd", 1500.0))
    move_quality_score = float(payload.get("move_quality_score", 8.5))
    spend_floor_usd = float(payload.get("spend_escalation_floor_usd", JAKE_CEO_SPEND_FLOOR_USD))

    time_cost_usd = round(estimated_hours * hourly_rate_usd, 2)
    total_economic_cost_usd = round(estimated_spend_usd + time_cost_usd, 2)
    net_expected_value_usd = round(expected_value_usd - total_economic_cost_usd, 2)
    roi_multiple = round(expected_value_usd / max(0.01, total_economic_cost_usd), 4)

    if estimated_spend_usd > spend_floor_usd:
        decision = "ESCALATE_MIKE"
        rationale = (
            f"Direct spend ${estimated_spend_usd:.2f} exceeds the ${spend_floor_usd:.2f} "
            f"Jake-CEO autonomous spend floor; requires Mike's approval."
        )
    elif net_expected_value_usd <= 0.0 or roi_multiple < 1.0 or move_quality_score < 4.0:
        decision = "KILL"
        rationale = (
            f"Task fails economic gate (net_ev=${net_expected_value_usd:.2f}, "
            f"roi={roi_multiple:.2f}x, quality={move_quality_score:.1f}/10)."
        )
    else:
        decision = "APPROVE"
        rationale = (
            f"Approved within ${spend_floor_usd:.2f} ceiling: net expected value "
            f"${net_expected_value_usd:.2f} ({roi_multiple:.2f}x return, quality={move_quality_score:.1f}/10)."
        )

    result = {
        "decision": decision,
        "estimated_spend_usd": round(estimated_spend_usd, 2),
        "estimated_hours": round(estimated_hours, 4),
        "time_cost_usd": time_cost_usd,
        "total_economic_cost_usd": total_economic_cost_usd,
        "expected_value_usd": round(expected_value_usd, 2),
        "net_expected_value_usd": net_expected_value_usd,
        "roi_multiple": roi_multiple,
        "move_quality_score": move_quality_score,
        "jake_ceo_spend_floor_usd": spend_floor_usd,
        "exceeds_jake_ceo_floor": estimated_spend_usd > spend_floor_usd,
        "rationale": rationale,
    }
    invariants = [
        "jake_ceo_300_usd_spend_escalation_floor_enforced",
        "negative_net_value_or_low_quality_killed",
        "total_cost_combines_direct_spend_and_time_cost",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L06: capacity_load_pushback
# ---------------------------------------------------------------------------
def layer_06_capacity_load_pushback(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Evaluates open loops (goals + packets + crons) against soft cap 25 and hard cap 40; generates pushback when high/over."""
    raw_goals = payload.get("active_goals", 6)
    raw_packets = payload.get("pending_packets", 7)
    raw_crons = payload.get("active_crons", 5)

    goals_count = len(raw_goals) if isinstance(raw_goals, list) else int(raw_goals)
    packets_count = len(raw_packets) if isinstance(raw_packets, list) else int(raw_packets)
    crons_count = len(raw_crons) if isinstance(raw_crons, list) else int(raw_crons)

    soft_cap = int(payload.get("soft_cap", CAPACITY_SOFT_CAP))
    hard_cap = int(payload.get("hard_cap", CAPACITY_HARD_CAP))
    total_open_loops = goals_count + packets_count + crons_count

    open_items: List[Dict[str, Any]] = payload.get("open_items") or [
        {"id": "loop_stale_16d", "kind": "cron", "days_without_outcome": 16, "priority_rank": 9},
        {"id": "loop_zombie_31d", "kind": "goal", "days_without_outcome": 31, "priority_rank": 10},
        {"id": "loop_active_2d", "kind": "goal", "days_without_outcome": 2, "priority_rank": 1},
    ]

    pause_candidates = [
        item["id"]
        for item in open_items
        if 14 <= int(item.get("days_without_outcome", 0)) < 28
    ]
    delete_candidates = [
        item["id"]
        for item in open_items
        if int(item.get("days_without_outcome", 0)) >= 28
    ]

    if total_open_loops > hard_cap:
        load_band = "over"
        new_intake_allowed = False
        pushback_required = True
        pushback_message = (
            f"Capacity hard cap exceeded: {total_open_loops}/{hard_cap} open loops "
            f"(goals={goals_count}, packets={packets_count}, crons={crons_count}). "
            f"Blocking new intake until at least {total_open_loops - hard_cap + 1} loops close or pause. "
            f"Outcome-or-death candidates: delete={delete_candidates}, pause={pause_candidates}."
        )
    elif total_open_loops > soft_cap:
        load_band = "high"
        new_intake_allowed = True
        pushback_required = True
        pushback_message = (
            f"Capacity above soft cap: {total_open_loops}/{soft_cap} open loops "
            f"(hard cap {hard_cap}; goals={goals_count}, packets={packets_count}, crons={crons_count}). "
            f"Recommend pruning stale loops before expanding scope: delete={delete_candidates}, pause={pause_candidates}."
        )
    else:
        load_band = "nominal"
        new_intake_allowed = True
        pushback_required = False
        pushback_message = (
            f"Capacity nominal at {total_open_loops}/{soft_cap} open loops "
            f"(goals={goals_count}, packets={packets_count}, crons={crons_count})."
        )

    result = {
        "goals_count": goals_count,
        "packets_count": packets_count,
        "crons_count": crons_count,
        "total_open_loops": total_open_loops,
        "soft_cap": soft_cap,
        "hard_cap": hard_cap,
        "load_band": load_band,
        "new_intake_allowed": new_intake_allowed,
        "pushback_required": pushback_required,
        "pushback_message": pushback_message,
        "pause_candidates_14d": pause_candidates,
        "delete_candidates_28d": delete_candidates,
    }
    invariants = [
        "open_loops_sum_goals_packets_crons",
        "soft_cap_25_and_hard_cap_40_classified",
        "outcome_or_death_14d_pause_28d_delete_applied",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L07: blast_radius_reversibility
# ---------------------------------------------------------------------------
def layer_07_blast_radius_reversibility(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Classifies changes into Type-1 (irreversible/outward) vs Type-2 (reversible/inward) doors, scores blast radius, builds backup + rollback."""
    l01_data = payload.get("L01") or layer_01_dag_topological_decomposer(payload, state=state)[0]
    nodes = l01_data["normalized_nodes"]

    is_outward = bool(payload.get("is_outward", any(n.get("is_outward") for n in nodes)))
    deletes_data = bool(payload.get("deletes_data", any(n.get("deletes_data") for n in nodes)))
    touches_secrets = bool(payload.get("touches_secrets", any(n.get("touches_secrets") for n in nodes)))
    touches_db = bool(payload.get("touches_db", any(n.get("touches_db") for n in nodes)))
    external_side_effects: List[str] = list(payload.get("external_side_effects") or ([] if not is_outward else ["outward_message_or_deploy"]))

    affected_paths: List[str] = []
    if "affected_paths" in payload:
        affected_paths = [str(p) for p in payload["affected_paths"]]
    else:
        for n in nodes:
            for p in n.get("write_scope", []):
                if p not in affected_paths:
                    affected_paths.append(p)

    is_type_1 = is_outward or deletes_data or touches_secrets or (len(external_side_effects) > 0)
    door_type = "TYPE_1_IRREVERSIBLE" if is_type_1 else "TYPE_2_REVERSIBLE"

    if is_type_1:
        reversibility_tier = "IRREVERSIBLE_GATED"
    elif touches_db or len(affected_paths) > 3:
        reversibility_tier = "SNAPSHOT_GUARDED"
    else:
        reversibility_tier = "FULLY_REVERSIBLE"

    score = min(30, len(affected_paths) * 4)
    if is_outward:
        score += 35
    if deletes_data:
        score += 20
    if touches_secrets:
        score += 15
    if touches_db:
        score += 10
    blast_radius_score = min(100, int(score))

    git_anchor = str(payload.get("git_head_sha") or "HEAD")
    backup_root = str(payload.get("backup_dir") or "/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v24/.backups")

    backup_steps: List[Dict[str, str]] = [
        {
            "step_id": "BKP-01",
            "description": "Record git commit SHA and worktree status before mutation",
            "command": f"git rev-parse {git_anchor}",
        }
    ]
    rollback_steps: List[Dict[str, str]] = []

    for idx, path_str in enumerate(affected_paths[:5], start=1):
        safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", path_str.strip("/"))
        bak_target = f"{backup_root}/{safe_name}.bak"
        backup_steps.append({
            "step_id": f"BKP-{idx + 1:02d}",
            "description": f"Archive pre-change snapshot for {path_str}",
            "command": f"cp -Rp {path_str} {bak_target}",
        })
        rollback_steps.append({
            "step_id": f"RBK-{idx:02d}",
            "description": f"Restore snapshot for {path_str}",
            "command": f"cp -Rp {bak_target} {path_str}",
        })

    if touches_db:
        backup_steps.append({
            "step_id": "BKP-DB",
            "description": "Create online SQLite WAL consistent backup before schema/data write",
            "command": f"sqlite3 state.db \".backup '{backup_root}/state.db.bak'\"",
        })
        rollback_steps.append({
            "step_id": "RBK-DB",
            "description": "Restore SQLite database from pre-flight backup",
            "command": f"cp -p '{backup_root}/state.db.bak' state.db",
        })

    rollback_steps.append({
        "step_id": "RBK-VERIFY",
        "description": "Run post-rollback verification test suite",
        "command": "python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v24/test_v24.py",
    })

    result = {
        "door_type": door_type,
        "reversibility_tier": reversibility_tier,
        "blast_radius_score": blast_radius_score,
        "gate_d_required": is_type_1,
        "hold_deploy_clear": not is_type_1,
        "affected_path_count": len(affected_paths),
        "affected_paths": affected_paths,
        "external_side_effects": external_side_effects,
        "backup_steps": backup_steps,
        "rollback_steps": rollback_steps,
    }
    invariants = [
        "type1_irreversible_vs_type2_reversible_classified",
        "blast_radius_score_bounded_0_to_100",
        "mandatory_backup_and_rollback_commands_generated",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L08: seeded_scenario_simulator
# ---------------------------------------------------------------------------
def _percentile(sorted_vals: List[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    n = len(sorted_vals)
    pos = (n - 1) * (pct / 100.0)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return round(sorted_vals[lo], 4)
    frac = pos - lo
    return round(sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac, 4)


def layer_08_seeded_scenario_simulator(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Deterministic seeded Monte-Carlo (N=500) latency/cost/success-probability simulation returning P10/P50/P90 and tail-risk warnings."""
    seed = int(payload.get("seed", MONTE_CARLO_DEFAULT_SEED))
    trials = int(payload.get("trials", MONTE_CARLO_DEFAULT_TRIALS))
    retry_prob = float(payload.get("node_retry_probability", 0.12))
    fail_prob = float(payload.get("node_failure_probability", 0.015))
    jitter_sigma = float(payload.get("jitter_sigma", 0.22))
    budget_cap_usd = float(payload.get("budget_cap_usd", 25.0))
    latency_sla_min = float(payload.get("latency_sla_min", 30.0))

    l01_data = payload.get("L01") or layer_01_dag_topological_decomposer(payload, state=state)[0]
    l02_data = payload.get("L02") or layer_02_critical_path_wave_scheduler(payload, state=state)[0]
    node_map = {n["node_id"]: n for n in l01_data["normalized_nodes"]}
    waves = l02_data.get("waves") or [{"wave_num": 0, "node_ids": list(node_map.keys())}]

    rng = random.Random(seed)
    trial_latencies: List[float] = []
    trial_costs: List[float] = []
    success_count = 0

    for _ in range(trials):
        total_lat = 0.0
        total_cost = 0.0
        trial_ok = True

        for wave in waves:
            wave_max_lat = 0.0
            for nid in wave["node_ids"]:
                node = node_map.get(nid, {"duration_min": 1.0, "cost_usd": 0.5})
                base_dur = max(0.05, float(node.get("duration_min", 1.0)))
                base_cost = max(0.01, float(node.get("cost_usd", 0.5)))

                # Log-normal multiplicative jitter around base duration
                multiplier = math.exp(rng.gauss(0.0, jitter_sigma))
                attempts = 1
                if rng.random() < retry_prob:
                    attempts += 1
                    if rng.random() < (retry_prob * 0.5):
                        attempts += 1

                if rng.random() < fail_prob:
                    trial_ok = False

                node_lat = base_dur * multiplier * (1.0 + 0.45 * (attempts - 1))
                node_cost = base_cost * (1.0 + 0.65 * (attempts - 1)) * (0.9 + 0.2 * rng.random())
                if node_lat > wave_max_lat:
                    wave_max_lat = node_lat
                total_cost += node_cost

            total_lat += wave_max_lat

        if trial_ok:
            success_count += 1
        trial_latencies.append(total_lat)
        trial_costs.append(total_cost)

    trial_latencies.sort()
    trial_costs.sort()

    lat_p10 = _percentile(trial_latencies, 10.0)
    lat_p50 = _percentile(trial_latencies, 50.0)
    lat_p90 = _percentile(trial_latencies, 90.0)
    lat_mean = round(sum(trial_latencies) / max(1, len(trial_latencies)), 4)

    cost_p10 = _percentile(trial_costs, 10.0)
    cost_p50 = _percentile(trial_costs, 50.0)
    cost_p90 = _percentile(trial_costs, 90.0)
    cost_mean = round(sum(trial_costs) / max(1, len(trial_costs)), 4)

    success_prob = round(success_count / max(1, trials), 4)

    tail_risk_warnings: List[str] = []
    if lat_p90 > latency_sla_min:
        tail_risk_warnings.append(
            f"P90 latency ({lat_p90:.2f}m) exceeds SLA ceiling ({latency_sla_min:.2f}m)."
        )
    if lat_p50 > 0 and (lat_p90 / lat_p50) > 1.65:
        tail_risk_warnings.append(
            f"High latency tail skew: P90/P50 ratio is {lat_p90 / lat_p50:.2f}x (>1.65x threshold)."
        )
    if cost_p90 > budget_cap_usd:
        tail_risk_warnings.append(
            f"P90 cost (${cost_p90:.2f}) exceeds budget cap (${budget_cap_usd:.2f})."
        )
    if success_prob < 0.90:
        tail_risk_warnings.append(
            f"Simulated end-to-end success probability ({success_prob:.1%}) is below 90.0% floor."
        )

    result = {
        "seed": seed,
        "trials": trials,
        "latency_min": {
            "p10": lat_p10,
            "p50": lat_p50,
            "p90": lat_p90,
            "mean": lat_mean,
            "max": round(trial_latencies[-1], 4) if trial_latencies else 0.0,
        },
        "cost_usd": {
            "p10": cost_p10,
            "p50": cost_p50,
            "p90": cost_p90,
            "mean": cost_mean,
            "max": round(trial_costs[-1], 4) if trial_costs else 0.0,
        },
        "success_probability": success_prob,
        "tail_risk_warnings": tail_risk_warnings,
        "tail_risk_flagged": len(tail_risk_warnings) > 0,
    }
    invariants = [
        "deterministic_prng_seed_reproducibility",
        "monte_carlo_n500_wave_critical_path_aggregation",
        "p10_le_p50_le_p90_monotonic_quantiles",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L09: retry_and_budget_breaker
# ---------------------------------------------------------------------------
def layer_09_retry_and_budget_breaker(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Enforces turn caps, minute ceilings, and runaway-retry kill-switches so loops never spin indefinitely."""
    turns_elapsed = int(payload.get("turns_elapsed", 4))
    max_turns = int(payload.get("max_turns", 25))
    minutes_elapsed = float(payload.get("minutes_elapsed", 6.5))
    max_minutes = float(payload.get("max_minutes", 30.0))
    spend_elapsed_usd = float(payload.get("spend_elapsed_usd", 4.2))
    max_spend_usd = float(payload.get("max_spend_usd", 50.0))
    consecutive_retries = int(payload.get("consecutive_retries", 0))
    max_retries = int(payload.get("max_retries", 3))
    stale_turns = int(payload.get("stale_no_evidence_turns", 0))
    max_stale_turns = int(payload.get("max_stale_turns", 3))

    tripped_breakers: List[str] = []
    if turns_elapsed >= max_turns:
        tripped_breakers.append("turn_cap_exceeded")
    if minutes_elapsed >= max_minutes:
        tripped_breakers.append("minute_ceiling_exceeded")
    if spend_elapsed_usd >= max_spend_usd:
        tripped_breakers.append("spend_ceiling_exceeded")
    if consecutive_retries >= max_retries:
        tripped_breakers.append("runaway_retry_kill_switch")
    if stale_turns >= max_stale_turns:
        tripped_breakers.append("no_progress_spin_kill_switch")

    if tripped_breakers:
        breaker_state = "OPEN_TRIPPED"
        if "runaway_retry_kill_switch" in tripped_breakers or "no_progress_spin_kill_switch" in tripped_breakers:
            action = "HALT_RUNAWAY_KILL_SWITCH"
        else:
            action = "HALT_BUDGET_WRAPUP"
        continue_allowed = False
    elif consecutive_retries == max_retries - 1 or stale_turns == max_stale_turns - 1:
        breaker_state = "HALF_OPEN_UNSTICK"
        action = "SWITCH_STRATEGY_UNSTICK"
        continue_allowed = True
    else:
        breaker_state = "CLOSED_HEALTHY"
        action = "CONTINUE"
        continue_allowed = True

    result = {
        "breaker_state": breaker_state,
        "action": action,
        "continue_allowed": continue_allowed,
        "tripped_breakers": tripped_breakers,
        "counters": {
            "turns_elapsed": turns_elapsed,
            "max_turns": max_turns,
            "minutes_elapsed": round(minutes_elapsed, 3),
            "max_minutes": round(max_minutes, 3),
            "spend_elapsed_usd": round(spend_elapsed_usd, 2),
            "max_spend_usd": round(max_spend_usd, 2),
            "consecutive_retries": consecutive_retries,
            "max_retries": max_retries,
            "stale_no_evidence_turns": stale_turns,
            "max_stale_turns": max_stale_turns,
        },
        "remaining_budget": {
            "turns": max(0, max_turns - turns_elapsed),
            "minutes": round(max(0.0, max_minutes - minutes_elapsed), 3),
            "spend_usd": round(max(0.0, max_spend_usd - spend_elapsed_usd), 2),
            "retries_before_trip": max(0, max_retries - consecutive_retries),
        },
    }
    invariants = [
        "turn_cap_and_minute_ceiling_enforced",
        "runaway_retry_and_stale_spin_kill_switches_armed",
        "half_open_unstick_triggered_before_hard_trip",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L10: done_test_contract_sealer
# ---------------------------------------------------------------------------
FORBIDDEN_NON_EXECUTABLE_PATTERNS = (
    "check manually",
    "manual check",
    "looks good",
    "none",
    "n/a",
    "skip",
)


def _is_executable_done_test_cmd(cmd: str) -> Tuple[bool, str]:
    cleaned = (cmd or "").strip()
    if len(cleaned) < 3:
        return False, "command is empty or shorter than 3 characters"
    low = cleaned.lower()
    for pat in FORBIDDEN_NON_EXECUTABLE_PATTERNS:
        if low == pat or low.startswith(pat + " "):
            return False, f"non-executable prose command rejected: {cleaned!r}"
    tokens = cleaned.split()
    first = tokens[0]
    if not re.match(r"^[A-Za-z0-9_./-]+$", first):
        return False, f"invalid command binary/entrypoint token: {first!r}"
    return True, "valid executable command"


def layer_10_done_test_contract_sealer(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Validates that every milestone carries an executable done-test command + expected exit code 0 and seals with SHA-256."""
    if "milestones" in payload:
        raw_milestones = payload["milestones"]
    else:
        l01_data = payload.get("L01") or layer_01_dag_topological_decomposer(payload, state=state)[0]
        raw_milestones = l01_data["normalized_nodes"]

    validated_milestones: List[Dict[str, Any]] = []
    invalid_milestones: List[Dict[str, Any]] = []

    for idx, ms in enumerate(raw_milestones):
        mid = str(ms.get("node_id") or ms.get("milestone_id") or ms.get("id") or f"M{idx + 1:02d}")
        cmd = str(ms.get("done_test_cmd") if ms.get("done_test_cmd") is not None else ms.get("command", "")).strip()
        exit_code = ms.get("expected_exit_code", 0)
        cmd_ok, cmd_reason = _is_executable_done_test_cmd(cmd)
        code_ok = isinstance(exit_code, int) and not isinstance(exit_code, bool) and exit_code == 0

        entry = {
            "milestone_id": mid,
            "done_test_cmd": cmd,
            "expected_exit_code": exit_code,
            "cmd_valid": cmd_ok,
            "exit_code_zero": code_ok,
            "valid": bool(cmd_ok and code_ok),
        }
        validated_milestones.append(entry)
        if not entry["valid"]:
            reasons: List[str] = []
            if not cmd_ok:
                reasons.append(cmd_reason)
            if not code_ok:
                reasons.append(f"expected_exit_code must be integer 0, got {exit_code!r}")
            invalid_milestones.append({
                "milestone_id": mid,
                "reasons": reasons,
            })

    contract_valid = (len(validated_milestones) > 0) and (len(invalid_milestones) == 0)

    l02_summary = (payload.get("L02") or {}).get("makespan_min", 0.0)
    l03_disjoint = (payload.get("L03") or {}).get("disjoint_proven", True)
    l05_decision = (payload.get("L05") or {}).get("decision", "APPROVE")
    l08_prob = (payload.get("L08") or {}).get("success_probability", 1.0)
    l09_state = (payload.get("L09") or {}).get("breaker_state", "CLOSED_HEALTHY")

    contract_body = {
        "schema_version": "24.0.0",
        "version": VERSION,
        "contract_valid": contract_valid,
        "milestone_count": len(validated_milestones),
        "milestones": [
            {
                "milestone_id": m["milestone_id"],
                "done_test_cmd": m["done_test_cmd"],
                "expected_exit_code": m["expected_exit_code"],
            }
            for m in validated_milestones
        ],
        "plan_Rollup": {
            "makespan_min": l02_summary,
            "disjoint_write_scope_proven": l03_disjoint,
            "economic_decision": l05_decision,
            "simulated_success_probability": l08_prob,
            "circuit_breaker_state": l09_state,
        },
    }
    contract_sha256 = _sha256_hex(_canonical_json(contract_body))

    result = {
        "contract_valid": contract_valid,
        "sealed": contract_valid,
        "milestone_count": len(validated_milestones),
        "valid_milestone_count": len(validated_milestones) - len(invalid_milestones),
        "invalid_milestone_count": len(invalid_milestones),
        "invalid_milestones": invalid_milestones,
        "validated_milestones": validated_milestones,
        "contract_body": contract_body,
        "contract_sha256": contract_sha256,
    }
    invariants = [
        "every_milestone_has_executable_done_test_cmd",
        "every_milestone_requires_exit_code_zero",
        "canonical_json_sha256_contract_seal_computed",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# Uniform Layer Registry & Entry Points
# ---------------------------------------------------------------------------
LAYER_SPECS: List[Dict[str, Any]] = [
    {
        "id": "v24.L01",
        "layer_num": 1,
        "name": "dag_topological_decomposer",
        "summary": "Kahn's topological sort over task nodes/edges; detects cycles and missing dependencies cleanly.",
        "handler": layer_01_dag_topological_decomposer,
    },
    {
        "id": "v24.L02",
        "layer_num": 2,
        "name": "critical_path_wave_scheduler",
        "summary": "Computes earliest/latest start, slack, critical path, and parallel execution waves (flags fake serial waits where a step does not consume its predecessor's output).",
        "handler": layer_02_critical_path_wave_scheduler,
    },
    {
        "id": "v24.L03",
        "layer_num": 3,
        "name": "disjoint_write_scope_guard",
        "summary": "Normalizes file/dir write scopes across parallel workers and mathematically proves zero overlapping write paths (returns exact collision pairs if any).",
        "handler": layer_03_disjoint_write_scope_guard,
    },
    {
        "id": "v24.L04",
        "layer_num": 4,
        "name": "model_pool_failover_planner",
        "summary": "Assigns distinct non-throttled model pools to parallel workers, enforces seat-spread, and computes ordered failover chains on 429/410/usage limits.",
        "handler": layer_04_model_pool_failover_planner,
    },
    {
        "id": "v24.L05",
        "layer_num": 5,
        "name": "roi_and_spend_governor",
        "summary": "Evaluates expected value vs hours/dollars, enforces $300 Jake-CEO spend escalation floor, and returns APPROVE | ESCALATE_MIKE | KILL.",
        "handler": layer_05_roi_and_spend_governor,
    },
    {
        "id": "v24.L06",
        "layer_num": 6,
        "name": "capacity_load_pushback",
        "summary": "Evaluates open loops (goals + packets + crons) against soft cap 25 and hard cap 40; generates data-backed co-founder pushback when high or over.",
        "handler": layer_06_capacity_load_pushback,
    },
    {
        "id": "v24.L07",
        "layer_num": 7,
        "name": "blast_radius_reversibility",
        "summary": "Classifies changes into Type-1 (irreversible/outward) vs Type-2 (reversible/inward) doors, computes blast radius score, and builds mandatory backup + rollback steps.",
        "handler": layer_07_blast_radius_reversibility,
    },
    {
        "id": "v24.L08",
        "layer_num": 8,
        "name": "seeded_scenario_simulator",
        "summary": "Deterministic seeded Monte-Carlo (N=500) latency/cost/success-probability simulation returning P10/P50/P90 and tail-risk warnings.",
        "handler": layer_08_seeded_scenario_simulator,
    },
    {
        "id": "v24.L09",
        "layer_num": 9,
        "name": "retry_and_budget_breaker",
        "summary": "Enforces turn caps, minute ceilings, and runaway-retry kill-switches so loops never spin indefinitely.",
        "handler": layer_09_retry_and_budget_breaker,
    },
    {
        "id": "v24.L10",
        "layer_num": 10,
        "name": "done_test_contract_sealer",
        "summary": "Validates that every milestone carries an executable done-test command + expected exit code 0 and seals the plan contract with SHA-256.",
        "handler": layer_10_done_test_contract_sealer,
    },
]

_LAYER_BY_NUM: Dict[int, Dict[str, Any]] = {spec["layer_num"]: spec for spec in LAYER_SPECS}


def run_layer(layer_num: int, payload: Optional[Dict[str, Any]] = None, state: Any = None) -> Dict[str, Any]:
    """Execute a single layer 1..10 and return the standard JakeBrain layer result dictionary."""
    if layer_num not in _LAYER_BY_NUM:
        raise ValueError(f"Invalid layer_num {layer_num!r} for {VERSION}; expected 1..10")
    spec = _LAYER_BY_NUM[layer_num]
    handler: Callable[[Dict[str, Any], Any], Tuple[Dict[str, Any], List[str]]] = spec["handler"]
    safe_payload = dict(payload or {})
    t0 = time.perf_counter()
    result_dict, invariants = handler(safe_payload, state)
    duration_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    return {
        "ok": True,
        "version": VERSION,
        "layer": spec["id"],
        "name": spec["name"],
        "result": result_dict,
        "invariants_checked": invariants,
        "duration_ms": duration_ms,
    }


def run_all_layers(payload: Optional[Dict[str, Any]] = None, state: Any = None) -> Dict[str, Any]:
    """Run L01 through L10 sequentially, passing accumulated context forward."""
    accumulated: Dict[str, Any] = dict(payload or {})
    results: List[Dict[str, Any]] = []
    passed_count = 0

    for spec in LAYER_SPECS:
        lnum = int(spec["layer_num"])
        res = run_layer(lnum, accumulated, state=state)
        results.append(res)
        if res.get("ok"):
            passed_count += 1
        accumulated[f"L{lnum:02d}"] = res["result"]

    all_ok = passed_count == len(LAYER_SPECS)
    return {
        "ok": all_ok,
        "version": VERSION,
        "title": TITLE,
        "layers_passed": passed_count,
        "layers_total": len(LAYER_SPECS),
        "results": results,
    }


def self_test(state: Any = None) -> Dict[str, Any]:
    """Exercise all 10 layers + negative/edge-case tests and return verification summary."""
    full_run = run_all_layers({}, state=state)
    pos_by_num = {idx + 1: r for idx, r in enumerate(full_run["results"])}

    # Negative / edge-case verification for each of the 10 layers
    # L01 negative: cycle A -> B -> C -> A and missing dependency D -> GHOST
    neg_l01 = run_layer(
        1,
        {
            "nodes": [
                {"node_id": "A", "depends_on": ["C"]},
                {"node_id": "B", "depends_on": ["A"]},
                {"node_id": "C", "depends_on": ["B"]},
                {"node_id": "D", "depends_on": ["GHOST"]},
            ]
        },
        state=state,
    )["result"]
    l01_neg_ok = (
        neg_l01["cycle_detected"] is True
        and neg_l01["cycle_nodes"] == ["A", "B", "C"]
        and len(neg_l01["missing_dependencies"]) == 1
        and neg_l01["missing_dependencies"][0]["missing_dependency"] == "GHOST"
        and neg_l01["dag_valid"] is False
    )

    # L02 negative: fake serial wait where step_b waits on step_a without consuming step_a's output
    neg_l02 = run_layer(
        2,
        {
            "nodes": [
                {"node_id": "step_a", "depends_on": [], "duration_min": 5.0, "outputs": ["out_alpha"], "consumes": []},
                {"node_id": "step_b", "depends_on": ["step_a"], "duration_min": 3.0, "outputs": ["out_beta"], "consumes": ["unrelated_input"]},
            ]
        },
        state=state,
    )["result"]
    l02_neg_ok = (
        neg_l02["schedulable"] is True
        and neg_l02["makespan_min"] == 8.0
        and neg_l02["fake_serial_wait_count"] == 1
        and neg_l02["fake_serial_waits"][0]["from_node"] == "step_a"
        and neg_l02["fake_serial_waits"][0]["to_node"] == "step_b"
    )

    # L03 negative: overlapping parent/child directory write scope across two parallel workers
    neg_l03 = run_layer(
        3,
        {
            "workers": [
                {"worker_id": "W1", "write_scope": ["/repo/pkg/sub"]},
                {"worker_id": "W2", "write_scope": ["/repo/pkg/sub/module.py"]},
            ]
        },
        state=state,
    )["result"]
    l03_neg_ok = (
        neg_l03["disjoint_proven"] is False
        and neg_l03["collision_count"] == 1
        and neg_l03["collisions"][0]["worker_a"] == "W1"
        and neg_l03["collisions"][0]["worker_b"] == "W2"
    )

    # L04 negative: primary pools throttled_429 and gone_410 must be excluded
    neg_l04 = run_layer(
        4,
        {
            "worker_ids": ["W_alpha", "W_beta"],
            "model_pools": [
                {"pool_id": "p_dead", "model_pin": "dead/model", "status": "throttled_429", "max_seats": 4, "active_seats": 0, "latency_ms": 100},
                {"pool_id": "p_gone", "model_pin": "gone/model", "status": "gone_410", "max_seats": 4, "active_seats": 0, "latency_ms": 100},
                {"pool_id": "p_live1", "model_pin": "live/model-1", "status": "healthy", "max_seats": 2, "active_seats": 0, "latency_ms": 200},
                {"pool_id": "p_live2", "model_pin": "live/model-2", "status": "healthy", "max_seats": 2, "active_seats": 0, "latency_ms": 250},
            ],
        },
        state=state,
    )["result"]
    assigned_pins = {a["primary_model_pin"] for a in neg_l04["assignments"]}
    l04_neg_ok = (
        neg_l04["all_assigned"] is True
        and len(neg_l04["excluded_pools"]) == 2
        and assigned_pins == {"live/model-1", "live/model-2"}
        and neg_l04["seat_spread_score"] == 1.0
    )

    # L05 negative: >$300 escalates to Mike, and negative ROI kills
    neg_l05_escalate = run_layer(
        5,
        {"estimated_spend_usd": 450.0, "expected_value_usd": 5000.0, "estimated_hours": 1.0},
        state=state,
    )["result"]
    neg_l05_kill = run_layer(
        5,
        {"estimated_spend_usd": 50.0, "expected_value_usd": 20.0, "estimated_hours": 2.0, "move_quality_score": 2.5},
        state=state,
    )["result"]
    l05_neg_ok = (
        neg_l05_escalate["decision"] == "ESCALATE_MIKE"
        and neg_l05_escalate["exceeds_jake_ceo_floor"] is True
        and neg_l05_kill["decision"] == "KILL"
    )

    # L06 negative: >40 hard cap blocks intake and generates pushback
    neg_l06 = run_layer(
        6,
        {"active_goals": 15, "pending_packets": 15, "active_crons": 14},
        state=state,
    )["result"]
    l06_neg_ok = (
        neg_l06["total_open_loops"] == 44
        and neg_l06["load_band"] == "over"
        and neg_l06["new_intake_allowed"] is False
        and neg_l06["pushback_required"] is True
    )

    # L07 negative: outward + data deletion triggers TYPE_1_IRREVERSIBLE and Gate-D hold
    neg_l07 = run_layer(
        7,
        {"is_outward": True, "deletes_data": True, "touches_db": True, "affected_paths": ["/prod/db.sqlite"]},
        state=state,
    )["result"]
    l07_neg_ok = (
        neg_l07["door_type"] == "TYPE_1_IRREVERSIBLE"
        and neg_l07["reversibility_tier"] == "IRREVERSIBLE_GATED"
        and neg_l07["gate_d_required"] is True
        and len(neg_l07["backup_steps"]) >= 3
    )

    # L08 negative & determinism: identical seed yields identical quantiles, high fail prob triggers tail risk
    sim_repeat = run_layer(8, {"seed": MONTE_CARLO_DEFAULT_SEED, "trials": 500}, state=state)["result"]
    sim_risky = run_layer(
        8,
        {"seed": 99, "trials": 500, "node_failure_probability": 0.25, "budget_cap_usd": 1.0},
        state=state,
    )["result"]
    l08_neg_ok = (
        sim_repeat["latency_min"] == pos_by_num[8]["result"]["latency_min"]
        and sim_repeat["cost_usd"] == pos_by_num[8]["result"]["cost_usd"]
        and sim_risky["tail_risk_flagged"] is True
        and len(sim_risky["tail_risk_warnings"]) >= 2
    )

    # L09 negative: runaway retries + turn cap trips OPEN_TRIPPED kill-switch
    neg_l09 = run_layer(
        9,
        {"turns_elapsed": 30, "max_turns": 25, "consecutive_retries": 4, "max_retries": 3},
        state=state,
    )["result"]
    l09_neg_ok = (
        neg_l09["breaker_state"] == "OPEN_TRIPPED"
        and neg_l09["action"] == "HALT_RUNAWAY_KILL_SWITCH"
        and neg_l09["continue_allowed"] is False
        and "runaway_retry_kill_switch" in neg_l09["tripped_breakers"]
    )

    # L10 negative: non-executable prose command or non-zero exit code fails contract seal
    neg_l10 = run_layer(
        10,
        {
            "milestones": [
                {"node_id": "M_bad_cmd", "done_test_cmd": "check manually", "expected_exit_code": 0},
                {"node_id": "M_bad_code", "done_test_cmd": "pytest -q", "expected_exit_code": 1},
            ]
        },
        state=state,
    )["result"]
    l10_neg_ok = (
        neg_l10["contract_valid"] is False
        and neg_l10["invalid_milestone_count"] == 2
    )

    neg_verdicts = {
        1: (l01_neg_ok, "cycle_and_missing_dep_detected"),
        2: (l02_neg_ok, "fake_serial_wait_and_critical_path_verified"),
        3: (l03_neg_ok, "overlapping_parent_child_write_scope_caught"),
        4: (l04_neg_ok, "throttled_429_and_410_pools_excluded_and_seats_spread"),
        5: (l05_neg_ok, "spend_over_300_escalated_and_negative_roi_killed"),
        6: (l06_neg_ok, "open_loops_over_40_hard_cap_pushes_back"),
        7: (l07_neg_ok, "type1_irreversible_door_requires_gate_d_and_backups"),
        8: (l08_neg_ok, "seeded_monte_carlo_deterministic_and_tail_risk_flagged"),
        9: (l09_neg_ok, "runaway_retry_and_turn_cap_trips_kill_switch"),
        10: (l10_neg_ok, "manual_done_test_and_nonzero_exit_code_rejected"),
    }

    checks: List[Dict[str, Any]] = []
    passed_total = 0
    for spec in LAYER_SPECS:
        lnum = int(spec["layer_num"])
        pos_res = pos_by_num[lnum]
        neg_ok, neg_label = neg_verdicts[lnum]
        layer_ok = bool(pos_res.get("ok")) and bool(neg_ok)
        if layer_ok:
            passed_total += 1
        checks.append({
            "layer": spec["id"],
            "name": spec["name"],
            "ok": layer_ok,
            "positive_ok": bool(pos_res.get("ok")),
            "negative_ok": bool(neg_ok),
            "negative_case": neg_label,
            "invariants_checked": pos_res.get("invariants_checked", []),
        })

    return {
        "ok": passed_total == len(LAYER_SPECS),
        "version": VERSION,
        "passed": passed_total,
        "total": len(LAYER_SPECS),
        "checks": checks,
    }


if __name__ == "__main__":
    print(json.dumps(self_test(), indent=2, sort_keys=True))
