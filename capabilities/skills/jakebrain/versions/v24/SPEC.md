# JakeBrain v24 Specification — Autonomous DAG Planning, Resource Economics & Simulation Engine

## Overview

JakeBrain `v24` provides the deterministic planning, scheduling, write-scope verification, model failover assignment, economic governance, capacity guardrails, reversibility classification, seeded Monte-Carlo simulation, budget circuit breaking, and cryptographic done-test contract sealing for autonomous multi-agent execution across the RIG estate.

All 10 layers (`v24.L01` through `v24.L10`) are implemented in pure Python 3.9+ standard library (`engine.py`) and expose the uniform JakeBrain version contract (`VERSION`, `TITLE`, `LAYER_SPECS`, `run_layer`, `run_all_layers`, `self_test`).

## Layer Architecture (L01..L10)

| Layer ID | Name | Responsibility & Mathematical Invariants |
| :--- | :--- | :--- |
| `v24.L01` | `dag_topological_decomposer` | Runs Kahn's topological sort over task nodes and edges with deterministic lexicographical tie-breaking. Detects graph cycles and missing upstream node references before any task is scheduled. |
| `v24.L02` | `critical_path_wave_scheduler` | Executes forward and backward schedule passes ($ES, EF, LS, LF$, slack), identifies the zero-slack critical path, groups nodes into parallel execution waves, and flags fake serial waits where a node depends on a predecessor without consuming any of its declared outputs. |
| `v24.L03` | `disjoint_write_scope_guard` | Normalizes file and directory write scopes across parallel workers and mathematically verifies pairwise path disjointness (exact path match and parent/child directory prefix inclusion), returning exact collision pairs if any exist. |
| `v24.L04` | `model_pool_failover_planner` | Assigns distinct, non-throttled model pools to parallel workers, enforces seat-spread across healthy endpoints, blocks silent model downgrades, and builds ordered failover chains for HTTP 429, 410, and quota-exhaustion events. |
| `v24.L05` | `roi_and_spend_governor` | Computes total economic cost (direct spend + hours $\times$ opportunity rate), net expected value, and return ratio. Enforces the `$300.00` Jake-CEO autonomous spend ceiling and returns `APPROVE`, `ESCALATE_MIKE`, or `KILL`. |
| `v24.L06` | `capacity_load_pushback` | Evaluates active open loops (`goals + packets + crons`) against the soft cap (`25`) and hard cap (`40`), applies the 14-day pause / 28-day delete outcome-or-death rule, and generates data-backed co-founder pushback when load is `high` or `over`. |
| `v24.L07` | `blast_radius_reversibility` | Classifies operations into Type-1 (irreversible/outward) versus Type-2 (reversible/inward) doors, scores blast radius (`0..100`), assigns reversibility tiers, and compiles concrete pre-flight backup and rollback commands. |
| `v24.L08` | `seeded_scenario_simulator` | Runs a deterministic seeded Monte-Carlo simulation (`N=500` trials) over the DAG waves to estimate latency (`P10/P50/P90`), cost (`P10/P50/P90`), overall success probability, and tail-risk warnings. |
| `v24.L09` | `retry_and_budget_breaker` | Enforces turn caps, wall-clock minute ceilings, spend caps, no-progress spin limits, and consecutive retry kill-switches so execution loops halt cleanly instead of spinning indefinitely. |
| `v24.L10` | `done_test_contract_sealer` | Verifies that every milestone carries a concrete, executable done-test command with expected exit code `0` and seals the complete DAG plan contract with a canonical SHA-256 digest. |

## Verification

Run the standalone test suite:

```bash
python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v24/test_v24.py
```
