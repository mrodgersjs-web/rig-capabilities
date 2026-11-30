#!/usr/bin/env python3
"""JakeBrain v26 Engine: Self-Healing, Chaos Resilience & Autonomic Recovery Core.

Implements 10 executable layers (v26.L01..v26.L10) using Python 3.9+ stdlib only.
Hard Invariants:
  - Strictly decoupled failure domains: external RPC turbulence NEVER poisons local_core health.
  - Draft-only / dry-run remediation playbooks: NEVER mutates live services or blind-kills processes.
  - Strictly read-only worktree inspection and non-blocking SQLite PASSIVE checkpoint checks.
  - Isolated in-memory / TemporaryDirectory chaos simulations with guaranteed cleanup.
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import posixpath
import random
import re
import sqlite3
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

VERSION = "v26"
TITLE = "Self-Healing, Chaos Resilience & Autonomic Recovery Core"

# ---------------------------------------------------------------------------
# Deterministic Helpers
# ---------------------------------------------------------------------------


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def _sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _normalize_path(raw_path: str) -> str:
    cleaned = str(raw_path or "").strip()
    if not cleaned:
        return ""
    norm = posixpath.normpath(cleaned)
    return norm.rstrip("/") or "/"


def _paths_overlap(path_a: str, path_b: str) -> bool:
    a = _normalize_path(path_a)
    b = _normalize_path(path_b)
    if not a or not b:
        return False
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")


# ---------------------------------------------------------------------------
# L01: RigRescue Signature Classifier
# ---------------------------------------------------------------------------

FAILURE_CLASSES: Tuple[str, ...] = (
    "HTTP_429_RATE_LIMIT",
    "HTTP_402_BILLING",
    "HTTP_410_MODEL_EOL",
    "HTTP_502_UPSTREAM",
    "ECONNREFUSED",
    "SQLITE_LOCKED",
    "STALE_LEASE",
    "OOM_MEMORY_STARVATION",
    "SYNTAX_OR_IMPORT",
    "TIMEOUT",
)

_SIGNATURE_RULES: Tuple[Dict[str, Any], ...] = (
    {
        "failure_class": "HTTP_402_BILLING",
        "pattern": re.compile(
            r"(?:\b402\b|payment[ _-]?required|insufficient[ _-]?quota|credit balance|"
            r"billing[ _-]?(?:hard[ _-]?limit|error|disabled)|spend[ _-]?limit)",
            re.I,
        ),
        "severity": "critical",
        "retryable": False,
        "domain": "external_rpc",
        "summary": "Upstream provider billing/credit exhaustion (HTTP 402).",
        "recommended_actions": [
            "Halt automatic retries on exhausted provider pool immediately.",
            "Fail over to an independent funded provider/model pool via JevRouter.",
            "Emit DEFERRED verdict for gated checks until billing balance is restored.",
        ],
        "draft_commands": ["rig-gate status --json", "curl -sS -o /dev/null -w '%{http_code}' <gateway_health_url>"],
    },
    {
        "failure_class": "HTTP_410_MODEL_EOL",
        "pattern": re.compile(
            r"(?:\b410\b|\bgone\b.*model|model[ _-]?(?:deprecated|eol|retired|decommissioned)|"
            r"model_not_found|unsupported model)",
            re.I,
        ),
        "severity": "high",
        "retryable": False,
        "domain": "external_rpc",
        "summary": "Target model endpoint retired or end-of-life (HTTP 410).",
        "recommended_actions": [
            "Remove retired model ID from active candidate pool.",
            "Select next explicit fallback model from pinned failover chain (never silent downgrade).",
        ],
        "draft_commands": ["grep -rn '<retired_model_id>' ~/.aside/u/0/"],
    },
    {
        "failure_class": "HTTP_429_RATE_LIMIT",
        "pattern": re.compile(
            r"(?:\b429\b|rate[ _-]?limit(?:ed)?|too many requests|requests per minute|"
            r"tokens per minute|retry-after|throttl(?:e|ed|ing))",
            re.I,
        ),
        "severity": "medium",
        "retryable": True,
        "domain": "external_rpc",
        "summary": "Upstream rate limit / quota throttle (HTTP 429).",
        "recommended_actions": [
            "Apply seeded decorrelated-jitter exponential backoff within retry budget.",
            "Spread concurrent workers across distinct non-throttled provider pools.",
        ],
        "draft_commands": ["rig-soar status --json"],
    },
    {
        "failure_class": "SQLITE_LOCKED",
        "pattern": re.compile(
            r"(?:sqlite3\.operationalerror[^\n]*locked|database is locked|"
            r"database table is locked|sqlite_busy|sqlite_locked|cannot start a transaction within a transaction)",
            re.I,
        ),
        "severity": "high",
        "retryable": True,
        "domain": "local_core",
        "summary": "SQLite lock contention (SQLITE_BUSY / SQLITE_LOCKED).",
        "recommended_actions": [
            "Verify PRAGMA journal_mode=WAL and PRAGMA busy_timeout>=10000.",
            "Check WAL size and schedule non-blocking PRAGMA wal_checkpoint(PASSIVE).",
            "Serialize multi-writer transactions through single-writer lease arbiter.",
        ],
        "draft_commands": ["sqlite3 <db_path> 'PRAGMA journal_mode; PRAGMA quick_check;'"],
    },
    {
        "failure_class": "STALE_LEASE",
        "pattern": re.compile(
            r"(?:stale[ _-]?lease|lease[ _-]?expired|orphan(?:ed)?[ _-]?lock|"
            r"lock[ _-]?holder[ _-]?(?:dead|missing)|fencing[ _-]?token[ _-]?(?:stale|mismatch))",
            re.I,
        ),
        "severity": "medium",
        "retryable": True,
        "domain": "local_core",
        "summary": "Expired or orphaned single-writer lease / lock file.",
        "recommended_actions": [
            "Verify holder PID liveness and TTL expiration timestamp before reclamation.",
            "Reclaim expired lease deterministically without breaking active leases.",
        ],
        "draft_commands": ["ps -p <holder_pid> -o pid,etime,command"],
    },
    {
        "failure_class": "OOM_MEMORY_STARVATION",
        "pattern": re.compile(
            r"(?:out of memory|oom[ _-]?killer|killed process|memoryerror|"
            r"cannot allocate memory|\benomem\b|memory starvation|swap thrash)",
            re.I,
        ),
        "severity": "critical",
        "retryable": False,
        "domain": "local_core",
        "summary": "Host or process out-of-memory / memory starvation.",
        "recommended_actions": [
            "Do NOT blind-restart heavy workers on rig128gb cockpit (cap <=40).",
            "Offload memory-heavy generation or model inference to rig96gb / rig256gb.",
            "Verify HTTP-alive + login-dead hosts for memory exhaustion via rigrescue.",
        ],
        "draft_commands": ["vm_stat", "ps aux -m | head -n 15"],
    },
    {
        "failure_class": "SYNTAX_OR_IMPORT",
        "pattern": re.compile(
            r"(?:syntaxerror|indentationerror|taberror|importerror|"
            r"modulenotfounderror|no module named|cannot import name|nameerror)",
            re.I,
        ),
        "severity": "critical",
        "retryable": False,
        "domain": "local_core",
        "summary": "Static Python syntax or module import failure.",
        "recommended_actions": [
            "Block watchdog restart immediately to prevent crash-looping.",
            "Run python3 -m py_compile / AST syntax verification and repair import path.",
        ],
        "draft_commands": ["python3 -m py_compile <target_file>"],
    },
    {
        "failure_class": "HTTP_502_UPSTREAM",
        "pattern": re.compile(
            r"(?:\b502\b|\b503\b|\b504\b|bad gateway|service unavailable|"
            r"gateway timeout|upstream connect error|reset before headers)",
            re.I,
        ),
        "severity": "high",
        "retryable": True,
        "domain": "external_rpc",
        "summary": "Upstream reverse-proxy or gateway failure (HTTP 502/503/504).",
        "recommended_actions": [
            "Trip external_rpc circuit breaker if consecutive failures reach threshold.",
            "Keep local_core healthy and isolated while probing upstream recovery.",
        ],
        "draft_commands": ["tail -n 50 <gateway_log_path>"],
    },
    {
        "failure_class": "ECONNREFUSED",
        "pattern": re.compile(
            r"(?:econnrefused|connection refused|errno\s*(?:61|111)|"
            r"failed to connect to|connect call failed)",
            re.I,
        ),
        "severity": "high",
        "retryable": True,
        "domain": "external_rpc",
        "summary": "Target TCP/Unix socket refused connection (service down or wrong port).",
        "recommended_actions": [
            "Verify target service PID, port binding, and launchd/systemd status read-only.",
            "Queue dry-run restart plan only after AST/syntax and restart-window checks pass.",
        ],
        "draft_commands": ["lsof -i :<port>", "launchctl list | grep -i rig"],
    },
    {
        "failure_class": "TIMEOUT",
        "pattern": re.compile(
            r"(?:timed[ _-]?out|\btimeout\b|readtimeout|connecttimeout|"
            r"deadline exceeded|\betimedout\b|socket\.timeout)",
            re.I,
        ),
        "severity": "medium",
        "retryable": True,
        "domain": "external_rpc",
        "summary": "Operation or RPC call exceeded configured deadline.",
        "recommended_actions": [
            "Record failure in target domain circuit breaker without poisoning local_core.",
            "Schedule bounded decorrelated-jitter retry or stage into DLQ on budget exhaustion.",
        ],
        "draft_commands": ["rig-soar status --json"],
    },
)


def _classify_single_log(text: str) -> Dict[str, Any]:
    raw = str(text or "")
    for rule in _SIGNATURE_RULES:
        m = rule["pattern"].search(raw)
        if m:
            return {
                "matched": True,
                "failure_class": rule["failure_class"],
                "severity": rule["severity"],
                "retryable": rule["retryable"],
                "domain": rule["domain"],
                "matched_token": m.group(0),
                "playbook": {
                    "auto_execute": False,
                    "never_blind_restart": True,
                    "summary": rule["summary"],
                    "recommended_actions": list(rule["recommended_actions"]),
                    "draft_commands": list(rule["draft_commands"]),
                },
            }
    return {
        "matched": False,
        "failure_class": "NO_MATCH" if not raw.strip() else "UNKNOWN_FAILURE",
        "severity": "low" if not raw.strip() else "medium",
        "retryable": False,
        "domain": "unknown",
        "matched_token": None,
        "playbook": {
            "auto_execute": False,
            "never_blind_restart": True,
            "summary": "No known RigRescue failure signature matched.",
            "recommended_actions": ["Inspect full context manually before retrying."],
            "draft_commands": [],
        },
    }


def _default_log_samples() -> List[Dict[str, str]]:
    return [
        {"id": "log-01", "source": "litellm-proxy", "text": "HTTP 429 Too Many Requests: rate limit exceeded; retry-after=8"},
        {"id": "log-02", "source": "state-db", "text": "sqlite3.OperationalError: database is locked during checkpoint"},
        {"id": "log-03", "source": "autark-rpc", "text": "HTTP 502 Bad Gateway: upstream connect error reset before headers"},
        {"id": "log-04", "source": "jake-pai-mcp", "text": "ConnectionRefusedError: [Errno 61] Connection refused on 127.0.0.1:47811"},
    ]


def layer_01_rigrescue_signature_classifier(payload: dict, state: Any = None) -> Tuple[dict, List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    raw_logs: List[Dict[str, str]] = []
    if "logs" in payload:
        logs_val = payload["logs"]
        if not isinstance(logs_val, list):
            raise ValueError("logs must be a list")
        for idx, item in enumerate(logs_val):
            if isinstance(item, str):
                raw_logs.append({"id": f"log-{idx + 1:02d}", "source": "stderr", "text": item})
            elif isinstance(item, dict):
                raw_logs.append(
                    {
                        "id": str(item.get("id") or f"log-{idx + 1:02d}"),
                        "source": str(item.get("source") or "stderr"),
                        "text": str(item.get("text") or item.get("stderr") or item.get("message") or ""),
                    }
                )
            else:
                raise ValueError(f"logs[{idx}] must be string or dict")
    elif "log_text" in payload or "stderr" in payload:
        txt = str(payload.get("log_text") or payload.get("stderr") or "")
        raw_logs.append({"id": "log-01", "source": str(payload.get("source") or "stderr"), "text": txt})
    else:
        raw_logs = _default_log_samples()

    classifications: List[Dict[str, Any]] = []
    class_counts: Dict[str, int] = {}
    retryable_count = 0
    permanent_count = 0

    for entry in raw_logs:
        cls = _classify_single_log(entry["text"])
        fc = cls["failure_class"]
        class_counts[fc] = class_counts.get(fc, 0) + 1
        if cls["matched"]:
            if cls["retryable"]:
                retryable_count += 1
            else:
                permanent_count += 1
        classifications.append(
            {
                "id": entry["id"],
                "source": entry["source"],
                "text_excerpt": entry["text"][:160],
                **cls,
            }
        )

    invariants = [
        "signature classifier is 100% deterministic over all 10 canonical RIG failure classes",
        "every remediation playbook enforces auto_execute=False and never_blind_restart=True",
        "permanent failures (402, 410, syntax/import, OOM) are marked retryable=False",
    ]
    return (
        {
            "logs_inspected": len(classifications),
            "matched_count": sum(1 for c in classifications if c["matched"]),
            "retryable_count": retryable_count,
            "permanent_count": permanent_count,
            "class_counts": class_counts,
            "classifications": classifications,
            "supported_failure_classes": list(FAILURE_CLASSES),
            "draft_only": True,
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L02: Decoupled Circuit Breaker
# ---------------------------------------------------------------------------

VALID_DOMAINS = frozenset({"local_core", "external_rpc"})
VALID_BREAKER_STATES = frozenset({"CLOSED", "OPEN", "HALF_OPEN"})


def layer_02_decoupled_circuit_breaker(payload: dict, state: Any = None) -> Tuple[dict, List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    failure_threshold = int(payload.get("failure_threshold", 3))
    cooldown_sec = float(payload.get("cooldown_sec", 60.0))
    half_open_success_threshold = int(payload.get("half_open_success_threshold", 1))
    if failure_threshold < 1:
        raise ValueError("failure_threshold must be >= 1")
    if cooldown_sec < 0:
        raise ValueError("cooldown_sec must be >= 0")
    if half_open_success_threshold < 1:
        raise ValueError("half_open_success_threshold must be >= 1")

    # Initialize isolated domain breakers
    breakers: Dict[str, Dict[str, Any]] = {
        "local_core:sqlite_wal": {
            "domain": "local_core",
            "target": "local_core:sqlite_wal",
            "state": "CLOSED",
            "failure_count": 0,
            "half_open_successes": 0,
            "opened_at_epoch": None,
            "last_error": None,
            "trip_count": 0,
        },
        "external_rpc:autark_owen": {
            "domain": "external_rpc",
            "target": "external_rpc:autark_owen",
            "state": "CLOSED",
            "failure_count": 0,
            "half_open_successes": 0,
            "opened_at_epoch": None,
            "last_error": None,
            "trip_count": 0,
        },
    }

    if isinstance(payload.get("initial_breakers"), dict):
        for key, bdata in payload["initial_breakers"].items():
            if not isinstance(bdata, dict):
                raise ValueError(f"initial_breakers[{key!r}] must be a dict")
            dom = str(bdata.get("domain") or ("local_core" if str(key).startswith("local_core") else "external_rpc"))
            if dom not in VALID_DOMAINS:
                raise ValueError(f"invalid breaker domain {dom!r}; expected one of {sorted(VALID_DOMAINS)}")
            st_val = str(bdata.get("state") or "CLOSED").upper()
            if st_val not in VALID_BREAKER_STATES:
                raise ValueError(f"invalid breaker state {st_val!r}")
            breakers[str(key)] = {
                "domain": dom,
                "target": str(bdata.get("target") or key),
                "state": st_val,
                "failure_count": int(bdata.get("failure_count", 0)),
                "half_open_successes": int(bdata.get("half_open_successes", 0)),
                "opened_at_epoch": bdata.get("opened_at_epoch"),
                "last_error": bdata.get("last_error"),
                "trip_count": int(bdata.get("trip_count", 0)),
            }

    if "events" in payload:
        events = payload["events"]
        if not isinstance(events, list):
            raise ValueError("events must be a list")
    else:
        # Full lifecycle probe demonstrating external_rpc OPEN -> HALF_OPEN -> CLOSED while local_core stays CLOSED
        events = [
            {"domain": "local_core", "target": "local_core:sqlite_wal", "outcome": "success", "ts_epoch": 1000.0},
            {"domain": "external_rpc", "target": "external_rpc:autark_owen", "outcome": "failure", "ts_epoch": 1001.0, "error": "HTTP 502"},
            {"domain": "external_rpc", "target": "external_rpc:autark_owen", "outcome": "failure", "ts_epoch": 1002.0, "error": "HTTP 502"},
            {"domain": "external_rpc", "target": "external_rpc:autark_owen", "outcome": "failure", "ts_epoch": 1003.0, "error": "HTTP 502"},
            {"domain": "external_rpc", "target": "external_rpc:autark_owen", "outcome": "probe", "ts_epoch": 1020.0},
            {"domain": "local_core", "target": "local_core:sqlite_wal", "outcome": "success", "ts_epoch": 1021.0},
            {"domain": "external_rpc", "target": "external_rpc:autark_owen", "outcome": "success", "ts_epoch": 1065.0},
        ]

    transitions: List[Dict[str, Any]] = []
    short_circuited_count = 0
    total_evaluations = 0

    for idx, ev in enumerate(events):
        if not isinstance(ev, dict):
            raise ValueError(f"events[{idx}] must be a dict")
        dom = str(ev.get("domain") or "external_rpc")
        if dom not in VALID_DOMAINS:
            raise ValueError(f"invalid event domain {dom!r}; expected {sorted(VALID_DOMAINS)}")
        raw_target = str(ev.get("target") or f"{dom}:default")
        target = raw_target if raw_target.startswith(f"{dom}:") else f"{dom}:{raw_target}"
        outcome = str(ev.get("outcome") or "probe").lower()
        if outcome not in ("success", "failure", "probe"):
            raise ValueError(f"invalid outcome {outcome!r}; expected success|failure|probe")
        ts_epoch = float(ev.get("ts_epoch", 1000.0 + idx))
        err_msg = ev.get("error")

        if target not in breakers:
            breakers[target] = {
                "domain": dom,
                "target": target,
                "state": "CLOSED",
                "failure_count": 0,
                "half_open_successes": 0,
                "opened_at_epoch": None,
                "last_error": None,
                "trip_count": 0,
            }

        b = breakers[target]
        if b["domain"] != dom:
            raise ValueError(f"cross-domain target collision for {target!r}: {b['domain']} != {dom}")

        total_evaluations += 1
        prev_state = b["state"]
        allowed = True
        fast_failed = False

        # Cooldown expiry check for OPEN -> HALF_OPEN
        if b["state"] == "OPEN":
            opened_at = float(b["opened_at_epoch"] or 0.0)
            if (ts_epoch - opened_at) >= cooldown_sec:
                b["state"] = "HALF_OPEN"
                b["half_open_successes"] = 0
                if outcome != "probe":
                    transitions.append(
                        {
                            "step": idx + 1,
                            "domain": dom,
                            "target": target,
                            "outcome": "cooldown_expired",
                            "ts_epoch": ts_epoch,
                            "from_state": "OPEN",
                            "to_state": "HALF_OPEN",
                            "allowed": True,
                            "fast_failed": False,
                            "failure_count": b["failure_count"],
                        }
                    )
                    prev_state = "HALF_OPEN"
            else:
                allowed = False
                fast_failed = True
                short_circuited_count += 1

        if allowed:
            if b["state"] == "CLOSED":
                if outcome == "failure":
                    b["failure_count"] += 1
                    b["last_error"] = str(err_msg or "failure")
                    if b["failure_count"] >= failure_threshold:
                        b["state"] = "OPEN"
                        b["opened_at_epoch"] = ts_epoch
                        b["trip_count"] += 1
                elif outcome == "success":
                    b["failure_count"] = 0
                    b["last_error"] = None
            elif b["state"] == "HALF_OPEN":
                if outcome == "success":
                    b["half_open_successes"] += 1
                    if b["half_open_successes"] >= half_open_success_threshold:
                        b["state"] = "CLOSED"
                        b["failure_count"] = 0
                        b["half_open_successes"] = 0
                        b["opened_at_epoch"] = None
                        b["last_error"] = None
                elif outcome == "failure":
                    b["state"] = "OPEN"
                    b["opened_at_epoch"] = ts_epoch
                    b["half_open_successes"] = 0
                    b["trip_count"] += 1
                    b["last_error"] = str(err_msg or "half_open_probe_failed")

        transitions.append(
            {
                "step": idx + 1,
                "domain": dom,
                "target": target,
                "outcome": outcome,
                "ts_epoch": ts_epoch,
                "from_state": prev_state,
                "to_state": b["state"],
                "allowed": allowed,
                "fast_failed": fast_failed,
                "failure_count": b["failure_count"],
            }
        )

    if state is not None and hasattr(state, "upsert_circuit_breaker") and bool(payload.get("persist_state", True)):
        for target, b in breakers.items():
            opened_iso = (
                time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(float(b["opened_at_epoch"])))
                if b["opened_at_epoch"] is not None
                else None
            )
            state.upsert_circuit_breaker(
                target=target,
                state=b["state"],
                failure_count=b["failure_count"],
                opened_at=opened_iso,
                cooldown_sec=int(cooldown_sec),
                last_error=b["last_error"],
            )

    local_breakers = [b for b in breakers.values() if b["domain"] == "local_core"]
    external_breakers = [b for b in breakers.values() if b["domain"] == "external_rpc"]
    local_core_healthy = all(b["state"] == "CLOSED" for b in local_breakers)
    external_trips = sum(b["trip_count"] for b in external_breakers)
    local_trips = sum(b["trip_count"] for b in local_breakers)

    invariants = [
        "state transitions strictly obey CLOSED -> OPEN -> HALF_OPEN -> CLOSED (or HALF_OPEN -> OPEN on probe failure)",
        "external_rpc failures and OPEN breakers never alter or poison local_core breaker health",
        "OPEN breakers fast-fail calls before cooldown expiry without downstream overload",
    ]
    return (
        {
            "total_evaluations": total_evaluations,
            "short_circuited_count": short_circuited_count,
            "external_rpc_trip_count": external_trips,
            "local_core_trip_count": local_trips,
            "local_core_healthy": local_core_healthy,
            "domains_isolated": True,
            "domain_summary": {
                "local_core": {b["target"]: b["state"] for b in local_breakers},
                "external_rpc": {b["target"]: b["state"] for b in external_breakers},
            },
            "breakers": breakers,
            "transitions": transitions,
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L03: Decorrelated Jitter Backoff
# ---------------------------------------------------------------------------

_NON_RETRYABLE_CLASSES = frozenset(
    {"HTTP_402_BILLING", "HTTP_410_MODEL_EOL", "SYNTAX_OR_IMPORT", "OOM_MEMORY_STARVATION", "SCHEMA_CORRUPTION"}
)


def _compute_decorrelated_jitter_schedule(
    seed: int,
    base_delay_sec: float,
    max_delay_sec: float,
    retry_budget_sec: float,
    max_attempts: int,
) -> Dict[str, Any]:
    rng = random.Random(int(seed))
    schedule: List[Dict[str, Any]] = []
    prev_sleep = float(base_delay_sec)
    cumulative = 0.0
    budget_exhausted = False

    for attempt in range(1, max_attempts + 1):
        upper = max(base_delay_sec, prev_sleep * 3.0)
        raw_sleep = rng.uniform(base_delay_sec, upper)
        bounded_sleep = round(min(max_delay_sec, max(base_delay_sec, raw_sleep)), 4)

        if cumulative + bounded_sleep > retry_budget_sec + 1e-9:
            budget_exhausted = True
            break

        cumulative = round(cumulative + bounded_sleep, 4)
        schedule.append(
            {
                "attempt": attempt,
                "delay_sec": bounded_sleep,
                "cumulative_sec": cumulative,
            }
        )
        prev_sleep = bounded_sleep

    return {
        "schedule": schedule,
        "attempts_scheduled": len(schedule),
        "total_scheduled_sec": cumulative,
        "budget_exhausted": budget_exhausted,
    }


def layer_03_decorrelated_jitter_backoff(payload: dict, state: Any = None) -> Tuple[dict, List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    seed = int(payload.get("seed", 20261119))
    base_delay_sec = float(payload.get("base_delay_sec", 1.0))
    max_delay_sec = float(payload.get("max_delay_sec", 30.0))
    retry_budget_sec = float(payload.get("retry_budget_sec", 60.0))
    max_attempts = int(payload.get("max_attempts", 6))
    failure_class = str(payload.get("failure_class") or "HTTP_429_RATE_LIMIT").upper()

    if base_delay_sec <= 0.0:
        raise ValueError("base_delay_sec must be > 0")
    if max_delay_sec < base_delay_sec:
        raise ValueError("max_delay_sec must be >= base_delay_sec")
    if retry_budget_sec < 0.0:
        raise ValueError("retry_budget_sec must be >= 0")
    if max_attempts < 1:
        raise ValueError("max_attempts must be >= 1")

    if failure_class in _NON_RETRYABLE_CLASSES:
        return (
            {
                "seed": seed,
                "failure_class": failure_class,
                "should_retry": False,
                "skip_reason": f"{failure_class} is non-retryable; abort retry schedule",
                "base_delay_sec": base_delay_sec,
                "max_delay_sec": max_delay_sec,
                "retry_budget_sec": retry_budget_sec,
                "max_attempts": max_attempts,
                "attempts_scheduled": 0,
                "total_scheduled_sec": 0.0,
                "budget_exhausted": False,
                "schedule": [],
            },
            [
                "non-retryable failure classes emit empty retry schedule (should_retry=False)",
                "all scheduled delays obey base_delay_sec <= delay <= max_delay_sec",
                "cumulative delay never exceeds retry_budget_sec",
            ],
        )

    computed = _compute_decorrelated_jitter_schedule(
        seed=seed,
        base_delay_sec=base_delay_sec,
        max_delay_sec=max_delay_sec,
        retry_budget_sec=retry_budget_sec,
        max_attempts=max_attempts,
    )

    invariants = [
        "identical seed + bounds always produce identical deterministic jitter schedule",
        "every attempt delay satisfies base_delay_sec <= delay_sec <= max_delay_sec",
        "cumulative backoff time strictly stays <= retry_budget_sec and attempts <= max_attempts",
    ]
    return (
        {
            "seed": seed,
            "failure_class": failure_class,
            "should_retry": computed["attempts_scheduled"] > 0,
            "base_delay_sec": base_delay_sec,
            "max_delay_sec": max_delay_sec,
            "retry_budget_sec": retry_budget_sec,
            "max_attempts": max_attempts,
            **computed,
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L04: DLQ Poison Pill Triage
# ---------------------------------------------------------------------------


def _default_dlq_items() -> List[Dict[str, Any]]:
    return [
        {
            "id": 1,
            "source_queue": "jake_to_owen_queue",
            "item_id": "DLG-20261119-001",
            "error": "HTTP 429 rate limit exceeded",
            "retry_count": 1,
            "payload": {"task_id": "T-101", "step": 2},
        },
        {
            "id": 2,
            "source_queue": "jake_to_owen_queue",
            "item_id": "DLG-20261119-002",
            "error": "Connection refused on 127.0.0.1:47811",
            "retry_count": 0,
            "payload": {"task_id": "T-102", "step": 1},
        },
        {
            "id": 3,
            "source_queue": "jake_to_owen_queue",
            "item_id": "DLG-20261119-003",
            "error": "HTTP 402 Payment Required: insufficient_quota",
            "retry_count": 1,
            "payload": {"task_id": "T-103", "step": 4},
        },
        {
            "id": 4,
            "source_queue": "jake_to_owen_queue",
            "item_id": "DLG-20261119-004",
            "error": "Operation timed out after 30s",
            "retry_count": 3,
            "payload": {"task_id": "T-104", "step": 3},
        },
    ]


def layer_04_dlq_poison_pill_triage(payload: dict, state: Any = None) -> Tuple[dict, List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    max_retries = int(payload.get("max_retries", 3))
    if max_retries < 1:
        raise ValueError("max_retries must be >= 1")
    seed = int(payload.get("seed", 20261119))
    base_delay_sec = float(payload.get("base_delay_sec", 1.0))
    max_delay_sec = float(payload.get("max_delay_sec", 30.0))

    if "dlq_items" in payload:
        raw_items = payload["dlq_items"]
        if not isinstance(raw_items, list):
            raise ValueError("dlq_items must be a list")
    elif state is not None and hasattr(state, "list_dlq"):
        db_items = state.list_dlq(status="pending", limit=100)
        raw_items = db_items if db_items else _default_dlq_items()
    else:
        raw_items = _default_dlq_items()

    retryable_items: List[Dict[str, Any]] = []
    poison_pills: List[Dict[str, Any]] = []
    replay_plan: List[Dict[str, Any]] = []

    jitter = _compute_decorrelated_jitter_schedule(
        seed=seed,
        base_delay_sec=base_delay_sec,
        max_delay_sec=max_delay_sec,
        retry_budget_sec=max(300.0, len(raw_items) * max_delay_sec),
        max_attempts=max(1, len(raw_items)),
    )
    delays = [s["delay_sec"] for s in jitter["schedule"]]

    for idx, item in enumerate(raw_items):
        if not isinstance(item, dict):
            poison_pills.append(
                {
                    "item_id": f"malformed-{idx}",
                    "triage": "POISON_PILL",
                    "reason": "non_dict_dlq_record",
                    "failure_class": "SCHEMA_CORRUPTION",
                }
            )
            continue

        item_id = str(item.get("item_id") or "").strip()
        retry_count = int(item.get("retry_count", 0))
        err_text = str(item.get("error") or "")
        item_payload = item.get("payload")
        explicit_fc = str(item.get("failure_class") or "").upper()
        cls = _classify_single_log(err_text)
        failure_class = explicit_fc if explicit_fc else cls["failure_class"]
        is_corrupt = bool(item.get("corrupt", False)) or not isinstance(item_payload, dict) or not item_id

        poison_reasons: List[str] = []
        if is_corrupt:
            poison_reasons.append("malformed_payload_or_missing_item_id")
        if retry_count >= max_retries:
            poison_reasons.append(f"retry_budget_exhausted ({retry_count} >= {max_retries})")
        if failure_class in _NON_RETRYABLE_CLASSES:
            poison_reasons.append(f"permanent_failure_class ({failure_class})")

        if poison_reasons:
            poison_pills.append(
                {
                    "id": item.get("id"),
                    "item_id": item_id or f"missing-id-{idx}",
                    "source_queue": str(item.get("source_queue") or "default"),
                    "retry_count": retry_count,
                    "failure_class": failure_class,
                    "triage": "POISON_PILL",
                    "quarantine_reasons": poison_reasons,
                    "action": "QUARANTINE_AND_ALERT",
                }
            )
            if state is not None and bool(payload.get("apply_triage_to_state", False)) and item.get("id") is not None:
                state.update_dlq_status(int(item["id"]), "poison_pill", retry_count=retry_count)
        else:
            delay = delays[len(replay_plan)] if len(replay_plan) < len(delays) else base_delay_sec
            idem_key = _sha256_hex(_canonical_json({"item_id": item_id, "payload": item_payload, "attempt": retry_count + 1}))[:16]
            entry = {
                "id": item.get("id"),
                "item_id": item_id,
                "source_queue": str(item.get("source_queue") or "default"),
                "retry_count": retry_count,
                "next_attempt": retry_count + 1,
                "failure_class": failure_class,
                "triage": "RETRYABLE_TRANSIENT",
                "backoff_delay_sec": delay,
                "idempotency_key": f"replay-{idem_key}",
                "dry_run": True,
                "action": "SAFE_REPLAY_STAGED",
            }
            retryable_items.append(entry)
            replay_plan.append(entry)

    total = len(raw_items)
    triaged_count = len(retryable_items) + len(poison_pills)
    clearance_ratio = round(triaged_count / total, 4) if total > 0 else 1.0

    invariants = [
        "items with retry_count >= max_retries or permanent failure class are quarantined as POISON_PILL",
        "malformed or missing-ID DLQ entries never enter the replay plan",
        "every replay plan entry carries a deterministic idempotency_key, bounded backoff delay, and dry_run=True",
    ]
    return (
        {
            "total_inspected": total,
            "max_retries": max_retries,
            "retryable_count": len(retryable_items),
            "poison_pill_count": len(poison_pills),
            "clearance_ratio": clearance_ratio,
            "replay_plan": replay_plan,
            "poison_pills": poison_pills,
            "dry_run": True,
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L05: SQLite WAL Health Guard
# ---------------------------------------------------------------------------

_DEFAULT_REQUIRED_TABLES: Tuple[str, ...] = (
    "working_memory",
    "task_checkpoints",
    "heartbeats",
    "circuit_breakers",
    "dead_letter_queue",
)


def _inspect_sqlite_wal_db(
    db_path: Path,
    required_tables: Sequence[str],
    wal_threshold_bytes: int,
    execute_passive_checkpoint: bool,
) -> Dict[str, Any]:
    if not db_path.is_file():
        return {
            "db_path": str(db_path),
            "db_exists": False,
            "healthy": False,
            "quick_check_ok": False,
            "quick_check_result": "missing_db_file",
            "journal_mode": "missing",
            "wal_bytes": 0,
            "wal_threshold_bytes": wal_threshold_bytes,
            "checkpoint_needed": False,
            "checkpoint_mode": "PASSIVE",
            "checkpoint_executed": False,
            "checkpoint_result": None,
            "missing_tables": list(required_tables),
            "blocking_readers": False,
        }

    wal_path = Path(str(db_path) + "-wal")
    wal_bytes_before = wal_path.stat().st_size if wal_path.is_file() else 0
    db_bytes = db_path.stat().st_size

    conn = sqlite3.connect(str(db_path), timeout=5.0, isolation_level=None)
    try:
        conn.execute("PRAGMA busy_timeout=5000;")
        jm_row = conn.execute("PRAGMA journal_mode;").fetchone()
        journal_mode = str(jm_row[0]).lower() if jm_row else "unknown"

        qc_rows = conn.execute("PRAGMA quick_check;").fetchall()
        qc_vals = [str(r[0]) for r in qc_rows]
        quick_check_ok = qc_vals == ["ok"]

        present_tables = {
            str(r[0])
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type IN ('table', 'view')"
            ).fetchall()
        }
        missing_tables = [t for t in required_tables if t not in present_tables]

        checkpoint_needed = wal_bytes_before >= wal_threshold_bytes
        checkpoint_executed = False
        checkpoint_result: Optional[Dict[str, int]] = None

        if execute_passive_checkpoint:
            cp_row = conn.execute("PRAGMA wal_checkpoint(PASSIVE);").fetchone()
            checkpoint_executed = True
            if cp_row is not None:
                checkpoint_result = {
                    "busy": int(cp_row[0]),
                    "log_frames": int(cp_row[1]),
                    "checkpointed_frames": int(cp_row[2]),
                }
    finally:
        conn.close()

    wal_bytes_after = wal_path.stat().st_size if wal_path.is_file() else 0
    healthy = quick_check_ok and journal_mode == "wal" and len(missing_tables) == 0

    return {
        "db_path": str(db_path),
        "db_exists": True,
        "db_bytes": db_bytes,
        "healthy": healthy,
        "quick_check_ok": quick_check_ok,
        "quick_check_result": qc_vals,
        "journal_mode": journal_mode,
        "wal_bytes": wal_bytes_before,
        "wal_bytes_after": wal_bytes_after,
        "wal_threshold_bytes": wal_threshold_bytes,
        "checkpoint_needed": checkpoint_needed,
        "checkpoint_mode": "PASSIVE",
        "checkpoint_executed": checkpoint_executed,
        "checkpoint_result": checkpoint_result,
        "present_table_count": len(present_tables),
        "missing_tables": missing_tables,
        "blocking_readers": False,
    }


def layer_05_sqlite_wal_health_guard(payload: dict, state: Any = None) -> Tuple[dict, List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    wal_threshold_bytes = int(payload.get("wal_threshold_bytes", 4 * 1024 * 1024))
    if wal_threshold_bytes < 0:
        raise ValueError("wal_threshold_bytes must be >= 0")
    execute_passive_checkpoint = bool(payload.get("execute_passive_checkpoint", False))

    req_tables_raw = payload.get("required_tables")
    if req_tables_raw is not None:
        if not isinstance(req_tables_raw, list):
            raise ValueError("required_tables must be a list")
        required_tables = [str(t) for t in req_tables_raw]
    else:
        required_tables = list(_DEFAULT_REQUIRED_TABLES)

    if payload.get("db_path"):
        db_path = Path(str(payload["db_path"])).expanduser().resolve()
        res = _inspect_sqlite_wal_db(db_path, required_tables, wal_threshold_bytes, execute_passive_checkpoint)
        res["ephemeral_fixture"] = False
    elif state is not None and hasattr(state, "db_path"):
        db_path = Path(state.db_path)
        res = _inspect_sqlite_wal_db(db_path, required_tables, wal_threshold_bytes, execute_passive_checkpoint)
        res["ephemeral_fixture"] = False
    else:
        # Run against an isolated ephemeral WAL DB so live state is never touched by default probes
        with tempfile.TemporaryDirectory(prefix="jb_v26_wal_") as tmpdir:
            tmp_db = Path(tmpdir) / "probe_wal.db"
            c = sqlite3.connect(str(tmp_db), isolation_level=None)
            try:
                c.execute("PRAGMA journal_mode=WAL;")
                for tbl in required_tables:
                    safe_tbl = re.sub(r"[^A-Za-z0-9_]", "_", tbl)
                    c.execute(f"CREATE TABLE IF NOT EXISTS {safe_tbl} (id INTEGER PRIMARY KEY, val TEXT);")
                c.execute("INSERT INTO working_memory (val) VALUES ('wal_probe');")
            finally:
                c.close()
            res = _inspect_sqlite_wal_db(tmp_db, required_tables, wal_threshold_bytes, execute_passive_checkpoint=True)
            res["ephemeral_fixture"] = True

    invariants = [
        "PRAGMA quick_check must return ['ok'] and journal_mode must equal 'wal'",
        "all required schema tables are verified present with zero missing tables",
        "checkpoint mode is strictly PASSIVE so concurrent SQLite readers are never blocked",
    ]
    return res, invariants


# ---------------------------------------------------------------------------
# L06: MCP Watchdog Planner
# ---------------------------------------------------------------------------


def _validate_python_syntax(script_path: Optional[str], source_code: Optional[str]) -> Dict[str, Any]:
    if source_code is not None:
        try:
            ast.parse(source_code)
            return {"file_exists": True, "syntax_ok": True, "syntax_error": None}
        except SyntaxError as exc:
            return {"file_exists": True, "syntax_ok": False, "syntax_error": f"{exc.msg} (line {exc.lineno})"}

    if script_path:
        p = Path(str(script_path)).expanduser()
        if not p.is_file():
            return {"file_exists": False, "syntax_ok": False, "syntax_error": f"missing file: {p}"}
        try:
            src = p.read_text(encoding="utf-8")
            ast.parse(src, filename=str(p))
            return {"file_exists": True, "syntax_ok": True, "syntax_error": None}
        except SyntaxError as exc:
            return {"file_exists": True, "syntax_ok": False, "syntax_error": f"{exc.msg} (line {exc.lineno})"}

    return {"file_exists": False, "syntax_ok": False, "syntax_error": "no script_path or source_code provided"}


def layer_06_mcp_watchdog_planner(payload: dict, state: Any = None) -> Tuple[dict, List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    max_restarts_in_window = int(payload.get("max_restarts_in_window", 3))
    heartbeat_timeout_sec = float(payload.get("heartbeat_timeout_sec", 120.0))
    if max_restarts_in_window < 1:
        raise ValueError("max_restarts_in_window must be >= 1")
    if heartbeat_timeout_sec <= 0.0:
        raise ValueError("heartbeat_timeout_sec must be > 0")

    if "servers" in payload:
        servers = payload["servers"]
        if not isinstance(servers, list):
            raise ValueError("servers must be a list")
    else:
        servers = [
            {
                "name": "jake-pai-mcp",
                "script_path": str(Path(__file__).resolve()),
                "pid": 41002,
                "pid_alive": True,
                "heartbeat_age_sec": 12.0,
                "restarts_in_window": 0,
                "port": 47811,
            },
            {
                "name": "jake-pai-mcp-standby",
                "source_code": "def serve():\n    return 'ok'\n",
                "pid": None,
                "pid_alive": False,
                "heartbeat_age_sec": 450.0,
                "restarts_in_window": 1,
                "port": 47812,
            },
        ]

    server_reports: List[Dict[str, Any]] = []
    restart_plans: List[Dict[str, Any]] = []
    blocked_servers: List[str] = []

    for idx, srv in enumerate(servers):
        if not isinstance(srv, dict):
            raise ValueError(f"servers[{idx}] must be a dict")
        name = str(srv.get("name") or f"mcp-server-{idx + 1}")
        pid = srv.get("pid")
        pid_alive = bool(srv.get("pid_alive", pid is not None))
        hb_age = float(srv.get("heartbeat_age_sec", 0.0))
        restarts = int(srv.get("restarts_in_window", 0))
        port = srv.get("port")

        check = _validate_python_syntax(srv.get("script_path"), srv.get("source_code"))
        is_stale_hb = hb_age > heartbeat_timeout_sec
        needs_restart = (not pid_alive) or is_stale_hb

        if not check["file_exists"]:
            decision = "BLOCKED_MISSING_ENTRYPOINT"
            blocked_servers.append(name)
        elif not check["syntax_ok"]:
            decision = "BLOCKED_SYNTAX_ERROR"
            blocked_servers.append(name)
        elif not needs_restart:
            decision = "HEALTHY_NO_ACTION"
        elif restarts >= max_restarts_in_window:
            decision = "CIRCUIT_OPEN_LOOP_GUARD"
            blocked_servers.append(name)
        else:
            decision = "DRY_RUN_RESTART_PLANNED"
            plan = {
                "server": name,
                "port": port,
                "dry_run": True,
                "auto_execute": False,
                "blind_kill": False,
                "restarts_in_window": restarts,
                "max_restarts_in_window": max_restarts_in_window,
                "trigger_reason": "pid_not_alive" if not pid_alive else f"heartbeat_stale ({hb_age}s > {heartbeat_timeout_sec}s)",
                "steps": [
                    f"Verify AST syntax clean for {name}",
                    f"If stale PID {pid} exists, send SIGTERM and wait 5s (no blind kill -9 loop)" if pid else "Confirm no orphan socket listener",
                    f"Stage supervised start command for {name} (dry_run=True)",
                ],
            }
            restart_plans.append(plan)

        server_reports.append(
            {
                "name": name,
                "pid": pid,
                "pid_alive": pid_alive,
                "heartbeat_age_sec": hb_age,
                "restarts_in_window": restarts,
                "file_exists": check["file_exists"],
                "syntax_ok": check["syntax_ok"],
                "syntax_error": check["syntax_error"],
                "decision": decision,
            }
        )

    invariants = [
        "missing entrypoints or Python AST syntax errors strictly block restarts to prevent crash loops",
        "restarts_in_window >= max_restarts_in_window trips CIRCUIT_OPEN_LOOP_GUARD",
        "every planned restart is strictly dry_run=True, auto_execute=False, blind_kill=False",
    ]
    return (
        {
            "servers_checked": len(server_reports),
            "healthy_count": sum(1 for r in server_reports if r["decision"] == "HEALTHY_NO_ACTION"),
            "restart_planned_count": len(restart_plans),
            "blocked_count": len(blocked_servers),
            "blocked_servers": blocked_servers,
            "server_reports": server_reports,
            "restart_plans": restart_plans,
            "dry_run": True,
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L07: Orphan Worktree Detector
# ---------------------------------------------------------------------------


def _parse_worktree_porcelain(porcelain_text: str) -> List[Dict[str, Any]]:
    entries: List[Dict[str, Any]] = []
    current: Optional[Dict[str, Any]] = None

    for raw_line in (porcelain_text or "").splitlines():
        line = raw_line.strip()
        if not line:
            if current is not None:
                entries.append(current)
                current = None
            continue

        if line.startswith("worktree "):
            if current is not None:
                entries.append(current)
            wt_path = line[len("worktree ") :].strip()
            current = {
                "path": _normalize_path(wt_path),
                "head": None,
                "branch": None,
                "detached": False,
                "bare": False,
                "locked": False,
                "locked_reason": None,
                "prunable": False,
                "prunable_reason": None,
            }
        elif current is not None:
            if line.startswith("HEAD "):
                current["head"] = line[len("HEAD ") :].strip()
            elif line.startswith("branch "):
                ref = line[len("branch ") :].strip()
                current["branch"] = ref.replace("refs/heads/", "", 1)
            elif line == "detached":
                current["detached"] = True
            elif line == "bare":
                current["bare"] = True
            elif line == "locked" or line.startswith("locked "):
                current["locked"] = True
                current["locked_reason"] = line[len("locked") :].strip() or "locked"
            elif line == "prunable" or line.startswith("prunable "):
                current["prunable"] = True
                current["prunable_reason"] = line[len("prunable") :].strip() or "gitdir file points to non-existent location"

    if current is not None:
        entries.append(current)
    return entries


def _default_worktree_porcelain() -> str:
    return (
        "worktree /Users/rig128gb/Developer/rig-repo\n"
        "HEAD 0123456789abcdef0123456789abcdef01234567\n"
        "branch refs/heads/main\n\n"
        "worktree /Users/rig128gb/Developer/rig-repo-wt-v26\n"
        "HEAD abcdef0123456789abcdef0123456789abcdef01\n"
        "branch refs/heads/feat/v26-healer\n"
    )


def layer_07_orphan_worktree_detector(payload: dict, state: Any = None) -> Tuple[dict, List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    porcelain = str(payload.get("porcelain_output") if "porcelain_output" in payload else _default_worktree_porcelain())
    verify_paths_on_disk = bool(payload.get("verify_paths_on_disk", False))
    dirty_zones = [_normalize_path(z) for z in (payload.get("dirty_zones") or []) if str(z).strip()]

    worktrees = _parse_worktree_porcelain(porcelain)
    prunable_worktrees: List[Dict[str, Any]] = []
    orphan_detached_worktrees: List[Dict[str, Any]] = []
    locked_worktrees: List[Dict[str, Any]] = []
    dirty_zone_conflicts: List[Dict[str, str]] = []

    branch_owners: Dict[str, List[str]] = {}

    for idx, wt in enumerate(worktrees):
        wt_path = wt["path"]
        is_primary = idx == 0

        if verify_paths_on_disk and wt_path and not Path(wt_path).exists():
            wt["missing_on_disk"] = True
            if not wt["prunable"]:
                wt["prunable"] = True
                wt["prunable_reason"] = "worktree path missing on disk"
        else:
            wt["missing_on_disk"] = False

        if wt["prunable"]:
            prunable_worktrees.append(wt)
        if wt["detached"] and not is_primary:
            orphan_detached_worktrees.append(wt)
        if wt["locked"]:
            locked_worktrees.append(wt)
        if wt["branch"]:
            branch_owners.setdefault(wt["branch"], []).append(wt_path)

        for dz in dirty_zones:
            if _paths_overlap(wt_path, dz):
                dirty_zone_conflicts.append({"worktree_path": wt_path, "dirty_zone": dz})

    branch_collisions = [
        {"branch": br, "paths": paths}
        for br, paths in sorted(branch_owners.items())
        if len(paths) > 1
    ]

    orphan_count = len(prunable_worktrees) + len(orphan_detached_worktrees)
    clean = orphan_count == 0 and len(branch_collisions) == 0 and len(dirty_zone_conflicts) == 0

    suggested_commands: List[str] = []
    if prunable_worktrees:
        suggested_commands.append("git worktree prune --dry-run")
    for wt in orphan_detached_worktrees:
        suggested_commands.append(f"git worktree list --porcelain  # inspect detached {wt['path']}")

    invariants = [
        "worktree detection is strictly read_only=True and mutated_git=False by default",
        "detects prunable/missing worktrees, detached secondary orphans, locked trees, branch collisions, and dirty-zone overlaps",
        "never deletes or prunes worktrees automatically",
    ]
    return (
        {
            "read_only": True,
            "mutated_git": False,
            "worktree_count": len(worktrees),
            "clean": clean,
            "orphan_count": orphan_count,
            "prunable_count": len(prunable_worktrees),
            "detached_orphan_count": len(orphan_detached_worktrees),
            "locked_count": len(locked_worktrees),
            "branch_collision_count": len(branch_collisions),
            "dirty_zone_conflict_count": len(dirty_zone_conflicts),
            "worktrees": worktrees,
            "prunable_worktrees": prunable_worktrees,
            "orphan_detached_worktrees": orphan_detached_worktrees,
            "locked_worktrees": locked_worktrees,
            "branch_collisions": branch_collisions,
            "dirty_zone_conflicts": dirty_zone_conflicts,
            "suggested_commands": suggested_commands,
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L08: Regression Rollback Engine
# ---------------------------------------------------------------------------


def _normalize_baseline(raw: Any, label: str) -> Dict[str, bool]:
    out: Dict[str, bool] = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            if isinstance(v, bool):
                out[str(k)] = v
            elif isinstance(v, str):
                out[str(k)] = v.strip().upper() in ("PASS", "OK", "TRUE", "1")
            elif isinstance(v, dict):
                out[str(k)] = bool(v.get("ok", v.get("passed", False)))
            else:
                raise ValueError(f"{label}[{k!r}] has unsupported baseline value type")
        return out
    if isinstance(raw, list):
        for idx, item in enumerate(raw):
            if not isinstance(item, dict) or not item.get("id"):
                raise ValueError(f"{label}[{idx}] must be a dict with 'id'")
            out[str(item["id"])] = bool(item.get("ok", item.get("passed", False)))
        return out
    raise ValueError(f"{label} must be a dict or list of check dicts")


def layer_08_regression_rollback_engine(payload: dict, state: Any = None) -> Tuple[dict, List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    pre_raw = payload.get("pre_baseline")
    post_raw = payload.get("post_baseline")
    if pre_raw is None and post_raw is None:
        pre_raw = {"test_l01": True, "test_l02": True, "test_l03": True, "test_l04": True}
        post_raw = {"test_l01": True, "test_l02": True, "test_l03": True, "test_l04": True}
    elif pre_raw is None or post_raw is None:
        raise ValueError("both pre_baseline and post_baseline are required when one is provided")

    pre = _normalize_baseline(pre_raw, "pre_baseline")
    post = _normalize_baseline(post_raw, "post_baseline")
    rollback_anchor = str(payload.get("rollback_anchor") or "HEAD~1")
    changed_files = [str(p) for p in (payload.get("changed_files") or [])]
    strict_new_failures = bool(payload.get("strict_new_failures", True))

    regressions: List[Dict[str, Any]] = []
    fixes: List[str] = []
    still_failing: List[str] = []
    new_failures: List[str] = []

    for check_id, pre_ok in sorted(pre.items()):
        if check_id not in post:
            if pre_ok:
                regressions.append({"check_id": check_id, "reason": "previously_passing_check_missing_from_post"})
        else:
            post_ok = post[check_id]
            if pre_ok and not post_ok:
                regressions.append({"check_id": check_id, "reason": "pass_to_fail_regression"})
            elif not pre_ok and post_ok:
                fixes.append(check_id)
            elif not pre_ok and not post_ok:
                still_failing.append(check_id)

    for check_id, post_ok in sorted(post.items()):
        if check_id not in pre and not post_ok:
            new_failures.append(check_id)

    trigger_rollback = len(regressions) > 0 or (strict_new_failures and len(new_failures) > 0)

    if trigger_rollback:
        verdict = "ROLLBACK_REQUIRED"
        rollback_plan = {
            "triggered": True,
            "auto_execute": False,
            "anchor": rollback_anchor,
            "changed_files": changed_files,
            "regressed_checks": [r["check_id"] for r in regressions] + new_failures,
            "steps": [
                f"Capture failing test logs and diff against anchor {rollback_anchor}",
                f"Stage revert/checkout of {len(changed_files) or 'modified'} target path(s) to {rollback_anchor} (dry-run)",
                f"Re-run regressed check suite ({len(regressions) + len(new_failures)} checks) to confirm green recovery",
            ],
            "draft_commands": [
                f"git diff --stat {rollback_anchor}",
                f"git checkout --dry-run {rollback_anchor}" if not changed_files else f"git checkout {rollback_anchor} -- " + " ".join(changed_files),
            ],
        }
    elif still_failing:
        verdict = "HOLD_PREEXISTING_FAILURES"
        rollback_plan = {"triggered": False, "auto_execute": False, "anchor": rollback_anchor, "steps": []}
    else:
        verdict = "CLEAN_KEEP_FORWARD"
        rollback_plan = {"triggered": False, "auto_execute": False, "anchor": rollback_anchor, "steps": []}

    invariants = [
        "any previously passing check that fails or disappears in post_baseline triggers ROLLBACK_REQUIRED",
        "rollback plan preserves anchor reference and stages dry-run recovery commands (auto_execute=False)",
        "zero regressions with all post checks green yields CLEAN_KEEP_FORWARD",
    ]
    return (
        {
            "verdict": verdict,
            "rollback_triggered": trigger_rollback,
            "pre_count": len(pre),
            "post_count": len(post),
            "regression_count": len(regressions),
            "new_failure_count": len(new_failures),
            "still_failing_count": len(still_failing),
            "fix_count": len(fixes),
            "regressions": regressions,
            "new_failures": new_failures,
            "still_failing": still_failing,
            "fixes": fixes,
            "rollback_plan": rollback_plan,
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L09: Isolated Chaos Injector
# ---------------------------------------------------------------------------


def _run_drill_429() -> Dict[str, Any]:
    t0 = time.perf_counter()
    l1, _ = layer_01_rigrescue_signature_classifier(
        {"log_text": "HTTP 429 Too Many Requests: retry-after=5 from gateway"}
    )
    cls = l1["classifications"][0]
    l2, _ = layer_02_decoupled_circuit_breaker(
        {
            "failure_threshold": 2,
            "cooldown_sec": 15.0,
            "events": [
                {"domain": "external_rpc", "target": "external_rpc:gateway", "outcome": "failure", "ts_epoch": 100.0, "error": "429"},
                {"domain": "external_rpc", "target": "external_rpc:gateway", "outcome": "failure", "ts_epoch": 101.0, "error": "429"},
                {"domain": "local_core", "target": "local_core:sqlite_wal", "outcome": "success", "ts_epoch": 102.0},
            ],
        }
    )
    l3, _ = layer_03_decorrelated_jitter_backoff(
        {"seed": 429, "base_delay_sec": 1.0, "max_delay_sec": 10.0, "retry_budget_sec": 20.0, "max_attempts": 4, "failure_class": cls["failure_class"]}
    )
    ok = (
        cls["failure_class"] == "HTTP_429_RATE_LIMIT"
        and cls["retryable"] is True
        and l2["breakers"]["external_rpc:gateway"]["state"] == "OPEN"
        and l2["local_core_healthy"] is True
        and l3["should_retry"] is True
        and l3["total_scheduled_sec"] <= 20.0
    )
    return {
        "drill": "simulated_429",
        "ok": ok,
        "isolated": True,
        "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        "observed": {
            "failure_class": cls["failure_class"],
            "external_breaker": l2["breakers"]["external_rpc:gateway"]["state"],
            "local_core_healthy": l2["local_core_healthy"],
            "scheduled_retries": l3["attempts_scheduled"],
        },
    }


def _run_drill_sqlite_contention() -> Dict[str, Any]:
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="jb_v26_chaos_sql_") as tmpdir:
        db_path = Path(tmpdir) / "chaos_wal.db"
        c1 = sqlite3.connect(str(db_path), timeout=0.05, isolation_level=None)
        c2 = sqlite3.connect(str(db_path), timeout=0.05, isolation_level=None)
        locked_observed = False
        recovered_write = False
        try:
            c1.execute("PRAGMA journal_mode=WAL;")
            c1.execute("CREATE TABLE working_memory (id INTEGER PRIMARY KEY, val TEXT);")
            c1.execute("CREATE TABLE task_checkpoints (id INTEGER PRIMARY KEY);")
            c1.execute("CREATE TABLE heartbeats (id INTEGER PRIMARY KEY);")
            c1.execute("CREATE TABLE circuit_breakers (id INTEGER PRIMARY KEY);")
            c1.execute("CREATE TABLE dead_letter_queue (id INTEGER PRIMARY KEY);")

            c1.execute("BEGIN IMMEDIATE;")
            c1.execute("INSERT INTO working_memory (val) VALUES ('holder');")
            try:
                c2.execute("BEGIN IMMEDIATE;")
            except sqlite3.OperationalError as exc:
                locked_observed = "locked" in str(exc).lower()
            c1.execute("COMMIT;")

            c2.execute("PRAGMA busy_timeout=2000;")
            c2.execute("INSERT INTO working_memory (val) VALUES ('recovered');")
            recovered_write = True
        finally:
            c1.close()
            c2.close()

        l1, _ = layer_01_rigrescue_signature_classifier(
            {"log_text": "sqlite3.OperationalError: database is locked"}
        )
        l5, _ = layer_05_sqlite_wal_health_guard(
            {"db_path": str(db_path), "execute_passive_checkpoint": True}
        )
    ok = (
        locked_observed
        and recovered_write
        and l1["classifications"][0]["failure_class"] == "SQLITE_LOCKED"
        and l5["healthy"] is True
        and l5["quick_check_ok"] is True
        and l5["blocking_readers"] is False
    )
    return {
        "drill": "simulated_sqlite_contention",
        "ok": ok,
        "isolated": True,
        "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        "observed": {
            "locked_observed": locked_observed,
            "recovered_write": recovered_write,
            "wal_healthy": l5["healthy"],
            "quick_check_ok": l5["quick_check_ok"],
        },
    }


def _run_drill_stale_lock() -> Dict[str, Any]:
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="jb_v26_chaos_lock_") as tmpdir:
        stale_lock = Path(tmpdir) / "worker.stale.lock"
        stale_lock.write_text(json.dumps({"pid": 999999, "expires_epoch": 100.0}), encoding="utf-8")
        l1, _ = layer_01_rigrescue_signature_classifier(
            {"log_text": "STALE_LEASE: lock holder dead on worker.stale.lock"}
        )
        l4, _ = layer_04_dlq_poison_pill_triage(
            {
                "max_retries": 3,
                "dlq_items": [
                    {"id": 10, "item_id": "LEASE-10", "error": "stale_lease expired", "retry_count": 1, "payload": {"lock": str(stale_lock)}},
                    {"id": 11, "item_id": "LEASE-11", "error": "stale_lease expired", "retry_count": 3, "payload": {"lock": str(stale_lock)}},
                ],
            }
        )
    ok = (
        l1["classifications"][0]["failure_class"] == "STALE_LEASE"
        and l4["retryable_count"] == 1
        and l4["poison_pill_count"] == 1
    )
    return {
        "drill": "simulated_stale_lock",
        "ok": ok,
        "isolated": True,
        "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        "observed": {
            "failure_class": l1["classifications"][0]["failure_class"],
            "retryable_count": l4["retryable_count"],
            "poison_pill_count": l4["poison_pill_count"],
        },
    }


def _run_drill_rpc_timeout() -> Dict[str, Any]:
    t0 = time.perf_counter()
    l2, _ = layer_02_decoupled_circuit_breaker(
        {
            "failure_threshold": 2,
            "cooldown_sec": 30.0,
            "events": [
                {"domain": "external_rpc", "target": "external_rpc:owen", "outcome": "failure", "ts_epoch": 500.0, "error": "ReadTimeout"},
                {"domain": "external_rpc", "target": "external_rpc:owen", "outcome": "failure", "ts_epoch": 501.0, "error": "ReadTimeout"},
                {"domain": "external_rpc", "target": "external_rpc:owen", "outcome": "probe", "ts_epoch": 510.0},
                {"domain": "local_core", "target": "local_core:sqlite_wal", "outcome": "success", "ts_epoch": 511.0},
                {"domain": "external_rpc", "target": "external_rpc:owen", "outcome": "success", "ts_epoch": 535.0},
            ],
        }
    )
    states_seq = [(t["from_state"], t["to_state"]) for t in l2["transitions"] if t["domain"] == "external_rpc"]
    ok = (
        l2["local_core_healthy"] is True
        and l2["local_core_trip_count"] == 0
        and l2["short_circuited_count"] == 1
        and l2["breakers"]["external_rpc:owen"]["state"] == "CLOSED"
        and ("CLOSED", "OPEN") in states_seq
        and ("HALF_OPEN", "CLOSED") in states_seq
    )
    return {
        "drill": "simulated_rpc_timeout",
        "ok": ok,
        "isolated": True,
        "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        "observed": {
            "final_external_state": l2["breakers"]["external_rpc:owen"]["state"],
            "short_circuited_count": l2["short_circuited_count"],
            "local_core_healthy": l2["local_core_healthy"],
        },
    }


_CHAOS_DRILLS: Dict[str, Callable[[], Dict[str, Any]]] = {
    "simulated_429": _run_drill_429,
    "simulated_sqlite_contention": _run_drill_sqlite_contention,
    "simulated_stale_lock": _run_drill_stale_lock,
    "simulated_rpc_timeout": _run_drill_rpc_timeout,
}


def layer_09_isolated_chaos_injector(payload: dict, state: Any = None) -> Tuple[dict, List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    if "drills" in payload:
        drills_raw = payload["drills"]
        if not isinstance(drills_raw, list) or not drills_raw:
            raise ValueError("drills must be a non-empty list")
        drill_names = [str(d) for d in drills_raw]
    else:
        drill_names = list(_CHAOS_DRILLS.keys())

    for dname in drill_names:
        if dname not in _CHAOS_DRILLS:
            raise ValueError(f"unknown chaos drill {dname!r}; expected subset of {sorted(_CHAOS_DRILLS.keys())}")

    drill_results: List[Dict[str, Any]] = []
    for dname in drill_names:
        drill_results.append(_CHAOS_DRILLS[dname]())

    passed = sum(1 for r in drill_results if r["ok"])
    total = len(drill_results)

    invariants = [
        "all chaos fault simulations execute inside isolated memory or TemporaryDirectory sandboxes",
        "external RPC timeouts and 429s never degrade local_core availability",
        "SQLite lock contention recovers cleanly with PRAGMA quick_check == ['ok']",
    ]
    return (
        {
            "isolation_verified": True,
            "live_services_mutated": False,
            "drills_total": total,
            "drills_passed": passed,
            "all_drills_passed": passed == total,
            "drill_pass_ratio": round(passed / total, 4) if total else 0.0,
            "drill_results": drill_results,
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L10: Recovery SLO Scoreboard
# ---------------------------------------------------------------------------


def layer_10_recovery_slo_scoreboard(payload: dict, state: Any = None) -> Tuple[dict, List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    slo_mttr_target_sec = float(payload.get("slo_mttr_target_sec", 30.0))
    slo_min_score = float(payload.get("slo_min_score", 80.0))
    if slo_mttr_target_sec <= 0.0:
        raise ValueError("slo_mttr_target_sec must be > 0")

    # Pull accumulated pipeline results when invoked from run_all_layers()
    l02 = payload.get("L02") if isinstance(payload.get("L02"), dict) else {}
    l04 = payload.get("L04") if isinstance(payload.get("L04"), dict) else {}
    l05 = payload.get("L05") if isinstance(payload.get("L05"), dict) else {}
    l08 = payload.get("L08") if isinstance(payload.get("L08"), dict) else {}
    l09 = payload.get("L09") if isinstance(payload.get("L09"), dict) else {}

    # 1. MTTR
    if "incidents" in payload:
        incidents = payload["incidents"]
        if not isinstance(incidents, list):
            raise ValueError("incidents must be a list")
        recovery_times: List[float] = []
        unresolved = 0
        for idx, inc in enumerate(incidents):
            if not isinstance(inc, dict):
                raise ValueError(f"incidents[{idx}] must be a dict")
            if inc.get("resolved", True):
                det = float(inc.get("detected_epoch", 0.0))
                rec = float(inc.get("recovered_epoch", det))
                recovery_times.append(max(0.0, rec - det))
            else:
                unresolved += 1
        mttr_sec = round(sum(recovery_times) / len(recovery_times), 3) if recovery_times else (999.0 if unresolved else 0.0)
    elif "mttr_sec" in payload:
        mttr_sec = float(payload["mttr_sec"])
        unresolved = int(payload.get("unresolved_incidents", 0))
    elif l09.get("drill_results"):
        # Derive simulated recovery latency from chaos drills (bounded sub-second / low-second)
        mttr_sec = round(
            sum(max(0.01, float(d.get("duration_ms", 1.0)) / 1000.0) for d in l09["drill_results"])
            / len(l09["drill_results"]),
            4,
        )
        unresolved = 0
    else:
        mttr_sec = 2.5
        unresolved = 0

    # 2. Circuit breaker trip rate & local isolation
    if "circuit_breaker_trip_rate" in payload:
        trip_rate = max(0.0, min(1.0, float(payload["circuit_breaker_trip_rate"])))
        local_core_healthy = bool(payload.get("local_core_healthy", True))
    elif l02:
        evals = max(1, int(l02.get("total_evaluations", 1)))
        trips = int(l02.get("external_rpc_trip_count", 0)) + int(l02.get("local_core_trip_count", 0))
        trip_rate = round(min(1.0, trips / evals), 4)
        local_core_healthy = bool(l02.get("local_core_healthy", True))
    else:
        trip_rate = 0.0
        local_core_healthy = True

    # 3. DLQ clearance ratio
    if "dlq_clearance_ratio" in payload:
        dlq_clearance_ratio = max(0.0, min(1.0, float(payload["dlq_clearance_ratio"])))
    elif l04:
        dlq_clearance_ratio = float(l04.get("clearance_ratio", 1.0))
    else:
        dlq_clearance_ratio = 1.0

    # 4. WAL health & rollback readiness
    wal_healthy = bool(payload.get("wal_healthy", l05.get("healthy", True)))
    unhandled_regression = bool(payload.get("unhandled_regression", False))
    if l08 and l08.get("verdict") == "ROLLBACK_REQUIRED":
        if not l08.get("rollback_plan", {}).get("triggered"):
            unhandled_regression = True

    # 5. Chaos drill pass ratio
    if "chaos_pass_ratio" in payload:
        chaos_pass_ratio = max(0.0, min(1.0, float(payload["chaos_pass_ratio"])))
    elif l09:
        chaos_pass_ratio = float(l09.get("drill_pass_ratio", 1.0))
    else:
        chaos_pass_ratio = 1.0

    # Weighted Resilience Score (0..100)
    # 25 pts MTTR, 20 pts Isolation + Trip Rate, 20 pts DLQ Clearance, 15 pts WAL/Rollback, 20 pts Chaos Drills
    if unresolved > 0:
        mttr_pts = max(0.0, 10.0 - 5.0 * unresolved)
    elif mttr_sec <= slo_mttr_target_sec:
        mttr_pts = 25.0
    else:
        ratio = slo_mttr_target_sec / max(mttr_sec, 0.001)
        mttr_pts = round(25.0 * min(1.0, ratio), 2)

    isolation_pts = (15.0 if local_core_healthy else 0.0) + round(5.0 * max(0.0, 1.0 - trip_rate), 2)
    dlq_pts = round(20.0 * dlq_clearance_ratio, 2)
    wal_pts = (10.0 if wal_healthy else 0.0) + (5.0 if not unhandled_regression else 0.0)
    chaos_pts = round(20.0 * chaos_pass_ratio, 2)

    resilience_score = round(max(0.0, min(100.0, mttr_pts + isolation_pts + dlq_pts + wal_pts + chaos_pts)), 2)

    if resilience_score >= 90.0:
        grade = "A"
    elif resilience_score >= 80.0:
        grade = "B"
    elif resilience_score >= 70.0:
        grade = "C"
    elif resilience_score >= 60.0:
        grade = "D"
    else:
        grade = "F"

    slo_met = (
        resilience_score >= slo_min_score
        and local_core_healthy
        and wal_healthy
        and not unhandled_regression
        and unresolved == 0
    )

    invariants = [
        "resilience_score is strictly bounded in [0.0, 100.0] and reflects real MTTR, DLQ, WAL, and chaos metrics",
        "slo_met requires resilience_score >= slo_min_score, local_core_healthy=True, wal_healthy=True, and zero unresolved incidents",
        "external_rpc trips alone do not fail local_core_healthy when domain isolation holds",
    ]
    return (
        {
            "resilience_score": resilience_score,
            "slo_grade": grade,
            "slo_met": slo_met,
            "slo_min_score": slo_min_score,
            "slo_mttr_target_sec": slo_mttr_target_sec,
            "mttr_sec": mttr_sec,
            "unresolved_incidents": unresolved,
            "circuit_breaker_trip_rate": trip_rate,
            "local_core_healthy": local_core_healthy,
            "dlq_clearance_ratio": dlq_clearance_ratio,
            "wal_healthy": wal_healthy,
            "chaos_pass_ratio": chaos_pass_ratio,
            "score_breakdown": {
                "mttr_pts": mttr_pts,
                "isolation_pts": isolation_pts,
                "dlq_pts": dlq_pts,
                "wal_pts": wal_pts,
                "chaos_pts": chaos_pts,
            },
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# Uniform Layer Registry & Entrypoints
# ---------------------------------------------------------------------------

LAYER_SPECS: List[Dict[str, Any]] = [
    {
        "id": "v26.L01",
        "layer_num": 1,
        "name": "rigrescue_signature_classifier",
        "summary": "Deterministically classifies logs/stderr into canonical RIG failure classes with draft-only remediation playbooks.",
        "handler": layer_01_rigrescue_signature_classifier,
    },
    {
        "id": "v26.L02",
        "layer_num": 2,
        "name": "decoupled_circuit_breaker",
        "summary": "CLOSED -> OPEN -> HALF_OPEN -> CLOSED state machine separating local core probes from external RPC dependencies.",
        "handler": layer_02_decoupled_circuit_breaker,
    },
    {
        "id": "v26.L03",
        "layer_num": 3,
        "name": "decorrelated_jitter_backoff",
        "summary": "Computes deterministic seeded decorrelated-jitter exponential backoff schedules bounded by max cap and retry budget.",
        "handler": layer_03_decorrelated_jitter_backoff,
    },
    {
        "id": "v26.L04",
        "layer_num": 4,
        "name": "dlq_poison_pill_triage",
        "summary": "Separates retryable transient DLQ failures from permanent poison pills and builds safe replay plans.",
        "handler": layer_04_dlq_poison_pill_triage,
    },
    {
        "id": "v26.L05",
        "layer_num": 5,
        "name": "sqlite_wal_health_guard",
        "summary": "Checks WAL size, PRAGMA quick_check, schema completeness, and passive checkpoint need without blocking readers.",
        "handler": layer_05_sqlite_wal_health_guard,
    },
    {
        "id": "v26.L06",
        "layer_num": 6,
        "name": "mcp_watchdog_planner",
        "summary": "Validates MCP server syntax/process state and builds loop-guarded dry-run restart plans.",
        "handler": layer_06_mcp_watchdog_planner,
    },
    {
        "id": "v26.L07",
        "layer_num": 7,
        "name": "orphan_worktree_detector",
        "summary": "Parses git worktree list --porcelain output to flag prunable/orphan worktrees and branch conflicts read-only.",
        "handler": layer_07_orphan_worktree_detector,
    },
    {
        "id": "v26.L08",
        "layer_num": 8,
        "name": "regression_rollback_engine",
        "summary": "Compares pre/post test baselines and triggers a deterministic rollback plan when any passing check regresses.",
        "handler": layer_08_regression_rollback_engine,
    },
    {
        "id": "v26.L09",
        "layer_num": 9,
        "name": "isolated_chaos_injector",
        "summary": "Runs isolated in-memory/temp-dir fault simulations and verifies autonomic recovery invariants.",
        "handler": layer_09_isolated_chaos_injector,
    },
    {
        "id": "v26.L10",
        "layer_num": 10,
        "name": "recovery_slo_scoreboard",
        "summary": "Computes MTTR, circuit-breaker trip rate, DLQ clearance ratio, and overall resilience score (0-100).",
        "handler": layer_10_recovery_slo_scoreboard,
    },
]

_LAYER_BY_NUM: Dict[int, Dict[str, Any]] = {int(s["layer_num"]): s for s in LAYER_SPECS}


def run_layer(layer_num: int, payload: dict, state: Any = None) -> dict:
    """Execute a single v26 layer (`1..10`) and return the uniform result envelope."""
    t0 = time.perf_counter()
    if isinstance(layer_num, bool) or not isinstance(layer_num, int) or layer_num not in _LAYER_BY_NUM:
        lid = (
            f"{VERSION}.L{int(layer_num):02d}"
            if isinstance(layer_num, int) and not isinstance(layer_num, bool)
            else f"{VERSION}.L??"
        )
        return {
            "ok": False,
            "version": VERSION,
            "layer": lid,
            "name": "unknown",
            "error": f"invalid layer_num {layer_num!r}; expected integer 1..10",
            "invariants_checked": [],
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }

    spec = _LAYER_BY_NUM[layer_num]
    handler: Callable[[dict, Any], Tuple[dict, List[str]]] = spec["handler"]

    if payload is not None and not isinstance(payload, dict):
        return {
            "ok": False,
            "version": VERSION,
            "layer": spec["id"],
            "name": spec["name"],
            "error": f"payload must be a dict, got {type(payload).__name__}",
            "invariants_checked": [],
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }

    safe_payload = dict(payload or {})
    try:
        result_dict, invariants = handler(safe_payload, state)
        return {
            "ok": True,
            "version": VERSION,
            "layer": spec["id"],
            "name": spec["name"],
            "result": result_dict,
            "invariants_checked": invariants,
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }
    except Exception as exc:
        return {
            "ok": False,
            "version": VERSION,
            "layer": spec["id"],
            "name": spec["name"],
            "error": str(exc),
            "invariants_checked": [],
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }


def run_all_layers(payload: dict | None = None, state: Any = None) -> dict:
    """Run L01 through L10 sequentially, passing accumulated context forward."""
    if payload is not None and not isinstance(payload, dict):
        return {
            "ok": False,
            "version": VERSION,
            "title": TITLE,
            "layers_passed": 0,
            "layers_total": len(LAYER_SPECS),
            "error": f"payload must be a dict or None, got {type(payload).__name__}",
            "results": [],
        }

    accumulated: Dict[str, Any] = dict(payload or {})
    results: List[Dict[str, Any]] = []
    passed_count = 0

    for spec in LAYER_SPECS:
        lnum = int(spec["layer_num"])
        layer_override = accumulated.get(f"L{lnum:02d}_input")
        call_payload = dict(accumulated)
        if isinstance(layer_override, dict):
            call_payload.update(layer_override)

        res = run_layer(lnum, call_payload, state=state)
        results.append(res)
        if res.get("ok"):
            passed_count += 1
            accumulated[f"L{lnum:02d}"] = res["result"]

    return {
        "ok": passed_count == len(LAYER_SPECS),
        "version": VERSION,
        "title": TITLE,
        "layers_passed": passed_count,
        "layers_total": len(LAYER_SPECS),
        "results": results,
    }


def self_test(state: Any = None) -> dict:
    """Exercise all 10 layers plus negative and edge cases, returning uniform summary."""
    full_run = run_all_layers({}, state=state)
    pos_by_num = {idx + 1: r for idx, r in enumerate(full_run["results"])}

    # L01 negative: unknown/empty logs & permanent 402/syntax classes marked non-retryable
    neg_l01 = run_layer(
        1,
        {
            "logs": [
                "HTTP 402 Payment Required: billing credit balance zero",
                "SyntaxError: invalid syntax on line 42",
                "unrecognized benign informational line",
            ]
        },
        state=state,
    )["result"]
    l01_neg_ok = (
        neg_l01["classifications"][0]["failure_class"] == "HTTP_402_BILLING"
        and neg_l01["classifications"][0]["retryable"] is False
        and neg_l01["classifications"][1]["failure_class"] == "SYNTAX_OR_IMPORT"
        and neg_l01["classifications"][1]["retryable"] is False
        and neg_l01["classifications"][2]["failure_class"] == "UNKNOWN_FAILURE"
    )

    # L02 negative: invalid domain rejected + HALF_OPEN failure trips back to OPEN while local_core stays CLOSED
    bad_dom = run_layer(2, {"events": [{"domain": "bogus_domain", "outcome": "failure"}]}, state=state)
    half_open_fail = run_layer(
        2,
        {
            "failure_threshold": 1,
            "cooldown_sec": 10.0,
            "events": [
                {"domain": "external_rpc", "target": "external_rpc:llm", "outcome": "failure", "ts_epoch": 100.0},
                {"domain": "external_rpc", "target": "external_rpc:llm", "outcome": "failure", "ts_epoch": 115.0},
                {"domain": "local_core", "target": "local_core:sqlite_wal", "outcome": "success", "ts_epoch": 116.0},
            ],
        },
        state=state,
    )["result"]
    l02_neg_ok = (
        bad_dom["ok"] is False
        and half_open_fail["breakers"]["external_rpc:llm"]["state"] == "OPEN"
        and half_open_fail["breakers"]["external_rpc:llm"]["trip_count"] == 2
        and half_open_fail["local_core_healthy"] is True
    )

    # L03 negative: non-retryable 410 emits empty schedule; invalid bounds rejected with ok=False
    non_ret = run_layer(3, {"failure_class": "HTTP_410_MODEL_EOL"}, state=state)["result"]
    bad_bounds = run_layer(3, {"base_delay_sec": 20.0, "max_delay_sec": 5.0}, state=state)
    l03_neg_ok = non_ret["should_retry"] is False and non_ret["attempts_scheduled"] == 0 and bad_bounds["ok"] is False

    # L04 negative: corrupt/missing-ID + permanent 410 + exhausted retries all become POISON_PILL
    neg_l04 = run_layer(
        4,
        {
            "max_retries": 2,
            "dlq_items": [
                {"item_id": "", "error": "timeout", "retry_count": 0, "payload": {}},
                {"item_id": "X-2", "error": "410 model deprecated", "retry_count": 0, "payload": {"m": 1}},
                {"item_id": "X-3", "error": "timeout", "retry_count": 2, "payload": {"m": 2}},
            ],
        },
        state=state,
    )["result"]
    l04_neg_ok = neg_l04["poison_pill_count"] == 3 and neg_l04["retryable_count"] == 0

    # L05 negative: missing db_path and missing required table detected honestly
    missing_db = run_layer(5, {"db_path": "/tmp/nonexistent_jb_v26_999999.db"}, state=state)["result"]
    with tempfile.TemporaryDirectory(prefix="jb_v26_st_l05_") as tmpdir:
        partial_db = Path(tmpdir) / "partial.db"
        conn = sqlite3.connect(str(partial_db), isolation_level=None)
        try:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("CREATE TABLE working_memory (id INTEGER PRIMARY KEY);")
        finally:
            conn.close()
        partial_res = run_layer(
            5,
            {"db_path": str(partial_db), "required_tables": ["working_memory", "missing_table"]},
            state=state,
        )["result"]
    l05_neg_ok = (
        missing_db["healthy"] is False
        and missing_db["db_exists"] is False
        and partial_res["healthy"] is False
        and partial_res["missing_tables"] == ["missing_table"]
    )

    # L06 negative: syntax error and restart loop ceiling block restart plans
    neg_l06 = run_layer(
        6,
        {
            "max_restarts_in_window": 3,
            "servers": [
                {"name": "broken-ast-mcp", "source_code": "def broken(:\n  pass", "pid_alive": False},
                {"name": "looping-mcp", "source_code": "x = 1", "pid_alive": False, "restarts_in_window": 3},
                {"name": "missing-mcp", "script_path": "/tmp/does_not_exist_mcp_999.py", "pid_alive": False},
            ],
        },
        state=state,
    )["result"]
    l06_decisions = {r["name"]: r["decision"] for r in neg_l06["server_reports"]}
    l06_neg_ok = (
        l06_decisions["broken-ast-mcp"] == "BLOCKED_SYNTAX_ERROR"
        and l06_decisions["looping-mcp"] == "CIRCUIT_OPEN_LOOP_GUARD"
        and l06_decisions["missing-mcp"] == "BLOCKED_MISSING_ENTRYPOINT"
        and neg_l06["restart_planned_count"] == 0
    )

    # L07 negative: prunable + detached orphan + branch collision + dirty-zone conflict detected read-only
    porcelain_bad = (
        "worktree /repo/main\nHEAD 1111111\nbranch refs/heads/main\n\n"
        "worktree /repo/wt-orphan\nHEAD 2222222\ndetached\nprunable gitdir file points to non-existent location\n\n"
        "worktree /repo/wt-dup\nHEAD 3333333\nbranch refs/heads/main\nlocked manual lock\n"
    )
    neg_l07 = run_layer(
        7,
        {"porcelain_output": porcelain_bad, "dirty_zones": ["/repo/wt-dup/src"]},
        state=state,
    )["result"]
    l07_neg_ok = (
        neg_l07["clean"] is False
        and neg_l07["read_only"] is True
        and neg_l07["mutated_git"] is False
        and neg_l07["prunable_count"] == 1
        and neg_l07["detached_orphan_count"] == 1
        and neg_l07["locked_count"] == 1
        and neg_l07["branch_collision_count"] == 1
        and neg_l07["dirty_zone_conflict_count"] == 1
    )

    # L08 negative: pass->fail regression triggers ROLLBACK_REQUIRED with anchor
    neg_l08 = run_layer(
        8,
        {
            "pre_baseline": {"unit_a": True, "unit_b": True},
            "post_baseline": {"unit_a": True, "unit_b": False},
            "rollback_anchor": "abc1234",
            "changed_files": ["engine.py"],
        },
        state=state,
    )["result"]
    l08_neg_ok = (
        neg_l08["verdict"] == "ROLLBACK_REQUIRED"
        and neg_l08["rollback_triggered"] is True
        and neg_l08["regression_count"] == 1
        and neg_l08["rollback_plan"]["anchor"] == "abc1234"
    )

    # L09 negative: unknown chaos drill rejected with ok=False
    neg_l09 = run_layer(9, {"drills": ["nonexistent_drill"]}, state=state)
    l09_neg_ok = neg_l09["ok"] is False

    # L10 negative: poisoned local_core, unhealthy WAL, and unresolved incidents fail SLO cleanly
    neg_l10 = run_layer(
        10,
        {
            "incidents": [{"id": "inc-1", "detected_epoch": 100.0, "resolved": False}],
            "local_core_healthy": False,
            "wal_healthy": False,
            "dlq_clearance_ratio": 0.25,
            "chaos_pass_ratio": 0.5,
        },
        state=state,
    )["result"]
    l10_neg_ok = neg_l10["slo_met"] is False and neg_l10["resilience_score"] < 50.0 and neg_l10["slo_grade"] == "F"

    # Also test invalid run_layer inputs return ok=False cleanly
    bad_layer_num = run_layer(99, {})["ok"] is False
    bad_payload = run_layer(1, "not_a_dict")["ok"] is False  # type: ignore[arg-type]

    neg_verdicts = {
        1: (l01_neg_ok and bad_payload, "permanent_402_and_syntax_non_retryable_plus_invalid_payload"),
        2: (l02_neg_ok, "invalid_domain_and_half_open_retrip_isolated_from_local_core"),
        3: (l03_neg_ok, "non_retryable_eol_and_invalid_bounds_rejected"),
        4: (l04_neg_ok, "corrupt_permanent_and_exhausted_dlq_quarantined_as_poison_pills"),
        5: (l05_neg_ok, "missing_db_and_missing_schema_tables_flagged"),
        6: (l06_neg_ok, "syntax_error_missing_entrypoint_and_loop_guard_block_restarts"),
        7: (l07_neg_ok, "prunable_detached_locked_collisions_and_dirty_zones_flagged_readonly"),
        8: (l08_neg_ok, "pass_to_fail_regression_triggers_rollback_plan"),
        9: (l09_neg_ok, "unknown_chaos_drill_rejected_safely"),
        10: (l10_neg_ok and bad_layer_num, "degraded_slo_fails_cleanly_and_invalid_layer_num_handled"),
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
        checks.append(
            {
                "layer": spec["id"],
                "name": spec["name"],
                "ok": layer_ok,
                "positive_ok": bool(pos_res.get("ok")),
                "negative_ok": bool(neg_ok),
                "negative_case": neg_label,
                "invariants_checked": pos_res.get("invariants_checked", []),
                "duration_ms": pos_res.get("duration_ms", 0.0),
            }
        )

    return {
        "ok": passed_total == len(LAYER_SPECS),
        "version": VERSION,
        "passed": passed_total,
        "total": len(LAYER_SPECS),
        "checks": checks,
    }


if __name__ == "__main__":
    print(json.dumps(self_test(), indent=2, sort_keys=True))
