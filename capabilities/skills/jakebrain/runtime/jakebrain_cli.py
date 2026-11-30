#!/usr/bin/env python3
"""JakeBrain BAMA-Compliant Agent CLI (`jakebrain_cli.py`).

Exit codes:
  0 = ok
  1 = usage / argument validation error
  2 = runtime / service diagnostic failure
  3 = policy / Gate-D block
  4 = requested resource not found

Destructive or mutating healing verbs default to `--dry-run` unless `--yes` is passed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_RUNTIME_DIR = Path(__file__).resolve().parent
_SKILL_ROOT = _RUNTIME_DIR.parent
for _sys_dir in (str(_RUNTIME_DIR), str(_SKILL_ROOT)):
    if _sys_dir not in sys.path:
        sys.path.insert(0, _sys_dir)

from appliance.endpoint_client import JakeBrainClient, resolve_endpoint_cascade  # noqa: E402
from council_swarm import CouncilSwarm  # noqa: E402
from owen_bridge import VALID_CONTRACT_TYPES, GateDBlockError, OwenBridge  # noqa: E402
from self_healer import SelfHealer  # noqa: E402
from self_learner import REQUIRED_HEURISTIC_FIELDS, SelfLearner  # noqa: E402
from state_engine import JakeBrainState, REQUIRED_TABLES, utc_now_iso  # noqa: E402

EXIT_OK = 0
EXIT_USAGE = 1
EXIT_RUNTIME = 2
EXIT_POLICY = 3
EXIT_NOT_FOUND = 4

JAKE_GREET_BIN = "/Users/rig128gb/.rig/bin/jake-greet"
JAKE_LOAD_BIN = "/Users/rig128gb/.rig/bin/jake-load"
JAKE_SESSION_END_BIN = "/Users/rig128gb/.rig/bin/jake-session-end"

MIKE_MODEL_PATH = "/Users/rig128gb/.jake/MIKE_MODEL.md"
JAKE_DIRECTION_PATH = "/Users/rig128gb/.jake/JAKE_DIRECTION.md"
JAKE_SUBSTRATE_PATH = "/Users/rig128gb/.jake/JAKE_PAI_SUBSTRATE.md"
CAVEMAN_SKILL_PATH = "/Users/rig128gb/.aside/u/0/skill-library/caveman/SKILL.md"
DAEMON_PLIST_PATH = str(_RUNTIME_DIR / "com.jakebrain.daemon.plist")
LADDER_RUNNER_PATH = str(_RUNTIME_DIR.parent / "versions" / "ladder_runner.py")


class CLIUsageError(Exception):
    """Raised on invalid CLI arguments (exit code 1)."""


class CLINotFoundError(Exception):
    """Raised when a requested entity/checkpoint is absent (exit code 4)."""


class SilentArgumentParser(argparse.ArgumentParser):
    """ArgumentParser that raises CLIUsageError instead of printing to stderr & exiting 2."""

    def error(self, message: str) -> None:  # type: ignore[override]
        raise CLIUsageError(message)


def _file_meta(path_str: str) -> Dict[str, Any]:
    p = Path(path_str)
    if not p.exists():
        return {"path": path_str, "exists": False, "size_bytes": 0, "mtime_iso": None}
    st = p.stat()
    mtime_iso = (
        dt.datetime.fromtimestamp(st.st_mtime, tz=dt.timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )
    return {
        "path": path_str,
        "exists": True,
        "size_bytes": st.st_size,
        "mtime_iso": mtime_iso,
    }


def _run_json_cli(cmd: List[str], timeout: float = 8.0) -> Dict[str, Any]:
    if not Path(cmd[0]).is_file():
        return {"ok": False, "error": f"missing binary: {cmd[0]}"}
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
        if proc.returncode != 0:
            return {"ok": False, "returncode": proc.returncode, "error": (proc.stderr or proc.stdout).strip()}
        data = json.loads(proc.stdout)
        return {"ok": True, "data": data}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _emit(payload: Dict[str, Any], as_json: bool, text_renderer: Optional[Any] = None) -> None:
    if as_json or text_renderer is None:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(text_renderer(payload))


def _emit_error(code_str: str, message: str, as_json: bool) -> None:
    if as_json:
        print(json.dumps({"ok": False, "error": {"code": code_str, "message": message}}, ensure_ascii=False))
    else:
        print(f"jakebrain_cli error [{code_str}]: {message}", file=sys.stderr)


# ----------------------------------------------------------------------
# Command Implementations
# ----------------------------------------------------------------------
def cmd_boot(state: JakeBrainState, agent: str = "aside", query: str = "") -> Tuple[int, Dict[str, Any]]:
    greet_res = _run_json_cli([JAKE_GREET_BIN, "--agent", agent, "--json"])
    load_res = _run_json_cli([JAKE_LOAD_BIN, "--json"])

    substrate = {
        "mike_model": _file_meta(MIKE_MODEL_PATH),
        "jake_direction": _file_meta(JAKE_DIRECTION_PATH),
        "jake_pai_substrate": _file_meta(JAKE_SUBSTRATE_PATH),
        "caveman_skill": _file_meta(CAVEMAN_SKILL_PATH),
    }

    bridge = OwenBridge(state)
    owen_status = bridge.status()

    learner = SelfLearner(state)
    top_rules = learner.top_heuristics(query=query or "boot session capacity verification", limit=8)

    council = CouncilSwarm(state)
    council_seats = council.list_seats("council")
    roast_seats = council.list_seats("roast_room")

    state.refresh_procedural_skills_from_disk()
    active_checkpoints = state.list_checkpoints(active_only=True, limit=10)
    counts = state.counts_summary()

    load_data = load_res.get("data", {}) if load_res.get("ok") else {}
    capacity_verdict = str(load_data.get("capacity") or "unknown")
    pushback_required = capacity_verdict in ("high", "over")
    pushback_message = None
    if capacity_verdict == "over":
        pushback_message = (
            f"OVER HARD CAP (total_load={load_data.get('total_load')}, hard_cap={load_data.get('hard_pushback')}): "
            "Per JAKE_DIRECTION §5, cut, delegate, or finish an existing item before starting anything new."
        )
    elif capacity_verdict == "high":
        pushback_message = (
            f"HIGH LOAD (total_load={load_data.get('total_load')}, soft_cap={load_data.get('max_open_loops')}): "
            "Push back on new threads until open loops drop below soft cap."
        )

    state.update_heartbeat(
        service=f"jakebrain-session-{agent}",
        status="active",
        details={"capacity": capacity_verdict, "active_checkpoints": len(active_checkpoints)},
    )
    state.append_event(
        "session.boot",
        {"agent": agent, "capacity": capacity_verdict, "pushback_required": pushback_required},
        actor=agent,
    )

    packet = {
        "ok": True,
        "command": "boot",
        "booted_at": utc_now_iso(),
        "agent": agent,
        "greeter": greet_res.get("data") if greet_res.get("ok") else {"error": greet_res.get("error")},
        "capacity": {
            "verdict": capacity_verdict,
            "pushback_required": pushback_required,
            "pushback_message": pushback_message,
            "metrics": load_data,
        },
        "substrate": substrate,
        "caveman_mode_available": substrate["caveman_skill"]["exists"],
        "owen_bridge": {
            "ok": owen_status["ok"],
            "autark_rpc_live": owen_status["autark_rpc_live"],
            "checkpoint_seq": owen_status["checkpoint_seq"],
            "endpoint": owen_status["endpoint"],
            "token_mode_0600": owen_status["token_hygiene"]["mode_0600"],
        },
        "council_roster": {
            "council_seats": len(council_seats),
            "roast_room_seats": len(roast_seats),
            "total_seats": len(council_seats) + len(roast_seats),
            "ready": len(council_seats) == 18 and len(roast_seats) == 7,
        },
        "hydration": {
            "top_heuristics": top_rules,
            "active_checkpoints": active_checkpoints,
            "graveyard_count": counts["tier2_episodic"]["graveyard_ledger"],
            "memory_counts": counts,
        },
    }
    return EXIT_OK, packet


def cmd_status(state: JakeBrainState) -> Tuple[int, Dict[str, Any]]:
    counts = state.counts_summary()
    council = CouncilSwarm(state)
    c_seats = council.list_seats("council")
    r_seats = council.list_seats("roast_room")
    daemon_hb = state.get_heartbeat("jakebrain-daemon")
    breakers = state.list_circuit_breakers()
    active_tasks = state.list_checkpoints(active_only=True, limit=20)
    learner = SelfLearner(state)

    payload = {
        "ok": True,
        "command": "status",
        "ts": utc_now_iso(),
        "memory_tiers": counts,
        "learned_heuristics_count": len(learner.load_heuristics()),
        "active_tasks": active_tasks,
        "owen_queue_staged": counts["tier1_working"]["jake_to_owen_staged"],
        "circuit_breakers": breakers,
        "daemon_heartbeat": daemon_hb,
        "council_roster": {
            "council_seats": len(c_seats),
            "roast_room_seats": len(r_seats),
            "total_seats": len(c_seats) + len(r_seats),
        },
    }
    return EXIT_OK, payload


def cmd_hydrate(state: JakeBrainState, query: str, limit: int = 8) -> Tuple[int, Dict[str, Any]]:
    learner = SelfLearner(state)
    packet = state.hydrate_context(
        query=query,
        limit=limit,
        heuristics_fn=lambda q, lim: learner.top_heuristics(query=q, limit=lim),
    )
    return EXIT_OK, {"ok": True, "command": "hydrate", **packet}


def cmd_checkpoint(
    state: JakeBrainState,
    task_id: str,
    step: int,
    stage: int,
    status: str,
    title: str = "",
    owner: str = "Jake",
    dag_json: str = "{}",
    context_json: str = "{}",
    last_error: Optional[str] = None,
) -> Tuple[int, Dict[str, Any]]:
    try:
        dag = json.loads(dag_json) if dag_json else {}
        ctx = json.loads(context_json) if context_json else {}
    except json.JSONDecodeError as exc:
        raise CLIUsageError(f"invalid JSON in --dag-json or --context-json: {exc}") from exc

    try:
        saved = state.save_checkpoint(
            task_id=task_id,
            current_step=step,
            stage=stage,
            status=status,
            title=title,
            owner=owner,
            dag=dag,
            context=ctx,
            last_error=last_error,
        )
    except ValueError as exc:
        raise CLIUsageError(str(exc)) from exc

    return EXIT_OK, {"ok": True, "command": "checkpoint", "checkpoint": saved}


def cmd_resume(state: JakeBrainState, task_id: Optional[str], latest: bool) -> Tuple[int, Dict[str, Any]]:
    if not task_id and not latest:
        raise CLIUsageError("resume requires either --task-id <id> or --latest")
    cp = state.get_checkpoint(task_id) if task_id else state.get_latest_checkpoint()
    if cp is None:
        target = task_id or "latest"
        raise CLINotFoundError(f"checkpoint not found: {target}")

    learner = SelfLearner(state)
    hydration = state.hydrate_context(
        query=f"{cp['task_id']} {cp['title']}",
        limit=5,
        heuristics_fn=lambda q, lim: learner.top_heuristics(query=q, limit=lim),
    )
    return EXIT_OK, {"ok": True, "command": "resume", "checkpoint": cp, "hydration": hydration}


def cmd_graveyard(
    state: JakeBrainState,
    action: str,
    approach: str = "",
    reason: str = "",
    root_cause: str = "",
    rule: str = "",
    fingerprint: Optional[str] = None,
    query: str = "",
    limit: int = 10,
) -> Tuple[int, Dict[str, Any]]:
    if action == "add":
        if not (approach.strip() and reason.strip() and root_cause.strip() and rule.strip()):
            raise CLIUsageError("graveyard add requires --approach, --reason, --root-cause, and --rule")
        entry = state.record_graveyard(
            approach=approach.strip(),
            failure_reason=reason.strip(),
            root_cause=root_cause.strip(),
            never_repeat_rule=rule.strip(),
            fingerprint=fingerprint,
        )
        return EXIT_OK, {"ok": True, "command": "graveyard.add", "entry": entry}
    if action == "search":
        matches = state.search_graveyard(query=query, limit=limit)
        return EXIT_OK, {"ok": True, "command": "graveyard.search", "query": query, "count": len(matches), "results": matches}
    if action == "list":
        entries = state.list_graveyard(limit=limit)
        return EXIT_OK, {"ok": True, "command": "graveyard.list", "count": len(entries), "results": entries}
    raise CLIUsageError(f"unknown graveyard subcommand: {action}")


def cmd_learn(
    state: JakeBrainState,
    kind: str,
    summary: str,
    root_cause: str,
    rule: str,
    category: Optional[str] = None,
    trigger: Optional[str] = None,
    source: str = "cli",
) -> Tuple[int, Dict[str, Any]]:
    if kind not in ("correction", "error", "failure"):
        raise CLIUsageError(f"--kind must be one of correction|error|failure, got {kind!r}")
    learner = SelfLearner(state)
    res = learner.record_postmortem(
        kind=kind,
        summary=summary,
        root_cause=root_cause,
        rule_text=rule,
        source=source,
        category=category,
        trigger_pattern=trigger,
    )
    return EXIT_OK, {"ok": True, "command": "learn", **res}


def cmd_handoff_to_owen(
    state: JakeBrainState,
    task_id: str,
    contract_type: str,
    summary: str,
    priority: int = 5,
    details_json: str = "{}",
    send: bool = False,
    approved_token: Optional[str] = None,
) -> Tuple[int, Dict[str, Any]]:
    if contract_type not in VALID_CONTRACT_TYPES:
        raise CLIUsageError(f"--type must be one of {VALID_CONTRACT_TYPES}, got {contract_type!r}")
    try:
        details = json.loads(details_json) if details_json else {}
    except json.JSONDecodeError as exc:
        raise CLIUsageError(f"invalid --details-json: {exc}") from exc

    bridge = OwenBridge(state)
    if send:
        dispatched = bridge.stage_outbound_to_owen(
            task_id=task_id,
            message=summary,
            contract_type=contract_type,
            priority=priority,
            approved_send=True,
            approved_token=approved_token,
            allow_live_rpc=False,
        )
        return EXIT_OK, {"ok": True, "command": "handoff-to-owen", **dispatched}

    staged = bridge.enqueue_contract(
        task_id=task_id,
        contract_type=contract_type,
        summary=summary,
        details=details,
        priority=priority,
    )
    return EXIT_OK, {"ok": True, "command": "handoff-to-owen", **staged}


def cmd_owen_sync(state: JakeBrainState, limit: int = 20) -> Tuple[int, Dict[str, Any]]:
    bridge = OwenBridge(state)
    res = bridge.sync_telemetry(limit=limit)
    return (EXIT_OK if res["ok"] else EXIT_RUNTIME), {"command": "owen-sync", **res}


def cmd_heal(state: JakeBrainState, apply_yes: bool = False) -> Tuple[int, Dict[str, Any]]:
    healer = SelfHealer(state)
    dry_run = not apply_yes
    res = healer.heal_cycle(dry_run=dry_run)
    return (EXIT_OK if res["ok"] else EXIT_RUNTIME), {"command": "heal", **res}


def cmd_council_brief(
    state: JakeBrainState,
    question: str,
    mode: str = "hybrid",
    options: Optional[str] = None,
    seats_csv: Optional[str] = None,
    constraints_pipe: Optional[str] = None,
) -> Tuple[int, Dict[str, Any]]:
    council = CouncilSwarm(state)
    seat_list = [s.strip() for s in seats_csv.split(",") if s.strip()] if seats_csv else None
    constraint_list = [c.strip() for c in constraints_pipe.split("|") if c.strip()] if constraints_pipe else None
    try:
        brief = council.build_redteam_brief(
            question=question,
            options=options,
            mode=mode,
            seats=seat_list,
            constraints=constraint_list,
        )
    except ValueError as exc:
        raise CLIUsageError(str(exc)) from exc
    return EXIT_OK, {"ok": True, "command": "council-brief", **brief}


def cmd_doctor(state: JakeBrainState) -> Tuple[int, Dict[str, Any]]:
    healer = SelfHealer(state)
    learner = SelfLearner(state)
    council = CouncilSwarm(state)

    wal_check = healer.probe_sqlite_wal(dry_run=True)

    # FTS5 virtual table query check
    fts_ok = True
    fts_errors: List[str] = []
    conn = state.connect()
    for fts_tbl in ("episodic_fts", "graveyard_fts", "semantic_fts"):
        try:
            conn.execute(f"SELECT COUNT(*) FROM {fts_tbl};").fetchone()
            conn.execute(f"SELECT rowid FROM {fts_tbl} WHERE {fts_tbl} MATCH '\"probe\"*' LIMIT 1;").fetchall()
        except Exception as exc:
            fts_ok = False
            fts_errors.append(f"{fts_tbl}: {exc}")

    events_check = state.verify_event_log()

    heuristics = learner.load_heuristics()
    missing_h_fields = [
        h.get("id", f"idx_{i}")
        for i, h in enumerate(heuristics)
        if any(f not in h for f in REQUIRED_HEURISTIC_FIELDS)
    ]
    rules_ok = learner.rules_path.is_file() and len(heuristics) >= 12 and len(missing_h_fields) == 0

    mcp_check = healer.probe_jake_pai_mcp()
    owen_check = healer.probe_owen_bridge()

    c_seats = council.list_seats("council")
    r_seats = council.list_seats("roast_room")
    council_ok = len(c_seats) == 18
    roast_ok = len(r_seats) == 7

    clis_status = {
        "jake_greet": Path(JAKE_GREET_BIN).is_file() and os.access(JAKE_GREET_BIN, os.X_OK),
        "jake_load": Path(JAKE_LOAD_BIN).is_file() and os.access(JAKE_LOAD_BIN, os.X_OK),
        "jake_session_end": Path(JAKE_SESSION_END_BIN).is_file() and os.access(JAKE_SESSION_END_BIN, os.X_OK),
    }
    clis_ok = all(clis_status.values())

    substrate_status = {
        "mike_model": Path(MIKE_MODEL_PATH).is_file(),
        "jake_direction": Path(JAKE_DIRECTION_PATH).is_file(),
        "jake_pai_substrate": Path(JAKE_SUBSTRATE_PATH).is_file(),
        "caveman_skill": Path(CAVEMAN_SKILL_PATH).is_file(),
    }
    substrate_ok = all(substrate_status.values())

    plist_ok = False
    plist_msg = ""
    if Path(DAEMON_PLIST_PATH).is_file():
        proc = subprocess.run(
            ["/usr/bin/plutil", "-lint", DAEMON_PLIST_PATH],
            capture_output=True,
            text=True,
            timeout=5.0,
            check=False,
        )
        plist_ok = proc.returncode == 0
        plist_msg = (proc.stdout or proc.stderr).strip()
    else:
        plist_msg = f"missing {DAEMON_PLIST_PATH}"

    ladder_ok = False
    ladder_info: Dict[str, Any] = {"ok": False, "path": LADDER_RUNNER_PATH}
    if Path(LADDER_RUNNER_PATH).is_file():
        proc = subprocess.run(
            [sys.executable, LADDER_RUNNER_PATH, "--inventory", "--json"],
            capture_output=True,
            text=True,
            timeout=15.0,
            check=False,
        )
        if proc.returncode == 0:
            try:
                inv = json.loads(proc.stdout)
                ladder_ok = bool(inv.get("ok")) and int(inv.get("discovered_layers", 0)) == 90
                ladder_info = {
                    "ok": ladder_ok,
                    "path": LADDER_RUNNER_PATH,
                    "discovered_versions": inv.get("discovered_versions", []),
                    "discovered_layers": inv.get("discovered_layers", 0),
                    "expected_layers": inv.get("expected", 90),
                    "all_90_present": inv.get("all_90_present", False),
                }
            except Exception as exc:
                ladder_info["error"] = str(exc)[:200]
        else:
            ladder_info["error"] = (proc.stderr or proc.stdout).strip()[:200]
    else:
        ladder_info["error"] = f"missing {LADDER_RUNNER_PATH}"

    checks = {
        "db_wal": {"ok": wal_check["ok"], **wal_check},
        "fts5_tables": {"ok": fts_ok, "tables": ["episodic_fts", "graveyard_fts", "semantic_fts"], "errors": fts_errors},
        "event_log_hash_chain": events_check,
        "learned_heuristics": {
            "ok": rules_ok,
            "path": str(learner.rules_path),
            "count": len(heuristics),
            "invalid_entries": missing_h_fields,
        },
        "jake_pai_mcp": mcp_check,
        "owen_bridge": owen_check,
        "council_seats": {"ok": council_ok, "expected": 18, "found": len(c_seats)},
        "roast_room_seats": {"ok": roast_ok, "expected": 7, "found": len(r_seats)},
        "jake_clis": {"ok": clis_ok, **clis_status},
        "substrate_files": {"ok": substrate_ok, **substrate_status},
        "daemon_plist": {"ok": plist_ok, "path": DAEMON_PLIST_PATH, "plutil": plist_msg},
        "v30_ladder": ladder_info,
    }

    overall_ok = all(bool(section.get("ok")) for section in checks.values())
    failed = [name for name, sec in checks.items() if not sec.get("ok")]

    report = {
        "ok": overall_ok,
        "command": "doctor",
        "checked_at": utc_now_iso(),
        "failed_checks": failed,
        "checks": checks,
    }
    return (EXIT_OK if overall_ok else EXIT_RUNTIME), report


def _build_appliance_client(endpoint: Optional[str] = None) -> JakeBrainClient:
    """Create a JakeBrainClient with automatic rig48gb -> rig36gb -> in-process failover."""
    endpoints: Optional[List[str]] = None
    if endpoint and str(endpoint).strip():
        endpoints = [str(endpoint).strip()] + resolve_endpoint_cascade()
    data_dir = os.environ.get("JAKEBRAIN_DATA_DIR") or None
    if not os.environ.get("JAKEBRAIN_QNAP_DIR", "").strip():
        qnap_mount = Path("/Volumes/QNAP")
        if not (qnap_mount.exists() and qnap_mount.is_dir() and os.access(str(qnap_mount), os.W_OK)):
            base_data = Path(data_dir or os.path.expanduser("~/.aside/u/0/data/jakebrain")).expanduser()
            os.environ["JAKEBRAIN_QNAP_DIR"] = str(base_data / "qnap_spool")
    return JakeBrainClient(
        endpoints=endpoints,
        allow_inprocess_fallback=True,
        data_dir=data_dir,
    )


def _parse_str_list(raw: Any) -> List[str]:
    if raw is None:
        return []
    if isinstance(raw, list):
        return [str(x).strip() for x in raw if str(x).strip()]
    text = str(raw).strip()
    if not text:
        return []
    sep = "|" if ("|" in text and "," not in text) else ","
    return [tok.strip() for tok in text.split(sep) if tok.strip()]


def cmd_scrape(
    state: JakeBrainState,
    urls: List[str],
    backend: str = "auto",
    feed: bool = False,
    probe: bool = False,
    respect_robots: bool = True,
    ingest: bool = False,
    tags: Optional[List[str]] = None,
    limit: int = 20,
) -> Tuple[int, Dict[str, Any]]:
    from content_scraper import ContentScraper

    scraper = ContentScraper()
    if probe:
        return EXIT_OK, {"ok": True, "command": "scrape.probe", **scraper.probe_backends()}
    if not urls:
        raise CLIUsageError("scrape requires --url (or --probe)")
    if feed:
        res = scraper.parse_feed(urls[0], limit=limit)
        return (EXIT_OK if res.get("ok") else EXIT_RUNTIME), {"command": "scrape.feed", **res}
    if len(urls) == 1:
        res = scraper.scrape_url(urls[0], backend=backend, respect_robots=respect_robots)
        if ingest and res.get("ok", not res.get("error")):
            res["ingest"] = scraper.ingest_into_state(res, state, tags=tags)
        return (EXIT_OK if res.get("ok", not res.get("error")) else EXIT_RUNTIME), {"command": "scrape.url", **res}
    res = scraper.scrape_batch(urls, backend=backend, respect_robots=respect_robots)
    if ingest:
        res["ingest"] = [
            scraper.ingest_into_state(item, state, tags=tags)
            for item in res.get("items", [])
            if item.get("ok", not item.get("error"))
        ]
    return (EXIT_OK if res.get("ok") else EXIT_RUNTIME), {"command": "scrape.batch", **res}


def cmd_recall(
    state: JakeBrainState,
    action: str,
    query: str = "",
    card_id: str = "",
    tag: Optional[str] = None,
    since: Optional[str] = None,
    mode: str = "focused",
    limit: int = 10,
) -> Tuple[int, Dict[str, Any]]:
    from connectors_recall_consensus import RecallConnector

    rc = RecallConnector()
    if action == "health":
        res = rc.health()
    elif action == "search":
        if not query:
            raise CLIUsageError("recall search requires --query")
        res = rc.search(query, mode=mode, tag=tag, since=since, limit=limit)
    elif action == "get":
        if not card_id:
            raise CLIUsageError("recall get requires --card-id")
        res = rc.get_card(card_id, focus=query or None)
    elif action == "cards":
        res = rc.list_cards(tag=tag, since=since, limit=limit)
    elif action == "sync":
        res = rc.sync_to_jakebrain(state, query=query, limit=limit)
    else:
        raise CLIUsageError(f"unknown recall action: {action}")
    return (EXIT_OK if res.get("ok", True) else EXIT_RUNTIME), {"command": f"recall.{action}", **res}


def cmd_consensus(
    state: JakeBrainState,
    action: str,
    query: str = "",
    paper_id: str = "",
    year_min: Optional[int] = None,
    limit: int = 10,
) -> Tuple[int, Dict[str, Any]]:
    from connectors_recall_consensus import ConsensusConnector

    cc = ConsensusConnector()
    if action == "health":
        res = cc.health()
    elif action == "search":
        if not query:
            raise CLIUsageError("consensus search requires --query")
        res = cc.search(query, limit=limit, year_min=year_min)
    elif action == "full-text":
        if not paper_id:
            raise CLIUsageError("consensus full-text requires --paper-id")
        res = cc.get_full_text(paper_id)
    elif action == "threads":
        res = cc.find_threads(query=query)
    elif action == "sync":
        if not query:
            raise CLIUsageError("consensus sync requires --query")
        res = cc.sync_to_jakebrain(state, query=query, limit=limit)
    else:
        raise CLIUsageError(f"unknown consensus action: {action}")
    return (EXIT_OK if res.get("ok", True) else EXIT_RUNTIME), {"command": f"consensus.{action}", **res}


def cmd_notebooklm(
    state: JakeBrainState,
    action: str,
    notebook_id: str = "6584b266",
    title: str = "",
    url: str = "",
    topic: str = "",
    query: str = "",
    export_path: str = "",
    export_kind: str = "briefing_doc",
    limit: int = 20,
) -> Tuple[int, Dict[str, Any]]:
    from connector_notebooklm import NotebookLMConnector

    nb = NotebookLMConnector()
    if action == "health":
        res = nb.health()
    elif action == "list":
        res = nb.list_notebooks()
    elif action == "packs":
        res = nb.list_packs(limit=limit)
    elif action == "register":
        if not notebook_id or not title:
            raise CLIUsageError("notebooklm register requires --notebook-id and --title")
        res = nb.register_notebook(notebook_id=notebook_id, title=title, url=url, topic=topic)
    elif action == "build-pack":
        if not query:
            raise CLIUsageError("notebooklm build-pack requires --query")
        res = nb.build_from_jakebrain(state, query=query, notebook_id=notebook_id, limit=limit)
    elif action == "ingest":
        if not export_path:
            raise CLIUsageError("notebooklm ingest requires --path")
        res = nb.ingest_export(export_path, notebook_id=notebook_id, state=state, export_kind=export_kind)
    else:
        raise CLIUsageError(f"unknown notebooklm action: {action}")
    return (EXIT_OK if res.get("ok", True) else EXIT_RUNTIME), {"command": f"notebooklm.{action}", **res}


def cmd_libraries(
    state: JakeBrainState,
    action: str,
    query: str = "",
    sources_csv: str = "",
    limit: int = 3,
    ingest: bool = False,
) -> Tuple[int, Dict[str, Any]]:
    from world_libraries import WorldLibrariesClient

    wl = WorldLibrariesClient()
    if action == "sources":
        return EXIT_OK, {"ok": True, "command": "libraries.sources", "sources": wl.list_sources()}
    if action == "search":
        if not query:
            raise CLIUsageError("libraries search requires --query")
        sources = [s.strip() for s in sources_csv.split(",") if s.strip()] if sources_csv else None
        res = wl.federated_search(query, sources=sources, limit_per_source=limit)
        if ingest and res.get("items"):
            res["ingest"] = wl.ingest_into_state(res, state)
        return (EXIT_OK if res.get("ok", True) else EXIT_RUNTIME), {"command": "libraries.search", **res}
    raise CLIUsageError(f"unknown libraries action: {action}")


def cmd_databases(
    state: JakeBrainState,
    action: str,
    query: str = "",
    databases_csv: str = "",
    limit: int = 3,
    ingest: bool = False,
) -> Tuple[int, Dict[str, Any]]:
    from world_databases import WorldDatabasesClient

    wd = WorldDatabasesClient()
    if action == "list":
        return EXIT_OK, {"ok": True, "command": "databases.list", "databases": wd.list_databases()}
    if action == "query":
        if not query:
            raise CLIUsageError("databases query requires --query")
        dbs = [d.strip() for d in databases_csv.split(",") if d.strip()] if databases_csv else None
        res = wd.federated_query(query, databases=dbs, limit_per_db=limit)
        if ingest and res.get("items"):
            res["ingest"] = wd.ingest_into_state(res, state)
        return (EXIT_OK if res.get("ok", True) else EXIT_RUNTIME), {"command": "databases.query", **res}
    raise CLIUsageError(f"unknown databases action: {action}")


def cmd_intel(
    state: JakeBrainState,
    action: str,
    query: str = "",
    lanes_csv: str = "",
    limit: int = 3,
    ingest: bool = False,
    compile_notebooklm: bool = False,
    notebook_id: str = "6584b266",
    brief: bool = False,
) -> Tuple[int, Dict[str, Any]]:
    from knowledge_bus import KnowledgeIntelBus

    bus = KnowledgeIntelBus(state=state)
    if action == "health":
        res = bus.health_all()
        return (EXIT_OK if res.get("overall") != "down" else EXIT_RUNTIME), {"ok": res.get("overall") != "down", "command": "intel.health", **res}
    if action == "search":
        if not query:
            raise CLIUsageError("intel search requires --query")
        lanes = [l.strip() for l in lanes_csv.split(",") if l.strip()] if lanes_csv else None
        res = bus.federated_intel(
            query=query,
            lanes=lanes,
            limit_per_source=limit,
            ingest=ingest,
            compile_notebooklm=compile_notebooklm,
            notebook_id=notebook_id,
        )
        if brief:
            res["brief_markdown"] = bus.synthesize_brief(res)
        return (EXIT_OK if res.get("ok", True) else EXIT_RUNTIME), {"command": "intel.search", **res}
    raise CLIUsageError(f"unknown intel action: {action}")


def cmd_v60(
    state: JakeBrainState,
    action: str,
    **kwargs: Any,
) -> Tuple[int, Dict[str, Any]]:
    import hashlib
    from datetime import datetime, timezone
    from outcome_spine import OutcomeSpine
    from commercial_loop import CommercialLoop
    from replay_pruner import ReplayPruner
    from mirofish_bridge import MiroFishBridge
    from obsidian_bridge import ObsidianBridge

    spine = OutcomeSpine(state)
    commercial = CommercialLoop(state)
    pruner = ReplayPruner(state)
    mirofish = MiroFishBridge(state=state)
    obsidian = ObsidianBridge(state=state)

    if action == "status":
        sc = spine.scorecard()
        cs = commercial.cycle_scorecard(offer=str(kwargs.get("offer") or "client-relay-247"))
        mh = mirofish.health()
        oh = obsidian.health()
        n_res = int(sc.get("n_resolved") or 0)
        n_pend = int(sc.get("n_pending") or 0)
        gate_d = sc.get("gate_d") or {}
        return EXIT_OK, {
            "ok": True,
            "command": "v60.status",
            "version": "60.0.0",
            "outcome_spine": {
                "n_total": n_res + n_pend,
                "n_resolved": n_res,
                "n_pending": n_pend,
                "n_overdue": int(sc.get("n_overdue") or 0),
                "brier_skill_score": sc.get("brier_skill_score"),
                "avg_edit_distance": gate_d.get("mean_edit_distance"),
                "era1_exit_ready": n_res >= 30,
            },
            "commercial_loop": cs,
            "mirofish": mh,
            "obsidian": oh,
            "connector_policy": pruner.get_connector_policy(),
        }

    if action == "predict":
        claim = str(kwargs.get("claim") or "").strip()
        action_class = str(kwargs.get("action_class") or "general").strip()
        deadline = str(kwargs.get("deadline") or "").strip()
        if not claim or not deadline:
            raise CLIUsageError("v60 predict requires --claim and --deadline (ISO date/datetime)")
        res = spine.record_prediction(
            action_class=action_class,
            claim=claim,
            p_jake=float(kwargs.get("p_jake", 0.5)),
            deadline=deadline,
            resolution_source=str(kwargs.get("source") or "manual"),
        )
        return EXIT_OK, {"ok": True, "command": "v60.predict", **res}

    if action == "resolve":
        decision_id = str(kwargs.get("decision_id") or "").strip()
        outcome = kwargs.get("outcome")
        if not decision_id or outcome is None:
            raise CLIUsageError("v60 resolve requires --decision-id and --outcome (0 or 1)")
        res = spine.resolve_prediction(
            decision_id=decision_id,
            outcome=int(outcome),
            grader_id=str(kwargs.get("grader") or "mike"),
            notes=str(kwargs.get("notes") or ""),
        )
        return EXIT_OK, {"ok": True, "command": "v60.resolve", **res}

    if action == "diff":
        decision_id = str(kwargs.get("decision_id") or "").strip()
        draft = str(kwargs.get("draft") or "")
        exact_text = str(kwargs.get("exact_text") or "")
        if not decision_id or not draft:
            raise CLIUsageError("v60 diff requires --decision-id and --draft")
        res = spine.record_gate_d_diff(
            decision_id=decision_id,
            jake_draft=draft,
            mike_exact_text=exact_text,
            rejection_reason_tag=str(kwargs.get("tag") or ""),
            approved=not bool(kwargs.get("rejected", False)),
        )
        return EXIT_OK, {"ok": True, "command": "v60.diff", **res}

    if action == "scorecard":
        res = spine.scorecard(
            action_class=kwargs.get("action_class") or None,
            days=kwargs.get("days"),
        )
        return EXIT_OK, {"command": "v60.scorecard", **res}

    if action == "prefilter":
        text = str(kwargs.get("text") or "")
        res = commercial.prefilter_draft(
            draft_text=text,
            prospect=str(kwargs.get("prospect") or ""),
            company=str(kwargs.get("company") or ""),
            channel=str(kwargs.get("channel") or "email"),
        )
        return (EXIT_OK if res.get("verdict") != "BLOCK" else EXIT_POLICY), {"command": "v60.prefilter", **res}

    if action == "deal":
        prospect = str(kwargs.get("prospect") or "").strip()
        company = str(kwargs.get("company") or "").strip()
        if not prospect or not company:
            raise CLIUsageError("v60 deal requires --prospect and --company")
        res = commercial.create_deal(
            prospect=prospect,
            company=company,
            offer=str(kwargs.get("offer") or "client-relay-247"),
            channel=str(kwargs.get("channel") or "email"),
            draft_text=str(kwargs.get("draft") or ""),
            template_id=str(kwargs.get("template_id") or "default"),
            decision_id=kwargs.get("decision_id") or None,
        )
        return (EXIT_OK if res.get("ok") else EXIT_POLICY), {"command": "v60.deal", **res}

    if action == "deal-move":
        deal_id = str(kwargs.get("deal_id") or "").strip()
        new_state = str(kwargs.get("new_state") or "").strip()
        if not deal_id or not new_state:
            raise CLIUsageError("v60 deal-move requires --deal-id and --state")
        res = commercial.transition(
            deal_id=deal_id,
            new_state=new_state,
            mike_exact_text_hash=kwargs.get("exact_hash") or None,
            notes=str(kwargs.get("notes") or ""),
            amount_usd=kwargs.get("amount"),
        )
        return (EXIT_OK if res.get("ok") else EXIT_POLICY), {"command": "v60.deal-move", **res}

    if action == "commercial-scorecard":
        res = commercial.cycle_scorecard(
            offer=str(kwargs.get("offer") or "client-relay-247"),
            cycle_days=int(kwargs.get("days") or 14),
        )
        return EXIT_OK, {"ok": True, "command": "v60.commercial-scorecard", **res}

    if action == "freeze-baseline":
        name = str(kwargs.get("name") or f"baseline-{datetime.now(timezone.utc).strftime('%Y%m%d')}").strip()
        res = pruner.freeze_baseline(name=name, action_class=kwargs.get("action_class") or None)
        return (EXIT_OK if res.get("ok") else EXIT_RUNTIME), {"command": "v60.freeze-baseline", **res}

    if action == "prune-audit":
        tool_ids = [c["name"] for c in BAMA_COMMANDS_MANIFEST] + [c["name"] for c in APPLIANCE_MCP_TOOLS]
        res = pruner.audit_prune(
            window_days=int(kwargs.get("days") or 30),
            min_rows=int(kwargs.get("min_rows") or 10),
            tool_ids=tool_ids,
        )
        return EXIT_OK, {"command": "v60.prune-audit", **res}

    if action == "mirofish-health":
        res = mirofish.health()
        return EXIT_OK, {"command": "v60.mirofish-health", **res}

    if action == "mirofish-predict":
        title = str(kwargs.get("title") or "").strip()
        proposal = str(kwargs.get("proposal") or "").strip()
        if not title or not proposal:
            raise CLIUsageError("v60 mirofish-predict requires --title and --proposal")
        res = mirofish.predict_impact(
            title=title,
            proposal=proposal,
            target_audience=str(kwargs.get("audience") or "B2B buyers in Denver"),
            desired_impact=str(kwargs.get("impact") or "Positive qualified engagement"),
            max_rounds=min(20, int(kwargs.get("max_rounds") or 15)),
            prefer_live=not bool(kwargs.get("local_only", False)),
            register_outcome_prediction=bool(kwargs.get("register", False)),
            deadline=kwargs.get("deadline") or None,
        )
        return (EXIT_OK if res.get("ok") else EXIT_RUNTIME), {"command": "v60.mirofish-predict", **res}

    if action == "obsidian-sync":
        exp = obsidian.sync_to_vault()
        ing = None if kwargs.get("export_only") else obsidian.ingest_from_vault()
        return EXIT_OK, {"ok": bool(exp.get("ok")), "command": "v60.obsidian-sync", "export": exp, "ingest": ing}

    if action == "obsidian-search":
        query = str(kwargs.get("query") or "").strip()
        if not query:
            raise CLIUsageError("v60 obsidian-search requires --query")
        res = obsidian.search_vault(query=query, limit=int(kwargs.get("limit") or 10))
        return EXIT_OK, {"command": "v60.obsidian-search", **res}

    if action == "daily-cycle":
        now_utc = datetime.now(timezone.utc)
        date_str = now_utc.strftime("%Y-%m-%d")
        tool_ids = [c["name"] for c in BAMA_COMMANDS_MANIFEST] + [c["name"] for c in APPLIANCE_MCP_TOOLS]
        overdue = spine.list_overdue()
        sc = spine.scorecard()
        cs = commercial.cycle_scorecard(offer="client-relay-247", cycle_days=14)
        pa = pruner.audit_prune(window_days=30, min_rows=10, tool_ids=tool_ids)
        mh = mirofish.health()
        obs_ingest = obsidian.ingest_from_vault()
        obs_export = obsidian.sync_to_vault()
        n_res = int(sc.get("n_resolved") or 0)
        n_pend = int(sc.get("n_pending") or 0)
        gate_d = sc.get("gate_d") or {}
        receipt = {
            "ok": True,
            "command": "v60.daily-cycle",
            "version": "60.0.0",
            "ran_at": now_utc.isoformat().replace("+00:00", "Z"),
            "date": date_str,
            "inward_only": True,
            "outward_actions_sent": 0,
            "overdue_predictions_count": len(overdue),
            "outcome_scorecard": {
                "n_total": n_res + n_pend,
                "n_resolved": n_res,
                "n_pending": n_pend,
                "n_overdue": int(sc.get("n_overdue") or 0),
                "brier_skill_score": sc.get("brier_skill_score"),
                "avg_edit_distance": gate_d.get("mean_edit_distance"),
                "era1_exit_ready": n_res >= 30,
            },
            "commercial_scorecard": cs,
            "prune_audit_summary": {
                "heuristics_total": pa.get("heuristics_total"),
                "heuristics_keep": pa.get("heuristics_keep"),
                "heuristics_prune_candidates": len(pa.get("heuristics_prune_candidates", [])) if isinstance(pa.get("heuristics_prune_candidates"), list) else pa.get("heuristics_prune_candidates"),
                "dry_run": pa.get("dry_run", True),
            },
            "mirofish_health": {
                "ok": mh.get("ok"),
                "live_ready": mh.get("live_ready"),
                "backend_reachable": mh.get("backend_reachable"),
            },
            "obsidian_sync": {
                "ingest": obs_ingest,
                "export_files_written": len(obs_export.get("files_written", [])),
                "vault_dir": obs_export.get("vault_dir"),
            },
        }
        receipt_dir = Path(state.data_dir) / "v60-daily-receipts"
        receipt_dir.mkdir(parents=True, exist_ok=True)
        receipt_path = receipt_dir / f"{date_str}.json"
        latest_path = receipt_dir / "latest.json"
        payload_bytes = json.dumps(receipt, indent=2, ensure_ascii=False).encode("utf-8")
        receipt["receipt_sha256"] = hashlib.sha256(payload_bytes).hexdigest()
        receipt["receipt_path"] = str(receipt_path)
        final_text = json.dumps(receipt, indent=2, ensure_ascii=False)
        receipt_path.write_text(final_text, encoding="utf-8")
        latest_path.write_text(final_text, encoding="utf-8")
        state.append_event(
            "v60.daily_cycle",
            {"date": date_str, "receipt_path": str(receipt_path), "receipt_sha256": receipt["receipt_sha256"]},
            actor="JakeBrainV60",
        )
        return EXIT_OK, receipt

    raise CLIUsageError(f"unknown v60 action: {action}")


def cmd_appliance(
    action: str,
    endpoint: Optional[str] = None,
    question: str = "",
    options: Any = None,
    level: str = "auto",
    domain: Optional[str] = None,
    query: str = "",
    top_k: int = 4,
    text: str = "",
    source_type: str = "auto",
    allow_ssh: bool = False,
    duties: Any = None,
    seats: Any = None,
    mode: str = "full",
    allow_live_llm: bool = True,
    record_exemplar: bool = False,
) -> Tuple[int, Dict[str, Any]]:
    """Invoke the Dedicated JakeBrain Appliance (:18890) with automatic failover."""
    client = _build_appliance_client(endpoint=endpoint)
    act = str(action or "").strip().lower()

    if act == "health":
        res = client.health()
    elif act == "organs":
        res = client.organs()
    elif act == "models":
        res = client.models()
    elif act == "decide":
        q = str(question or "").strip()
        if not q:
            raise CLIUsageError("appliance decide requires --question")
        lvl_raw = str(level or "auto").strip()
        lvl = "auto" if lvl_raw.lower() == "auto" else lvl_raw.upper()
        if lvl not in ("auto", "L0", "L1", "L2", "L3", "L4"):
            raise CLIUsageError(f"--level must be one of auto|L0|L1|L2|L3|L4, got {level!r}")
        opts = _parse_str_list(options)
        res = client.decide(question=q, options=opts, level=lvl, domain=domain or None)
    elif act == "exemplars-search":
        q = str(query or "").strip()
        if not q:
            raise CLIUsageError("appliance exemplars-search requires --query")
        k = int(top_k)
        if k < 1:
            raise CLIUsageError(f"--top-k must be >= 1, got {top_k!r}")
        res = client.search_exemplars(query=q, domain=domain or None, top_k=k)
    elif act == "pulse":
        duty_list = _parse_str_list(duties) or None
        res = client.pulse(duties=duty_list)
    elif act == "qnap-sync":
        res = client.qnap_sync(allow_ssh=bool(allow_ssh))
    elif act == "ingest":
        body_text = str(text or "").strip()
        if not body_text:
            raise CLIUsageError("appliance ingest requires --text")
        res = client.ingest(url_or_text=body_text, source_type=str(source_type or "auto").strip())
    elif act == "council":
        q = str(question or "").strip()
        if not q:
            raise CLIUsageError("appliance council requires --question")
        seat_list = _parse_str_list(seats) or None
        res = client.council(
            question=q,
            seats=seat_list,
            mode=str(mode or "full").strip(),
            allow_live_llm=bool(allow_live_llm),
            record_exemplar=bool(record_exemplar),
        )
    elif act == "cluster":
        res = client.cluster()
    else:
        raise CLIUsageError(f"unknown appliance action: {action}")

    out: Dict[str, Any] = dict(res) if isinstance(res, dict) else {"result": res}
    out.setdefault("ok", True)
    out["command"] = f"appliance.{act}"
    out["endpoint_used"] = client.last_endpoint_used or "unknown"
    code = EXIT_OK if bool(out.get("ok", True)) else EXIT_RUNTIME
    return code, out


# ----------------------------------------------------------------------
# BAMA Help Schema & MCP Stdio Support
# ----------------------------------------------------------------------
BAMA_COMMANDS_MANIFEST: List[Dict[str, Any]] = [
    {
        "name": "boot",
        "readOnly": False,
        "description": "Run Codex-parity session boot packet. Example: jakebrain_cli.py boot --agent aside --json",
        "inputSchema": {
            "type": "object",
            "properties": {"agent": {"type": "string"}, "query": {"type": "string"}},
            "required": [],
        },
    },
    {
        "name": "status",
        "readOnly": True,
        "description": "Inspect live 4-tier memory counts, queues, heartbeats, and roster. Example: jakebrain_cli.py status --json",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "hydrate",
        "readOnly": True,
        "description": "Run Stage-1 hybrid FTS5 and heuristic hydration. Example: jakebrain_cli.py hydrate --query 'owen gate' --json",
        "inputSchema": {
            "type": "object",
            "properties": {"query": {"type": "string"}, "limit": {"type": "integer"}},
            "required": ["query"],
        },
    },
    {
        "name": "checkpoint",
        "readOnly": False,
        "description": "Save durable 95-step / 8-stage task checkpoint. Example: jakebrain_cli.py checkpoint --task-id t1 --step 12 --stage 2 --status in_progress --json",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "step": {"type": "integer"},
                "stage": {"type": "integer"},
                "status": {"type": "string"},
            },
            "required": ["task_id", "step", "stage", "status"],
        },
    },
    {
        "name": "resume",
        "readOnly": True,
        "description": "Resume checkpoint by --task-id or --latest. Example: jakebrain_cli.py resume --latest --json",
        "inputSchema": {
            "type": "object",
            "properties": {"task_id": {"type": "string"}, "latest": {"type": "boolean"}},
            "required": ["task_id"],
        },
    },
    {
        "name": "graveyard",
        "readOnly": False,
        "description": "Add, search, or list failed approaches in Graveyard Ledger. Example: jakebrain_cli.py graveyard search --query 'timeout' --json",
        "inputSchema": {
            "type": "object",
            "properties": {"action": {"type": "string"}, "query": {"type": "string"}},
            "required": ["action"],
        },
    },
    {
        "name": "learn",
        "readOnly": False,
        "description": "Record postmortem heuristic into rules JSON + SQLite. Example: jakebrain_cli.py learn --kind correction --summary 's' --root-cause 'r' --rule 'rule' --json",
        "inputSchema": {
            "type": "object",
            "properties": {
                "kind": {"type": "string"},
                "summary": {"type": "string"},
                "root_cause": {"type": "string"},
                "rule": {"type": "string"},
            },
            "required": ["kind", "summary", "root_cause", "rule"],
        },
    },
    {
        "name": "handoff-to-owen",
        "readOnly": False,
        "description": "Stage Gate-D validated contract in jake_to_owen_queue. Example: jakebrain_cli.py handoff-to-owen --task-id t1 --type Plan --summary 'draft' --json",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "type": {"type": "string"},
                "summary": {"type": "string"},
            },
            "required": ["task_id", "type", "summary"],
        },
    },
    {
        "name": "owen-sync",
        "readOnly": False,
        "description": "Sync read-only Owen status & asks into owen_to_jake_telemetry. Example: jakebrain_cli.py owen-sync --json",
        "inputSchema": {"type": "object", "properties": {"limit": {"type": "integer"}}, "required": []},
    },
    {
        "name": "heal",
        "readOnly": False,
        "description": "Run SelfHealer probes & DLQ check (--dry-run default, --yes to apply). Example: jakebrain_cli.py heal --dry-run --json",
        "inputSchema": {"type": "object", "properties": {"yes": {"type": "boolean"}}, "required": []},
    },
    {
        "name": "council-brief",
        "readOnly": True,
        "description": "Compile frozen red-team brief across 18 Council + 7 Roast seats. Example: jakebrain_cli.py council-brief --question 'Ship A or B?' --mode hybrid --json",
        "inputSchema": {
            "type": "object",
            "properties": {"question": {"type": "string"}, "mode": {"type": "string"}},
            "required": ["question"],
        },
    },
    {
        "name": "ladder",
        "readOnly": True,
        "description": "Run v22-v30 90-layer ladder commands (inventory|check|scenario|test|run). Example: jakebrain ladder check --strict-v30 --json",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string"},
                "version": {"type": "string"},
                "layer": {"type": "integer"},
                "strict_v30": {"type": "boolean"},
            },
            "required": ["action"],
        },
    },
    {
        "name": "appliance",
        "readOnly": False,
        "description": "Call the Dedicated JakeBrain Appliance (:18890) with rig48gb -> rig36gb -> in-process failover (health|organs|models|decide|exemplars-search|pulse|qnap-sync|ingest|council|cluster). Example: jakebrain_cli.py appliance health --json",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "health",
                        "organs",
                        "models",
                        "decide",
                        "exemplars-search",
                        "pulse",
                        "qnap-sync",
                        "ingest",
                        "council",
                        "cluster",
                    ],
                },
                "endpoint": {"type": "string"},
                "question": {"type": "string"},
                "options": {"type": "string"},
                "level": {"type": "string"},
                "domain": {"type": "string"},
                "query": {"type": "string"},
                "top_k": {"type": "integer"},
                "text": {"type": "string"},
                "source_type": {"type": "string"},
                "allow_ssh": {"type": "boolean"},
                "seats": {"type": "string"},
                "mode": {"type": "string"},
                "allow_live_llm": {"type": "boolean"},
                "record_exemplar": {"type": "boolean"},
            },
            "required": ["action"],
        },
    },
    {
        "name": "scrape",
        "readOnly": True,
        "description": "Scrape URLs, RSS/Atom feeds, or YouTube transcripts with multi-backend escalation and optional JakeBrain SQLite ingest.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string"},
                "backend": {"type": "string"},
                "feed": {"type": "boolean"},
                "probe": {"type": "boolean"},
                "ingest": {"type": "boolean"},
            },
            "required": [],
        },
    },
    {
        "name": "recall",
        "readOnly": True,
        "description": "Query or sync Mike's app.recall.it knowledge base (health|search|get|cards|sync).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["health", "search", "get", "cards", "sync"]},
                "query": {"type": "string"},
                "card_id": {"type": "string"},
                "limit": {"type": "integer"},
            },
            "required": ["action"],
        },
    },
    {
        "name": "consensus",
        "readOnly": True,
        "description": "Query peer-reviewed research on consensus.app via Streamable-HTTP MCP (health|search|full-text|threads|sync).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["health", "search", "full-text", "threads", "sync"]},
                "query": {"type": "string"},
                "paper_id": {"type": "string"},
                "limit": {"type": "integer"},
            },
            "required": ["action"],
        },
    },
    {
        "name": "notebooklm",
        "readOnly": False,
        "description": "Manage Google NotebookLM notebooks, compile Gate-D safe source packs, and ingest exports (health|list|packs|register|build-pack|ingest).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["health", "list", "packs", "register", "build-pack", "ingest"]},
                "notebook_id": {"type": "string"},
                "query": {"type": "string"},
                "title": {"type": "string"},
                "path": {"type": "string"},
            },
            "required": ["action"],
        },
    },
    {
        "name": "libraries",
        "readOnly": True,
        "description": "Federated search across 8 open world libraries: OpenLibrary, Gutenberg, arXiv, OpenAlex, Semantic Scholar, PubMed, Crossref, Wikipedia (sources|search).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["sources", "search"]},
                "query": {"type": "string"},
                "sources": {"type": "string"},
                "limit": {"type": "integer"},
                "ingest": {"type": "boolean"},
            },
            "required": ["action"],
        },
    },
    {
        "name": "databases",
        "readOnly": True,
        "description": "Federated queries across 7 structured world databases: Wikidata, World Bank, SEC EDGAR, GitHub, Hacker News, FRED, Data.gov (list|query).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["list", "query"]},
                "query": {"type": "string"},
                "databases": {"type": "string"},
                "limit": {"type": "integer"},
                "ingest": {"type": "boolean"},
            },
            "required": ["action"],
        },
    },
    {
        "name": "intel",
        "readOnly": True,
        "description": "Unified KnowledgeIntelBus orchestrating Recall, Consensus, World Libraries, World Databases, Scraper, and NotebookLM (health|search).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["health", "search"]},
                "query": {"type": "string"},
                "lanes": {"type": "string"},
                "limit": {"type": "integer"},
                "ingest": {"type": "boolean"},
                "compile_notebooklm": {"type": "boolean"},
                "brief": {"type": "boolean"},
            },
            "required": ["action"],
        },
    },
    {
        "name": "v60",
        "readOnly": False,
        "description": "JakeBrain v60 Outcome Spine, Gate-D Diffs, Commercial 7-State Loop, Replay Pruner, MiroFish Impact Simulator, Obsidian Sync & Daily Cycle.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "status", "predict", "resolve", "diff", "scorecard",
                        "prefilter", "deal", "deal-move", "commercial-scorecard",
                        "freeze-baseline", "prune-audit",
                        "mirofish-health", "mirofish-predict",
                        "obsidian-sync", "obsidian-search", "daily-cycle",
                    ],
                },
                "claim": {"type": "string"},
                "action_class": {"type": "string"},
                "p_jake": {"type": "number"},
                "deadline": {"type": "string"},
                "decision_id": {"type": "string"},
                "outcome": {"type": "integer"},
                "text": {"type": "string"},
                "title": {"type": "string"},
                "proposal": {"type": "string"},
                "query": {"type": "string"},
            },
            "required": ["action"],
        },
    },
    {
        "name": "doctor",
        "readOnly": True,
        "description": "Run full 12-point JakeBrain v30 self-diagnostic (includes 90-layer ladder check). Example: jakebrain_cli.py doctor --json",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
]

APPLIANCE_MCP_TOOLS: List[Dict[str, Any]] = [
    {
        "name": "jb_appliance_health",
        "readOnly": True,
        "description": "Probe Dedicated JakeBrain Appliance (:18890) health, GPU backends, SQLite WAL, and failover trace.",
        "inputSchema": {
            "type": "object",
            "properties": {"endpoint": {"type": "string"}},
            "required": [],
        },
    },
    {
        "name": "jb_appliance_decide",
        "readOnly": False,
        "description": "Run a structured L0-L4 cognitive decision through /v1/brain/decide with automatic failover.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {"type": "string"},
                "options": {"type": "array", "items": {"type": "string"}},
                "level": {"type": "string", "enum": ["auto", "L0", "L1", "L2", "L3", "L4"]},
                "domain": {"type": "string"},
                "endpoint": {"type": "string"},
            },
            "required": ["question"],
        },
    },
    {
        "name": "jb_appliance_exemplars_search",
        "readOnly": True,
        "description": "Search Exemplar Cortex precedents (gold responses and anti-patterns) via /v1/brain/exemplars/search.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "domain": {"type": "string"},
                "top_k": {"type": "integer"},
                "endpoint": {"type": "string"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "jb_appliance_pulse",
        "readOnly": False,
        "description": "Trigger autonomic brainstem duties via /v1/brain/pulse on the JakeBrain Appliance.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "duties": {"type": "array", "items": {"type": "string"}},
                "endpoint": {"type": "string"},
            },
            "required": [],
        },
    },
    {
        "name": "jb_appliance_ingest",
        "readOnly": False,
        "description": "Ingest a URL, RSS feed, HTML document, or text into the JakeBrain Appliance via /v1/brain/ingest.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "url_or_text": {"type": "string"},
                "source_type": {"type": "string"},
                "endpoint": {"type": "string"},
            },
            "required": ["text"],
        },
    },
    {
        "name": "jb_appliance_council",
        "readOnly": False,
        "description": "Run a multi-seat Council deliberation through /v1/brain/council on the JakeBrain Appliance.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {"type": "string"},
                "seats": {"type": "array", "items": {"type": "string"}},
                "mode": {"type": "string"},
                "allow_live_llm": {"type": "boolean"},
                "record_exemplar": {"type": "boolean"},
                "endpoint": {"type": "string"},
            },
            "required": ["question"],
        },
    },
    {
        "name": "jb_appliance_cluster",
        "readOnly": True,
        "description": "Inspect Dedicated JakeBrain Appliance cluster topology and node health via /v1/brain/cluster.",
        "inputSchema": {
            "type": "object",
            "properties": {"endpoint": {"type": "string"}},
            "required": [],
        },
    },
]


def run_mcp_stdio() -> int:
    """Strict MCP 2 (2026-07-28) BAMA-compliant stdio JSON-RPC MCP server."""
    PROTO = "2026-07-28"
    META_VER = "io.modelcontextprotocol/protocolVersion"
    META_INFO = "io.modelcontextprotocol/serverInfo"
    SINFO = {"name": "jakebrain-cli", "version": "60.0.0"}
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            print(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}), flush=True)
            continue
        if not isinstance(req, dict) or "id" not in req:
            continue
        method = req.get("method", "")
        req_id = req.get("id")
        params = req.get("params") or {}
        if not isinstance(params, dict):
            params = {}
        if method == "initialize":
            print(json.dumps({
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {
                    "code": -32022,
                    "message": "Legacy initialize handshake is not supported; use MCP 2 (2026-07-28) server/discover and per-request _meta",
                    "data": {"supported": [PROTO], "requested": str(params.get("protocolVersion") or "initialize")},
                },
            }), flush=True)
            continue
        if method == "server/discover":
            resp = {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "supportedVersions": [PROTO],
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": SINFO,
                    "resultType": "complete",
                    "ttlMs": 300000,
                    "cacheScope": "public",
                    "_meta": {META_INFO: SINFO},
                },
            }
            print(json.dumps(resp), flush=True)
            continue
        meta = params.get("_meta") if isinstance(params.get("_meta"), dict) else {}
        req_ver = meta.get(META_VER)
        if req_ver != PROTO:
            print(json.dumps({
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {
                    "code": -32022,
                    "message": "Unsupported or missing MCP 2 protocol version",
                    "data": {"supported": [PROTO], "requested": str(req_ver or "")},
                },
            }), flush=True)
            continue
        if method == "tools/list":
            tools = [
                {
                    "name": c["name"].replace("-", "_"),
                    "description": c["description"],
                    "inputSchema": c["inputSchema"],
                    "annotations": {"readOnlyHint": bool(c.get("readOnly", False))},
                }
                for c in BAMA_COMMANDS_MANIFEST
            ]
            for c in APPLIANCE_MCP_TOOLS:
                tools.append(
                    {
                        "name": c["name"],
                        "description": c["description"],
                        "inputSchema": c["inputSchema"],
                        "annotations": {"readOnlyHint": bool(c.get("readOnly", False))},
                    }
                )
            tools = sorted(tools, key=lambda t: str(t.get("name", "")))
            print(json.dumps({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "tools": tools,
                    "resultType": "complete",
                    "ttlMs": 300000,
                    "cacheScope": "public",
                    "_meta": {META_INFO: SINFO},
                },
            }), flush=True)
        elif method == "tools/call":
            params = req.get("params") or {}
            raw_tname = str(params.get("name") or "").strip()
            tname = raw_tname.replace("_", "-")
            targs = params.get("arguments") or {}
            try:
                if raw_tname == "jb_appliance_health" or tname == "jb-appliance-health":
                    _, out = cmd_appliance("health", endpoint=targs.get("endpoint"))
                elif raw_tname == "jb_appliance_decide" or tname == "jb-appliance-decide":
                    _, out = cmd_appliance(
                        "decide",
                        endpoint=targs.get("endpoint"),
                        question=str(targs.get("question") or ""),
                        options=targs.get("options"),
                        level=str(targs.get("level") or "auto"),
                        domain=targs.get("domain"),
                    )
                elif raw_tname == "jb_appliance_exemplars_search" or tname == "jb-appliance-exemplars-search":
                    _, out = cmd_appliance(
                        "exemplars-search",
                        endpoint=targs.get("endpoint"),
                        query=str(targs.get("query") or ""),
                        domain=targs.get("domain"),
                        top_k=int(targs.get("top_k") or 4),
                    )
                elif raw_tname == "jb_appliance_pulse" or tname == "jb-appliance-pulse":
                    _, out = cmd_appliance(
                        "pulse",
                        endpoint=targs.get("endpoint"),
                        duties=targs.get("duties"),
                    )
                elif raw_tname == "jb_appliance_ingest" or tname == "jb-appliance-ingest":
                    _, out = cmd_appliance(
                        "ingest",
                        endpoint=targs.get("endpoint"),
                        text=str(targs.get("text") or targs.get("url_or_text") or ""),
                        source_type=str(targs.get("source_type") or "auto"),
                    )
                elif raw_tname == "jb_appliance_council" or tname == "jb-appliance-council":
                    _, out = cmd_appliance(
                        "council",
                        endpoint=targs.get("endpoint"),
                        question=str(targs.get("question") or ""),
                        seats=targs.get("seats"),
                        mode=str(targs.get("mode") or "full"),
                        allow_live_llm=bool(targs.get("allow_live_llm", True)),
                        record_exemplar=bool(targs.get("record_exemplar", False)),
                    )
                elif raw_tname == "jb_appliance_cluster" or tname == "jb-appliance-cluster":
                    _, out = cmd_appliance(
                        "cluster",
                        endpoint=targs.get("endpoint"),
                    )
                elif tname == "appliance":
                    _, out = cmd_appliance(
                        action=str(targs.get("action") or "health"),
                        endpoint=targs.get("endpoint"),
                        question=str(targs.get("question") or ""),
                        options=targs.get("options"),
                        level=str(targs.get("level") or "auto"),
                        domain=targs.get("domain"),
                        query=str(targs.get("query") or ""),
                        top_k=int(targs.get("top_k") or 4),
                        text=str(targs.get("text") or targs.get("url_or_text") or ""),
                        source_type=str(targs.get("source_type") or "auto"),
                        allow_ssh=bool(targs.get("allow_ssh", False)),
                        duties=targs.get("duties"),
                        seats=targs.get("seats"),
                        mode=str(targs.get("mode") or "full"),
                        allow_live_llm=bool(targs.get("allow_live_llm", True)),
                        record_exemplar=bool(targs.get("record_exemplar", False)),
                    )
                else:
                    with JakeBrainState() as st:
                        if tname == "status":
                            _, out = cmd_status(st)
                        elif tname == "doctor":
                            _, out = cmd_doctor(st)
                        elif tname == "hydrate":
                            _, out = cmd_hydrate(st, query=str(targs.get("query") or ""), limit=int(targs.get("limit") or 8))
                        elif tname == "scrape":
                            u = targs.get("url")
                            _, out = cmd_scrape(
                                st,
                                urls=[u] if u else [],
                                backend=str(targs.get("backend") or "auto"),
                                feed=bool(targs.get("feed", False)),
                                probe=bool(targs.get("probe", False)),
                                ingest=bool(targs.get("ingest", False)),
                            )
                        elif tname == "recall":
                            _, out = cmd_recall(
                                st,
                                action=str(targs.get("action") or "health"),
                                query=str(targs.get("query") or ""),
                                card_id=str(targs.get("card_id") or ""),
                                limit=int(targs.get("limit") or 10),
                            )
                        elif tname == "consensus":
                            _, out = cmd_consensus(
                                st,
                                action=str(targs.get("action") or "health"),
                                query=str(targs.get("query") or ""),
                                paper_id=str(targs.get("paper_id") or ""),
                                limit=int(targs.get("limit") or 10),
                            )
                        elif tname == "notebooklm":
                            _, out = cmd_notebooklm(
                                st,
                                action=str(targs.get("action") or "health"),
                                notebook_id=str(targs.get("notebook_id") or "6584b266"),
                                title=str(targs.get("title") or ""),
                                query=str(targs.get("query") or ""),
                                export_path=str(targs.get("path") or ""),
                            )
                        elif tname == "libraries":
                            _, out = cmd_libraries(
                                st,
                                action=str(targs.get("action") or "sources"),
                                query=str(targs.get("query") or ""),
                                sources_csv=str(targs.get("sources") or ""),
                                limit=int(targs.get("limit") or 3),
                                ingest=bool(targs.get("ingest", False)),
                            )
                        elif tname == "databases":
                            _, out = cmd_databases(
                                st,
                                action=str(targs.get("action") or "list"),
                                query=str(targs.get("query") or ""),
                                databases_csv=str(targs.get("databases") or ""),
                                limit=int(targs.get("limit") or 3),
                                ingest=bool(targs.get("ingest", False)),
                            )
                        elif tname == "intel":
                            _, out = cmd_intel(
                                st,
                                action=str(targs.get("action") or "health"),
                                query=str(targs.get("query") or ""),
                                lanes_csv=str(targs.get("lanes") or ""),
                                limit=int(targs.get("limit") or 3),
                                ingest=bool(targs.get("ingest", False)),
                                compile_notebooklm=bool(targs.get("compile_notebooklm", False)),
                                brief=bool(targs.get("brief", False)),
                            )
                        elif tname == "v60":
                            _, out = cmd_v60(
                                st,
                                action=str(targs.get("action") or "status"),
                                **{k: v for k, v in targs.items() if k != "action"},
                            )
                        else:
                            out = {"ok": False, "error": f"Direct CLI execution recommended for tool {tname}"}
            except Exception as exc:
                out = {"ok": False, "error": str(exc)}
            print(
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {
                            "content": [{"type": "text", "text": json.dumps(out, default=str)}],
                            "isError": bool(isinstance(out, dict) and out.get("ok") is False),
                            "resultType": "complete",
                            "_meta": {META_INFO: SINFO},
                        },
                    }
                ),
                flush=True,
            )
        else:
            print(json.dumps({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}), flush=True)
    return EXIT_OK


# ----------------------------------------------------------------------
# Argument Parser
# ----------------------------------------------------------------------
def build_parser() -> SilentArgumentParser:
    parser = SilentArgumentParser(prog="jakebrain_cli.py", description="JakeBrain Durable Runtime Agent CLI.")
    sub = parser.add_subparsers(dest="subcommand")

    # help & mcp
    sub.add_parser("help", help="List CLI commands and JSON schemas.")
    sub.add_parser("mcp", help="Run stdio JSON-RPC MCP server.")

    # boot
    p_boot = sub.add_parser("boot", help="Run Codex-parity session boot.")
    p_boot.add_argument("--agent", default="aside", help="Caller agent identifier (default: aside).")
    p_boot.add_argument("--query", default="", help="Optional topic query for initial heuristic hydration.")

    # status
    sub.add_parser("status", help="Show live 4-tier memory counts and daemon status.")

    # hydrate
    p_hyd = sub.add_parser("hydrate", help="Stage-1 context hydration across all tiers.")
    p_hyd.add_argument("--query", required=True, help="Search query for hydration.")
    p_hyd.add_argument("--limit", type=int, default=8, help="Max items per tier (default: 8).")

    # checkpoint
    p_cp = sub.add_parser("checkpoint", help="Save task checkpoint.")
    p_cp.add_argument("--task-id", required=True)
    p_cp.add_argument("--step", type=int, required=True, help="Step 1..95")
    p_cp.add_argument("--stage", type=int, required=True, help="Stage 1..8")
    p_cp.add_argument("--status", required=True)
    p_cp.add_argument("--title", default="")
    p_cp.add_argument("--owner", default="Jake")
    p_cp.add_argument("--dag-json", default="{}")
    p_cp.add_argument("--context-json", default="{}")
    p_cp.add_argument("--last-error", default=None)

    # resume
    p_res = sub.add_parser("resume", help="Resume task checkpoint.")
    p_res.add_argument("--task-id", default=None)
    p_res.add_argument("--latest", action="store_true")

    # graveyard
    p_gy = sub.add_parser("graveyard", help="Manage Graveyard Ledger (add|search|list).")
    gy_sub = p_gy.add_subparsers(dest="gy_action")

    p_gy_add = gy_sub.add_parser("add")
    p_gy_add.add_argument("--approach", required=True)
    p_gy_add.add_argument("--reason", "--failure-reason", dest="reason", required=True)
    p_gy_add.add_argument("--root-cause", required=True)
    p_gy_add.add_argument("--rule", "--never-repeat-rule", dest="rule", required=True)
    p_gy_add.add_argument("--fingerprint", default=None)

    p_gy_search = gy_sub.add_parser("search")
    p_gy_search.add_argument("--query", default="")
    p_gy_search.add_argument("--limit", type=int, default=10)

    p_gy_list = gy_sub.add_parser("list")
    p_gy_list.add_argument("--limit", type=int, default=20)

    # learn
    p_learn = sub.add_parser("learn", help="Record structured postmortem heuristic.")
    p_learn.add_argument("--kind", required=True, help="correction | error | failure")
    p_learn.add_argument("--summary", required=True)
    p_learn.add_argument("--root-cause", required=True)
    p_learn.add_argument("--rule", required=True)
    p_learn.add_argument("--category", default=None)
    p_learn.add_argument("--trigger", default=None)
    p_learn.add_argument("--source", default="cli")

    # handoff-to-owen
    p_ho = sub.add_parser("handoff-to-owen", help="Stage validated contract in jake_to_owen_queue.")
    p_ho.add_argument("--task-id", required=True)
    p_ho.add_argument("--type", dest="contract_type", required=True, help="Intent|Plan|Delegation|Verification|Consolidation")
    p_ho.add_argument("--summary", required=True)
    p_ho.add_argument("--priority", type=int, default=5)
    p_ho.add_argument("--details-json", default="{}")
    p_ho.add_argument("--send", action="store_true", help="Requires --approved-token matching Gate-D SHA-256.")
    p_ho.add_argument("--approved-token", default=None)

    # owen-sync
    p_os = sub.add_parser("owen-sync", help="Read-only status & inbox sync into owen_to_jake_telemetry.")
    p_os.add_argument("--limit", type=int, default=20)

    # heal
    p_heal = sub.add_parser("heal", help="Run SelfHealer health probes and DLQ check.")
    heal_grp = p_heal.add_mutually_exclusive_group()
    heal_grp.add_argument("--dry-run", action="store_true", default=True)
    heal_grp.add_argument("--yes", action="store_true", help="Apply safe inward cleanup & DLQ replay.")

    # council-brief
    p_cb = sub.add_parser("council-brief", help="Build frozen Council/Roast red-team brief.")
    p_cb.add_argument("--question", required=True)
    p_cb.add_argument("--mode", default="hybrid", help="council | roast | hybrid")
    p_cb.add_argument("--options", default=None, help="Pipe-delimited options e.g. 'A:Ship|B:Wait'")
    p_cb.add_argument("--seats", default=None, help="Comma-separated seat filter")
    p_cb.add_argument("--constraints", default=None, help="Pipe-delimited constraints")

    # ladder (v22..v30 90-layer engine orchestrator)
    p_lad = sub.add_parser("ladder", help="Run v22-v30 90-layer ladder commands (inventory|check|scenario|test|run).")
    p_lad.add_argument("ladder_action", choices=["inventory", "check", "scenario", "test", "run"])
    p_lad.add_argument("--version", dest="ladder_version", default="v30")
    p_lad.add_argument("--layer", dest="ladder_layer", default=None)
    p_lad.add_argument("--payload", dest="ladder_payload", default=None)
    p_lad.add_argument("--strict-v30", action="store_true", default=False)

    # appliance (Dedicated Brain Computer :18890 failover client)
    p_app = sub.add_parser(
        "appliance",
        help="Call Dedicated JakeBrain Appliance (:18890) with automatic failover (health|organs|models|decide|exemplars-search|pulse|qnap-sync|ingest|council|cluster).",
    )
    p_app.add_argument(
        "appliance_action",
        choices=["health", "organs", "models", "decide", "exemplars-search", "pulse", "qnap-sync", "ingest", "council", "cluster"],
    )
    p_app.add_argument("--endpoint", default=None, help="Explicit appliance base URL (prepended to failover cascade).")
    p_app.add_argument("--question", default="", help="Decision or deliberation question (for decide / council).")
    p_app.add_argument("--options", default="", help="Comma- or pipe-separated options (for decide).")
    p_app.add_argument("--level", default="auto", help="Reasoning level: auto|L0|L1|L2|L3|L4 (for decide).")
    p_app.add_argument("--domain", default=None, help="Optional domain tag (for decide / exemplars-search).")
    p_app.add_argument("--query", default="", help="Search query (for exemplars-search).")
    p_app.add_argument("--top-k", dest="top_k", type=int, default=4, help="Max results (for exemplars-search).")
    p_app.add_argument("--text", "--url-or-text", dest="text", default="", help="URL or text payload (for ingest).")
    p_app.add_argument("--source-type", dest="source_type", default="auto", help="auto|url|rss|html|text (for ingest).")
    p_app.add_argument("--allow-ssh", dest="allow_ssh", action="store_true", default=False, help="Allow SSH sync to QNAP (for qnap-sync).")
    p_app.add_argument("--duties", default="", help="Optional comma-separated duty IDs (for pulse).")
    p_app.add_argument("--seats", default="", help="Optional comma-separated seat IDs (for council).")
    p_app.add_argument("--mode", default="full", help="Council mode: full|fast|roast|hybrid (for council).")
    p_app.add_argument("--no-live-llm", dest="no_live_llm", action="store_true", default=False, help="Disable live LLM calls (for council).")
    p_app.add_argument("--record-exemplar", dest="record_exemplar", action="store_true", default=False, help="Record council outcome as exemplar.")

    # scrape
    p_sc = sub.add_parser("scrape", help="Scrape URLs, RSS/Atom feeds, or YouTube videos into JakeBrain.")
    p_sc.add_argument("--url", action="append", default=[], help="URL to scrape (repeatable).")
    p_sc.add_argument("--backend", default="auto", choices=["auto", "stdlib", "firecrawl", "decodo", "ytdlp", "rss"])
    p_sc.add_argument("--feed", action="store_true", help="Parse URL as RSS/Atom feed.")
    p_sc.add_argument("--probe", action="store_true", help="Probe available scraper backends.")
    p_sc.add_argument("--no-robots", action="store_true", help="Ignore robots.txt.")
    p_sc.add_argument("--ingest", action="store_true", help="Ingest scraped content into JakeBrain SQLite.")
    p_sc.add_argument("--tags", default="", help="Comma-separated tags for ingestion.")
    p_sc.add_argument("--limit", type=int, default=20)

    # recall (app.recall.it)
    p_rc = sub.add_parser("recall", help="Direct connector to app.recall.it + local mirror (health|search|get|cards|sync).")
    p_rc.add_argument("recall_action", choices=["health", "search", "get", "cards", "sync"])
    p_rc.add_argument("--query", default="")
    p_rc.add_argument("--card-id", dest="card_id", default="")
    p_rc.add_argument("--tag", default=None)
    p_rc.add_argument("--since", default=None)
    p_rc.add_argument("--mode", default="focused")
    p_rc.add_argument("--limit", type=int, default=10)

    # consensus (consensus.app)
    p_co = sub.add_parser("consensus", help="Direct connector to consensus.app peer-reviewed research (health|search|full-text|threads|sync).")
    p_co.add_argument("consensus_action", choices=["health", "search", "full-text", "threads", "sync"])
    p_co.add_argument("--query", default="")
    p_co.add_argument("--paper-id", dest="paper_id", default="")
    p_co.add_argument("--year-min", dest="year_min", type=int, default=None)
    p_co.add_argument("--limit", type=int, default=10)

    # notebooklm (Google NotebookLM)
    p_nb = sub.add_parser("notebooklm", help="Google NotebookLM registry, source-pack compiler & export ingest (health|list|packs|register|build-pack|ingest).")
    p_nb.add_argument("notebooklm_action", choices=["health", "list", "packs", "register", "build-pack", "ingest"])
    p_nb.add_argument("--notebook-id", dest="notebook_id", default="6584b266")
    p_nb.add_argument("--title", default="")
    p_nb.add_argument("--url", default="")
    p_nb.add_argument("--topic", default="")
    p_nb.add_argument("--query", default="")
    p_nb.add_argument("--path", dest="export_path", default="")
    p_nb.add_argument("--export-kind", dest="export_kind", default="briefing_doc")
    p_nb.add_argument("--limit", type=int, default=20)

    # libraries (8 World Libraries)
    p_wl = sub.add_parser("libraries", help="Federated search across 8 open world libraries (sources|search).")
    p_wl.add_argument("libraries_action", choices=["sources", "search"])
    p_wl.add_argument("--query", default="")
    p_wl.add_argument("--sources", default="", help="Comma-separated library names.")
    p_wl.add_argument("--limit", type=int, default=3)
    p_wl.add_argument("--ingest", action="store_true")

    # databases (7 World Databases)
    p_wd = sub.add_parser("databases", help="Federated queries across 7 structured world databases (list|query).")
    p_wd.add_argument("databases_action", choices=["list", "query"])
    p_wd.add_argument("--query", default="")
    p_wd.add_argument("--databases", default="", help="Comma-separated database names.")
    p_wd.add_argument("--limit", type=int, default=3)
    p_wd.add_argument("--ingest", action="store_true")

    # intel (Unified KnowledgeIntelBus)
    p_in = sub.add_parser("intel", help="Unified KnowledgeIntelBus across Recall, Consensus, World Libraries, World DBs, Scraper & NotebookLM (health|search).")
    p_in.add_argument("intel_action", choices=["health", "search"])
    p_in.add_argument("--query", default="")
    p_in.add_argument("--lanes", default="", help="Comma-separated lanes: recall,consensus,libraries,databases,jakebrain")
    p_in.add_argument("--limit", type=int, default=3, help="Max items per source/lane (default: 3).")
    p_in.add_argument("--ingest", action="store_true")
    p_in.add_argument("--compile-notebooklm", dest="compile_notebooklm", action="store_true")
    p_in.add_argument("--notebook-id", dest="notebook_id", default="6584b266")
    p_in.add_argument("--brief", action="store_true", help="Include synthesized markdown Intelligence Brief.")

    # v60 (Outcome Spine, Commercial Loop, Replay Pruner, MiroFish, Obsidian, Daily Cycle)
    p_v60 = sub.add_parser(
        "v60",
        help="JakeBrain v60 Outcome Spine, Commercial Loop, Replay Pruner, MiroFish Impact Simulator, Obsidian Sync & Daily Cycle.",
    )
    p_v60.add_argument(
        "v60_action",
        choices=[
            "status", "predict", "resolve", "diff", "scorecard",
            "prefilter", "deal", "deal-move", "commercial-scorecard",
            "freeze-baseline", "prune-audit",
            "mirofish-health", "mirofish-predict",
            "obsidian-sync", "obsidian-search", "daily-cycle",
        ],
    )
    p_v60.add_argument("--action-class", dest="action_class", default="")
    p_v60.add_argument("--claim", default="")
    p_v60.add_argument("--p-jake", dest="p_jake", type=float, default=0.5)
    p_v60.add_argument("--deadline", default="")
    p_v60.add_argument("--source", default="manual")
    p_v60.add_argument("--decision-id", dest="decision_id", default="")
    p_v60.add_argument("--outcome", type=int, default=None)
    p_v60.add_argument("--grader", default="mike")
    p_v60.add_argument("--notes", default="")
    p_v60.add_argument("--draft", default="")
    p_v60.add_argument("--exact-text", dest="exact_text", default="")
    p_v60.add_argument("--tag", default="")
    p_v60.add_argument("--rejected", action="store_true")
    p_v60.add_argument("--days", type=int, default=None)
    p_v60.add_argument("--min-rows", dest="min_rows", type=int, default=10)
    p_v60.add_argument("--text", default="")
    p_v60.add_argument("--prospect", default="")
    p_v60.add_argument("--company", default="")
    p_v60.add_argument("--channel", default="email")
    p_v60.add_argument("--offer", default="client-relay-247")
    p_v60.add_argument("--template-id", dest="template_id", default="default")
    p_v60.add_argument("--deal-id", dest="deal_id", default="")
    p_v60.add_argument("--state", dest="new_state", default="")
    p_v60.add_argument("--hash", dest="exact_hash", default="")
    p_v60.add_argument("--amount", type=float, default=None)
    p_v60.add_argument("--name", default="")
    p_v60.add_argument("--title", default="")
    p_v60.add_argument("--proposal", default="")
    p_v60.add_argument("--audience", default="B2B buyers in Denver")
    p_v60.add_argument("--impact", default="Positive qualified engagement")
    p_v60.add_argument("--max-rounds", dest="max_rounds", type=int, default=15)
    p_v60.add_argument("--local-only", dest="local_only", action="store_true")
    p_v60.add_argument("--register", action="store_true")
    p_v60.add_argument("--export-only", dest="export_only", action="store_true")
    p_v60.add_argument("--query", default="")
    p_v60.add_argument("--limit", type=int, default=10)

    # doctor
    sub.add_parser("doctor", help="Run full self-diagnostic.")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    raw_args = list(argv if argv is not None else sys.argv[1:])
    as_json = False
    filtered_args: List[str] = []
    for tok in raw_args:
        if tok == "--json":
            as_json = True
        else:
            filtered_args.append(tok)

    if not filtered_args:
        _emit_error("USAGE_ERROR", "subcommand required (try: help, boot, status, doctor)", as_json)
        return EXIT_USAGE

    parser = build_parser()
    try:
        args = parser.parse_args(filtered_args)
    except CLIUsageError as exc:
        _emit_error("USAGE_ERROR", str(exc), as_json)
        return EXIT_USAGE

    cmd = args.subcommand
    if cmd == "mcp":
        return run_mcp_stdio()

    if cmd == "help":
        manifest = {"name": "jakebrain_cli", "version": "60.0.0", "commands": BAMA_COMMANDS_MANIFEST}
        if as_json:
            print(json.dumps(manifest, indent=2, ensure_ascii=False))
        else:
            print("JakeBrain Agent CLI commands:")
            for c in BAMA_COMMANDS_MANIFEST:
                print(f"  {c['name']:18s} {c['description']}")
        return EXIT_OK

    try:
        if cmd == "appliance":
            code, out = cmd_appliance(
                action=args.appliance_action,
                endpoint=args.endpoint,
                question=args.question,
                options=args.options,
                level=args.level,
                domain=args.domain,
                query=args.query,
                top_k=args.top_k,
                text=args.text,
                source_type=args.source_type,
                allow_ssh=bool(args.allow_ssh),
                duties=args.duties,
                seats=args.seats,
                mode=args.mode,
                allow_live_llm=not bool(args.no_live_llm),
                record_exemplar=bool(args.record_exemplar),
            )
            _emit(
                out,
                as_json,
                lambda p: f"JAKEBRAIN APPLIANCE [{p.get('command')}] endpoint={p.get('endpoint_used')} ok={p.get('ok')}",
            )
            return code

        with JakeBrainState() as state:
            if cmd == "boot":
                code, out = cmd_boot(state, agent=args.agent, query=args.query)
                _emit(
                    out,
                    as_json,
                    lambda p: (
                        f"JAKEBRAIN BOOT [{p['agent']}] @ {p['booted_at']} | "
                        f"capacity={p['capacity']['verdict']} | "
                        f"owen_ok={p['owen_bridge']['ok']} | "
                        f"seats={p['council_roster']['total_seats']} | "
                        f"heuristics={len(p['hydration']['top_heuristics'])}"
                        + (f"\nPUSHBACK: {p['capacity']['pushback_message']}" if p["capacity"]["pushback_message"] else "")
                    ),
                )
                return code

            if cmd == "status":
                code, out = cmd_status(state)
                _emit(
                    out,
                    as_json,
                    lambda p: (
                        f"JAKEBRAIN STATUS | journal={p['memory_tiers']['journal_mode']} | "
                        f"active_tasks={len(p['active_tasks'])} | "
                        f"owen_staged={p['owen_queue_staged']} | "
                        f"heuristics={p['learned_heuristics_count']} | "
                        f"seats={p['council_roster']['total_seats']}"
                    ),
                )
                return code

            if cmd == "hydrate":
                code, out = cmd_hydrate(state, query=args.query, limit=args.limit)
                _emit(out, as_json, lambda p: f"Hydrated for {p['query']!r}: {p['summary_counts']}")
                return code

            if cmd == "checkpoint":
                code, out = cmd_checkpoint(
                    state,
                    task_id=args.task_id,
                    step=args.step,
                    stage=args.stage,
                    status=args.status,
                    title=args.title,
                    owner=args.owner,
                    dag_json=args.dag_json,
                    context_json=args.context_json,
                    last_error=args.last_error,
                )
                _emit(
                    out,
                    as_json,
                    lambda p: f"Saved checkpoint {p['checkpoint']['task_id']} step={p['checkpoint']['current_step']} stage={p['checkpoint']['stage']}",
                )
                return code

            if cmd == "resume":
                code, out = cmd_resume(state, task_id=args.task_id, latest=args.latest)
                _emit(
                    out,
                    as_json,
                    lambda p: f"Resumed {p['checkpoint']['task_id']} at step={p['checkpoint']['current_step']} ({p['checkpoint']['status']})",
                )
                return code

            if cmd == "graveyard":
                if not args.gy_action:
                    raise CLIUsageError("graveyard requires subcommand: add | search | list")
                code, out = cmd_graveyard(
                    state,
                    action=args.gy_action,
                    approach=getattr(args, "approach", ""),
                    reason=getattr(args, "reason", ""),
                    root_cause=getattr(args, "root_cause", ""),
                    rule=getattr(args, "rule", ""),
                    fingerprint=getattr(args, "fingerprint", None),
                    query=getattr(args, "query", ""),
                    limit=getattr(args, "limit", 10),
                )
                _emit(out, as_json)
                return code

            if cmd == "learn":
                code, out = cmd_learn(
                    state,
                    kind=args.kind,
                    summary=args.summary,
                    root_cause=args.root_cause,
                    rule=args.rule,
                    category=args.category,
                    trigger=args.trigger,
                    source=args.source,
                )
                _emit(out, as_json, lambda p: f"Learned heuristic {p['heuristic']['id']} -> {p['rules_path']}")
                return code

            if cmd == "handoff-to-owen":
                code, out = cmd_handoff_to_owen(
                    state,
                    task_id=args.task_id,
                    contract_type=args.contract_type,
                    summary=args.summary,
                    priority=args.priority,
                    details_json=args.details_json,
                    send=args.send,
                    approved_token=args.approved_token,
                )
                _emit(
                    out,
                    as_json,
                    lambda p: f"Staged Owen contract ({args.contract_type}) for {args.task_id} [gate_d={p.get('gate_d')}]",
                )
                return code

            if cmd == "owen-sync":
                code, out = cmd_owen_sync(state, limit=args.limit)
                _emit(out, as_json, lambda p: f"Owen sync ok={p['ok']} synced={p['synced_count']}")
                return code

            if cmd == "heal":
                code, out = cmd_heal(state, apply_yes=bool(args.yes))
                _emit(out, as_json, lambda p: f"Heal cycle ok={p['ok']} dry_run={p['dry_run']} actions={p['actions_taken']}")
                return code

            if cmd == "council-brief":
                code, out = cmd_council_brief(
                    state,
                    question=args.question,
                    mode=args.mode,
                    options=args.options,
                    seats_csv=args.seats,
                    constraints_pipe=args.constraints,
                )
                _emit(out, as_json, lambda p: f"Compiled {p['mode']} brief {p['run_id']} across {p['seat_count']} seats")
                return code

            if cmd == "ladder":
                if not Path(LADDER_RUNNER_PATH).is_file():
                    raise CLINotFoundError(f"ladder_runner.py not found at {LADDER_RUNNER_PATH}")
                l_cmd = [sys.executable, LADDER_RUNNER_PATH]
                act = args.ladder_action
                if act == "inventory":
                    l_cmd.append("--inventory")
                elif act == "check":
                    l_cmd.append("--check-all")
                    if args.strict_v30:
                        l_cmd.append("--strict-v30")
                elif act == "scenario":
                    l_cmd.append("--run-scenario")
                elif act == "test":
                    l_cmd.extend(["--test-version", args.ladder_version])
                elif act == "run":
                    if not args.ladder_layer:
                        raise CLIUsageError("ladder run requires --version vXX --layer N")
                    l_cmd.extend(["--version", args.ladder_version, "--layer", str(args.ladder_layer)])
                    if args.ladder_payload is not None:
                        l_cmd.extend(["--payload", args.ladder_payload])
                if as_json:
                    l_cmd.append("--json")
                proc = subprocess.run(l_cmd, capture_output=True, text=True, timeout=60.0, check=False)
                if proc.stdout:
                    sys.stdout.write(proc.stdout)
                if proc.stderr:
                    sys.stderr.write(proc.stderr)
                return EXIT_OK if proc.returncode == 0 else EXIT_RUNTIME

            if cmd == "scrape":
                tags = [t.strip() for t in args.tags.split(",") if t.strip()] if args.tags else None
                code, out = cmd_scrape(
                    state,
                    urls=args.url,
                    backend=args.backend,
                    feed=bool(args.feed),
                    probe=bool(args.probe),
                    respect_robots=not bool(args.no_robots),
                    ingest=bool(args.ingest),
                    tags=tags,
                    limit=args.limit,
                )
                _emit(out, as_json, lambda p: f"JAKEBRAIN SCRAPE [{p.get('command')}] ok={p.get('ok', not p.get('error'))}")
                return code

            if cmd == "recall":
                code, out = cmd_recall(
                    state,
                    action=args.recall_action,
                    query=args.query,
                    card_id=args.card_id,
                    tag=args.tag,
                    since=args.since,
                    mode=args.mode,
                    limit=args.limit,
                )
                _emit(out, as_json, lambda p: f"JAKEBRAIN RECALL [{p.get('command')}] ok={p.get('ok')}")
                return code

            if cmd == "consensus":
                code, out = cmd_consensus(
                    state,
                    action=args.consensus_action,
                    query=args.query,
                    paper_id=args.paper_id,
                    year_min=args.year_min,
                    limit=args.limit,
                )
                _emit(out, as_json, lambda p: f"JAKEBRAIN CONSENSUS [{p.get('command')}] ok={p.get('ok')}")
                return code

            if cmd == "notebooklm":
                code, out = cmd_notebooklm(
                    state,
                    action=args.notebooklm_action,
                    notebook_id=args.notebook_id,
                    title=args.title,
                    url=args.url,
                    topic=args.topic,
                    query=args.query,
                    export_path=args.export_path,
                    export_kind=args.export_kind,
                    limit=args.limit,
                )
                _emit(out, as_json, lambda p: f"JAKEBRAIN NOTEBOOKLM [{p.get('command')}] ok={p.get('ok')}")
                return code

            if cmd == "libraries":
                code, out = cmd_libraries(
                    state,
                    action=args.libraries_action,
                    query=args.query,
                    sources_csv=args.sources,
                    limit=args.limit,
                    ingest=bool(args.ingest),
                )
                _emit(out, as_json, lambda p: f"JAKEBRAIN LIBRARIES [{p.get('command')}] ok={p.get('ok')} total={p.get('total_results', len(p.get('sources', [])))}")
                return code

            if cmd == "databases":
                code, out = cmd_databases(
                    state,
                    action=args.databases_action,
                    query=args.query,
                    databases_csv=args.databases,
                    limit=args.limit,
                    ingest=bool(args.ingest),
                )
                _emit(out, as_json, lambda p: f"JAKEBRAIN DATABASES [{p.get('command')}] ok={p.get('ok')} total={p.get('total_results', len(p.get('databases', [])))}")
                return code

            if cmd == "intel":
                code, out = cmd_intel(
                    state,
                    action=args.intel_action,
                    query=args.query,
                    lanes_csv=args.lanes,
                    limit=args.limit,
                    ingest=bool(args.ingest),
                    compile_notebooklm=bool(args.compile_notebooklm),
                    notebook_id=args.notebook_id,
                    brief=bool(args.brief),
                )
                _emit(out, as_json, lambda p: f"JAKEBRAIN INTEL [{p.get('command')}] ok={p.get('ok')} evidence={len(p.get('evidence', []))}")
                return code

            if cmd == "v60":
                code, out = cmd_v60(
                    state,
                    action=args.v60_action,
                    action_class=args.action_class,
                    claim=args.claim,
                    p_jake=args.p_jake,
                    deadline=args.deadline,
                    source=args.source,
                    decision_id=args.decision_id,
                    outcome=args.outcome,
                    grader=args.grader,
                    notes=args.notes,
                    draft=args.draft,
                    exact_text=args.exact_text,
                    tag=args.tag,
                    rejected=bool(args.rejected),
                    days=args.days,
                    min_rows=args.min_rows,
                    text=args.text,
                    prospect=args.prospect,
                    company=args.company,
                    channel=args.channel,
                    offer=args.offer,
                    template_id=args.template_id,
                    deal_id=args.deal_id,
                    new_state=args.new_state,
                    exact_hash=args.exact_hash,
                    amount=args.amount,
                    name=args.name,
                    title=args.title,
                    proposal=args.proposal,
                    audience=args.audience,
                    impact=args.impact,
                    max_rounds=args.max_rounds,
                    local_only=bool(args.local_only),
                    register=bool(args.register),
                    export_only=bool(args.export_only),
                    query=args.query,
                    limit=args.limit,
                )
                _emit(out, as_json, lambda p: f"JAKEBRAIN v60 [{p.get('command')}] ok={p.get('ok')}")
                return code

            if cmd == "doctor":
                code, out = cmd_doctor(state)
                _emit(
                    out,
                    as_json,
                    lambda p: f"JAKEBRAIN DOCTOR: {'PASS' if p['ok'] else 'FAIL'} (failed={p['failed_checks']})",
                )
                return code

            raise CLIUsageError(f"unknown subcommand: {cmd}")

    except CLIUsageError as exc:
        _emit_error("USAGE_ERROR", str(exc), as_json)
        return EXIT_USAGE
    except GateDBlockError as exc:
        _emit_error("GATE_D_BLOCKED", str(exc), as_json)
        return EXIT_POLICY
    except CLINotFoundError as exc:
        _emit_error("NOT_FOUND", str(exc), as_json)
        return EXIT_NOT_FOUND
    except Exception as exc:
        _emit_error("RUNTIME_ERROR", str(exc), as_json)
        return EXIT_RUNTIME


if __name__ == "__main__":
    sys.exit(main())
