# JakeBrain v26 — Self-Healing, Chaos Resilience & Autonomic Recovery Core

**Version:** `v26`  
**Title:** Self-Healing, Chaos Resilience & Autonomic Recovery Core  
**Layers:** `v26.L01` .. `v26.L10` (10 executable layers)  
**Runtime Contract:** Python 3.9+ standard library (`from __future__ import annotations`), deterministic execution, read-only/draft-only remediation posture.

## Architectural Overview

JakeBrain v26 turns runtime faults into classified, bounded, and verifiable recovery transitions without risking runaway retry loops, database lock cascades, or blind process kills. Local SQLite/filesystem health is strictly decoupled from external RPC dependencies (`jake-owen`, remote model gateways) so downstream network turbulence never triggers false local restarts.

## Layer Specifications (`v26.L01` .. `v26.L10`)

### `v26.L01` — `rigrescue_signature_classifier`
Deterministically classifies raw log lines and stderr payloads into canonical RIG failure classes (`HTTP_429_RATE_LIMIT`, `HTTP_402_BILLING`, `HTTP_410_MODEL_EOL`, `HTTP_502_UPSTREAM`, `ECONNREFUSED`, `SQLITE_LOCKED`, `STALE_LEASE`, `OOM_MEMORY_STARVATION`, `SYNTAX_OR_IMPORT`, `TIMEOUT`) and emits draft-only remediation playbooks (`auto_execute: False`).

### `v26.L02` — `decoupled_circuit_breaker`
Executes a full `CLOSED -> OPEN -> HALF_OPEN -> CLOSED` state machine across independent failure domains (`local_core` vs `external_rpc`), guaranteeing that external RPC degradation never contaminates local core health probes.

### `v26.L03` — `decorrelated_jitter_backoff`
Computes deterministic, seeded AWS-style decorrelated-jitter exponential backoff schedules bounded by `base_delay_sec`, `max_delay_sec`, and total `retry_budget_sec`.

### `v26.L04` — `dlq_poison_pill_triage`
Inspects Dead-Letter Queue (DLQ) entries, separating transient retryable failures from permanent poison pills (attempts `>= max_attempts`, schema corruption, or billing/EOL class) and emits a safe replay plan.

### `v26.L05` — `sqlite_wal_health_guard`
Validates SQLite database integrity (`PRAGMA quick_check`, `PRAGMA journal_mode=WAL`), checks required tables, measures WAL file size against checkpoint thresholds, and executes or plans passive `PRAGMA wal_checkpoint(PASSIVE)` without blocking readers.

### `v26.L06` — `mcp_watchdog_planner`
Inspects MCP server script existence, Python AST syntax validity, and process PID liveness (`jake-pai-mcp`), generating loop-guarded dry-run restart plans that halt when restart count reaches the window ceiling.

### `v26.L07` — `orphan_worktree_detector`
Parses `git worktree list --porcelain` snapshots to detect prunable/missing worktree paths, detached HEAD orphans, locked worktrees, and branch collisions strictly read-only.

### `v26.L08` — `regression_rollback_engine`
Compares pre-change and post-change test baselines to detect regressions (any previously passing check that now fails) and builds a deterministic git/artifact rollback plan.

### `v26.L09` — `isolated_chaos_injector`
Runs isolated in-memory and temporary-SQLite fault drills (`simulated_429`, `simulated_sqlite_contention`, `simulated_stale_lock`, `simulated_rpc_timeout`) and verifies that all recovery invariants hold.

### `v26.L10` — `recovery_slo_scoreboard`
Aggregates incident telemetry across layers to compute Mean Time To Recovery (`mttr_sec`), circuit-breaker trip rate, DLQ clearance ratio, chaos drill pass ratio, and an overall resilience score (`0..100`).
