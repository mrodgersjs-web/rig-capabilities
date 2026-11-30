#!/usr/bin/env python3
"""JakeBrain Self-Healer: Circuit Breakers, Exponential Backoff, DLQ & Health Probes."""
from __future__ import annotations

import ast
import datetime as dt
import os
import random
import stat
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

_RUNTIME_DIR = Path(__file__).resolve().parent
if str(_RUNTIME_DIR) not in sys.path:
    sys.path.insert(0, str(_RUNTIME_DIR))

from state_engine import JakeBrainState, REQUIRED_TABLES, utc_now_iso  # noqa: E402

DEFAULT_MCP_SERVER_PATH = "/Users/rig128gb/Developer/jake-pai-mcp/server.py"
DEFAULT_OWEN_CLI_PATH = "/Users/rig128gb/.rig/bin/jake-owen"
DEFAULT_OWEN_TOKEN_PATH = "/Users/rig128gb/.rig/secrets/autark-jake-owen-token"
DEFAULT_WORKTREE_REPOS: Sequence[str] = ("/Users/rig128gb/Developer/jake-pai-mcp",)


def _parse_iso(ts: Optional[str]) -> Optional[dt.datetime]:
    if not ts:
        return None
    try:
        return dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except Exception:
        return None


def _pid_is_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False


class SelfHealer:
    """Autonomous health probes, circuit breaker state machine, and DLQ recovery."""

    BREAKER_STATES = ("CLOSED", "OPEN", "HALF_OPEN")

    def __init__(
        self,
        state: JakeBrainState,
        failure_threshold: int = 3,
        default_cooldown_sec: int = 60,
        mcp_server_path: str = DEFAULT_MCP_SERVER_PATH,
        owen_cli_path: str = DEFAULT_OWEN_CLI_PATH,
        owen_token_path: str = DEFAULT_OWEN_TOKEN_PATH,
        worktree_repos: Optional[Sequence[str]] = None,
    ) -> None:
        self.state = state
        self.failure_threshold = max(1, int(failure_threshold))
        self.default_cooldown_sec = max(1, int(default_cooldown_sec))
        self.mcp_server_path = Path(mcp_server_path)
        self.owen_cli_path = Path(owen_cli_path)
        self.owen_token_path = Path(owen_token_path)
        self.worktree_repos = list(worktree_repos) if worktree_repos is not None else list(DEFAULT_WORKTREE_REPOS)

    # ------------------------------------------------------------------
    # Exponential Backoff with Jitter
    # ------------------------------------------------------------------
    @staticmethod
    def compute_backoff(
        attempt: int,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        jitter_ratio: float = 0.25,
        seed: Optional[int] = None,
    ) -> float:
        """Compute bounded exponential backoff in seconds with symmetric jitter."""
        exp_step = max(0, int(attempt))
        raw = min(float(max_delay), float(base_delay) * (2.0 ** min(exp_step, 20)))
        rng = random.Random(seed) if seed is not None else random
        jitter_span = raw * max(0.0, min(1.0, float(jitter_ratio)))
        jittered = raw + rng.uniform(-jitter_span, jitter_span)
        return round(max(0.05, min(float(max_delay), jittered)), 4)

    # ------------------------------------------------------------------
    # Circuit Breaker: CLOSED -> OPEN -> HALF_OPEN -> CLOSED
    # ------------------------------------------------------------------
    def evaluate_breaker(self, target: str, now_dt: Optional[dt.datetime] = None) -> Dict[str, Any]:
        """Inspect breaker and transition OPEN -> HALF_OPEN if cooldown elapsed."""
        rec = self.state.get_circuit_breaker(target)
        if rec is None:
            return self.state.upsert_circuit_breaker(
                target=target,
                state="CLOSED",
                failure_count=0,
                opened_at=None,
                cooldown_sec=self.default_cooldown_sec,
                last_error=None,
            )
        if rec["state"] == "OPEN" and rec.get("opened_at"):
            opened_dt = _parse_iso(rec["opened_at"])
            ref_now = now_dt or dt.datetime.now(dt.timezone.utc)
            if opened_dt is not None:
                elapsed = (ref_now - opened_dt).total_seconds()
                if elapsed >= float(rec["cooldown_sec"]):
                    rec = self.state.upsert_circuit_breaker(
                        target=target,
                        state="HALF_OPEN",
                        failure_count=rec["failure_count"],
                        opened_at=rec["opened_at"],
                        cooldown_sec=rec["cooldown_sec"],
                        last_error=rec["last_error"],
                    )
                    self.state.append_event(
                        "circuit_breaker.half_open",
                        {"target": target, "elapsed_sec": round(elapsed, 2)},
                        actor="SelfHealer",
                    )
        return rec

    def allow_request(self, target: str, now_dt: Optional[dt.datetime] = None) -> bool:
        """Return True if calls are permitted (CLOSED or HALF_OPEN probe), False if OPEN."""
        rec = self.evaluate_breaker(target, now_dt=now_dt)
        return rec["state"] in ("CLOSED", "HALF_OPEN")

    def record_failure(
        self,
        target: str,
        error: str,
        threshold: Optional[int] = None,
        cooldown_sec: Optional[int] = None,
        now_iso: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Record target failure; trips CLOSED->OPEN at threshold or HALF_OPEN->OPEN immediately."""
        limit = int(threshold if threshold is not None else self.failure_threshold)
        cd = int(cooldown_sec if cooldown_sec is not None else self.default_cooldown_sec)
        cur = self.state.get_circuit_breaker(target)
        prev_state = cur["state"] if cur else "CLOSED"
        new_count = (int(cur["failure_count"]) if cur else 0) + 1
        ts = now_iso or utc_now_iso()

        if prev_state == "HALF_OPEN" or new_count >= limit:
            new_state = "OPEN"
            opened_at = ts
        else:
            new_state = "CLOSED"
            opened_at = cur["opened_at"] if cur else None

        updated = self.state.upsert_circuit_breaker(
            target=target,
            state=new_state,
            failure_count=new_count,
            opened_at=opened_at,
            cooldown_sec=cd,
            last_error=error[:500],
        )
        if new_state == "OPEN" and prev_state != "OPEN":
            self.state.append_event(
                "circuit_breaker.opened",
                {"target": target, "failure_count": new_count, "error": error[:240]},
                actor="SelfHealer",
            )
        return updated

    def record_success(self, target: str) -> Dict[str, Any]:
        """Record target probe success; closes HALF_OPEN/OPEN breaker and resets failures."""
        cur = self.state.get_circuit_breaker(target)
        prev_state = cur["state"] if cur else "CLOSED"
        cd = int(cur["cooldown_sec"]) if cur else self.default_cooldown_sec
        updated = self.state.upsert_circuit_breaker(
            target=target,
            state="CLOSED",
            failure_count=0,
            opened_at=None,
            cooldown_sec=cd,
            last_error=None,
        )
        if prev_state != "CLOSED":
            self.state.append_event(
                "circuit_breaker.closed",
                {"target": target, "previous_state": prev_state},
                actor="SelfHealer",
            )
        return updated

    # ------------------------------------------------------------------
    # Dead-Letter Queue Management
    # ------------------------------------------------------------------
    def enqueue_dlq(
        self,
        source_queue: str,
        item_id: str,
        payload: Dict[str, Any],
        error: str,
        retry_count: int = 0,
    ) -> Dict[str, Any]:
        return self.state.enqueue_dlq(
            source_queue=source_queue,
            item_id=item_id,
            payload=payload,
            error=error,
            retry_count=retry_count,
        )

    def replay_dlq(self, dry_run: bool = True, max_retries: int = 3, limit: int = 20) -> Dict[str, Any]:
        """Inspect or replay pending dead-letter queue items."""
        pending = self.state.list_dlq(status="pending", limit=limit)
        replayed_ids: List[int] = []
        exhausted_ids: List[int] = []
        planned_ids: List[int] = []

        for item in pending:
            dlq_id = int(item["id"])
            retries = int(item["retry_count"])
            if retries >= max_retries:
                exhausted_ids.append(dlq_id)
                if not dry_run:
                    self.state.update_dlq_status(dlq_id, status="exhausted", retry_count=retries)
                continue

            if dry_run:
                planned_ids.append(dlq_id)
                continue

            payload = item["payload"] if isinstance(item["payload"], dict) else {"raw": item["payload"]}
            if item["source_queue"] == "jake_to_owen_queue":
                q_id = payload.get("queue_id")
                updated = False
                if q_id is not None:
                    updated = self.state.update_jake_to_owen_status(int(q_id), status="staged", increment_attempts=True)
                if not updated:
                    self.state.enqueue_jake_to_owen(
                        task_id=str(payload.get("task_id") or item["item_id"]),
                        contract_type=str(payload.get("contract_type") or "Delegation"),
                        payload=payload,
                        status="staged",
                        priority=int(payload.get("priority") or 5),
                    )
            self.state.update_dlq_status(dlq_id, status="replayed", retry_count=retries + 1)
            replayed_ids.append(dlq_id)

        if not dry_run and (replayed_ids or exhausted_ids):
            self.state.append_event(
                "dlq.replay_completed",
                {"replayed": replayed_ids, "exhausted": exhausted_ids},
                actor="SelfHealer",
            )

        return {
            "dry_run": dry_run,
            "inspected": len(pending),
            "planned_replay_ids": planned_ids,
            "replayed_ids": replayed_ids,
            "exhausted_ids": exhausted_ids,
        }

    # ------------------------------------------------------------------
    # Health Probes
    # ------------------------------------------------------------------
    def probe_sqlite_wal(
        self,
        dry_run: bool = True,
        wal_checkpoint_bytes: int = 4 * 1024 * 1024,
    ) -> Dict[str, Any]:
        conn = self.state.connect()
        quick = conn.execute("PRAGMA quick_check;").fetchone()[0]
        jmode = str(conn.execute("PRAGMA journal_mode;").fetchone()[0]).lower()
        existing_tables = {
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type IN ('table', 'view')"
            ).fetchall()
        }
        missing_tables = [t for t in REQUIRED_TABLES if t not in existing_tables]
        wal_path = Path(str(self.state.db_path) + "-wal")
        wal_bytes = wal_path.stat().st_size if wal_path.exists() else 0
        checkpoint_ran = False
        if not dry_run and wal_bytes >= wal_checkpoint_bytes:
            conn.execute("PRAGMA wal_checkpoint(PASSIVE);")
            checkpoint_ran = True
            wal_bytes = wal_path.stat().st_size if wal_path.exists() else 0

        ok = quick == "ok" and jmode == "wal" and not missing_tables
        return {
            "ok": ok,
            "quick_check": quick,
            "journal_mode": jmode,
            "missing_tables": missing_tables,
            "wal_bytes": wal_bytes,
            "checkpoint_ran": checkpoint_ran,
        }

    def probe_stale_locks(self, dry_run: bool = True, max_age_sec: int = 900) -> Dict[str, Any]:
        now_ts = dt.datetime.now(dt.timezone.utc).timestamp()
        stale_files: List[str] = []
        removed_files: List[str] = []

        for lock_path in sorted(self.state.data_dir.glob("*.lock")):
            try:
                st = lock_path.stat()
            except OSError:
                continue
            age = now_ts - st.st_mtime
            dead_owner = False
            try:
                raw = lock_path.read_text(encoding="utf-8", errors="ignore").strip()
                if raw.isdigit():
                    dead_owner = not _pid_is_alive(int(raw))
            except OSError:
                pass

            if age >= max_age_sec or dead_owner:
                stale_files.append(str(lock_path))
                if not dry_run:
                    try:
                        lock_path.unlink()
                        removed_files.append(str(lock_path))
                    except OSError:
                        pass

        return {
            "ok": len(stale_files) == 0 or len(removed_files) == len(stale_files),
            "stale_locks": stale_files,
            "removed_locks": removed_files,
            "dry_run": dry_run,
        }

    def probe_jake_pai_mcp(self) -> Dict[str, Any]:
        exists = self.mcp_server_path.is_file()
        readable = os.access(str(self.mcp_server_path), os.R_OK) if exists else False
        syntax_ok = False
        size_bytes = 0
        syntax_error: Optional[str] = None

        if exists and readable:
            try:
                src = self.mcp_server_path.read_text(encoding="utf-8")
                size_bytes = len(src.encode("utf-8"))
                ast.parse(src, filename=str(self.mcp_server_path))
                syntax_ok = True
            except Exception as exc:
                syntax_error = str(exc)

        running_pids: List[int] = []
        try:
            proc = subprocess.run(
                ["/usr/bin/pgrep", "-f", "jake-pai-mcp"],
                capture_output=True,
                text=True,
                timeout=3.0,
                check=False,
            )
            if proc.returncode == 0:
                for ln in proc.stdout.splitlines():
                    ln = ln.strip()
                    if ln.isdigit() and int(ln) != os.getpid():
                        running_pids.append(int(ln))
        except Exception:
            pass

        ok = exists and readable and syntax_ok and size_bytes > 0
        return {
            "ok": ok,
            "server_path": str(self.mcp_server_path),
            "exists": exists,
            "readable": readable,
            "syntax_ok": syntax_ok,
            "size_bytes": size_bytes,
            "active_stdio_pids": running_pids,
            "error": syntax_error,
        }

    def probe_owen_bridge(self, timeout: float = 10.0, retries: int = 1) -> Dict[str, Any]:
        """Probe jake-owen CLI + token permissions (NEVER reading token value).

        Separates local configuration health (`local_config_ok`) from external
        Autark RPC reachability (`rpc_reachable`) so transient external RPC lag
        never poisons local daemon health while still surfacing degradation.
        """
        cli_exists = self.owen_cli_path.is_file()
        cli_exec = os.access(str(self.owen_cli_path), os.X_OK) if cli_exists else False

        token_exists = self.owen_token_path.is_file()
        token_mode: Optional[str] = None
        token_mode_ok = False
        if token_exists:
            st = self.owen_token_path.stat()
            imode = stat.S_IMODE(st.st_mode)
            token_mode = f"0{imode:03o}"
            token_mode_ok = imode == 0o600 and st.st_size > 0

        status_kv: Dict[str, str] = {}
        rc = -1
        err_msg: Optional[str] = None
        attempts = max(1, retries + 1)
        if cli_exists and cli_exec:
            for attempt in range(attempts):
                status_kv = {}
                err_msg = None
                try:
                    proc = subprocess.run(
                        [str(self.owen_cli_path), "status"],
                        capture_output=True,
                        text=True,
                        timeout=timeout,
                        check=False,
                    )
                    rc = proc.returncode
                    for ln in proc.stdout.splitlines():
                        if ":" in ln:
                            k, v = ln.split(":", 1)
                            status_kv[k.strip().lower()] = v.strip()
                    if rc == 0:
                        break
                    err_msg = (proc.stderr or proc.stdout).strip()[:240]
                except Exception as exc:
                    rc = -1
                    err_msg = str(exc)[:240]
                if attempt + 1 < attempts:
                    time.sleep(0.25)

        endpoint = status_kv.get("endpoint", "")
        chat_check = status_kv.get("chat check", "")
        rpc_reachable = (
            rc == 0
            and bool(endpoint)
            and "not running" not in endpoint.lower()
            and not chat_check.upper().startswith("FAILED")
        )
        local_config_ok = cli_exists and cli_exec and token_exists and token_mode_ok
        return {
            "ok": local_config_ok,
            "local_config_ok": local_config_ok,
            "cli_path": str(self.owen_cli_path),
            "cli_executable": cli_exec,
            "token_exists": token_exists,
            "token_mode": token_mode,
            "token_mode_0600": token_mode_ok,
            "status_exit_code": rc,
            "rpc_reachable": rpc_reachable,
            "endpoint": endpoint or "unknown",
            "checkpoint": status_kv.get("checkpoint", "0"),
            "error": err_msg,
        }

    def probe_orphan_worktrees(
        self,
        dry_run: bool = True,
        repo_roots: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        """Scan git repos for prunable/orphan worktrees; prune only when dry_run=False."""
        roots = list(repo_roots) if repo_roots is not None else self.worktree_repos
        scanned: List[str] = []
        orphans: List[Dict[str, str]] = []
        pruned_repos: List[str] = []

        for root_str in roots:
            root = Path(root_str)
            if not (root / ".git").exists():
                continue
            scanned.append(str(root))
            try:
                proc = subprocess.run(
                    ["/usr/bin/git", "-C", str(root), "worktree", "list", "--porcelain"],
                    capture_output=True,
                    text=True,
                    timeout=5.0,
                    check=False,
                )
                if proc.returncode != 0:
                    continue
                current_wt: Optional[str] = None
                prunable_reason: Optional[str] = None
                for ln in proc.stdout.splitlines() + [""]:
                    if not ln.strip():
                        if current_wt:
                            wt_exists = Path(current_wt).exists()
                            if prunable_reason is not None or not wt_exists:
                                orphans.append(
                                    {
                                        "repo": str(root),
                                        "worktree": current_wt,
                                        "reason": prunable_reason or "directory_missing",
                                    }
                                )
                        current_wt = None
                        prunable_reason = None
                        continue
                    if ln.startswith("worktree "):
                        current_wt = ln[len("worktree ") :].strip()
                    elif ln.startswith("prunable"):
                        prunable_reason = ln.strip()

                if not dry_run and any(o["repo"] == str(root) for o in orphans):
                    prune_proc = subprocess.run(
                        ["/usr/bin/git", "-C", str(root), "worktree", "prune"],
                        capture_output=True,
                        text=True,
                        timeout=5.0,
                        check=False,
                    )
                    if prune_proc.returncode == 0:
                        pruned_repos.append(str(root))
            except Exception:
                continue

        return {
            "ok": len(orphans) == 0 or len(pruned_repos) > 0,
            "dry_run": dry_run,
            "scanned_repos": scanned,
            "orphan_worktrees": orphans,
            "pruned_repos": pruned_repos,
        }

    # ------------------------------------------------------------------
    # Full Heal Cycle
    # ------------------------------------------------------------------
    def heal_cycle(self, dry_run: bool = True) -> Dict[str, Any]:
        """Run all health probes, update circuit breakers, and process DLQ."""
        wal = self.probe_sqlite_wal(dry_run=dry_run)
        locks = self.probe_stale_locks(dry_run=dry_run)
        mcp = self.probe_jake_pai_mcp()
        owen = self.probe_owen_bridge()
        worktrees = self.probe_orphan_worktrees(dry_run=dry_run)

        if wal["ok"]:
            self.record_success("sqlite_wal")
        else:
            self.record_failure("sqlite_wal", f"quick_check={wal['quick_check']} missing={wal['missing_tables']}")

        if mcp["ok"]:
            self.record_success("jake_pai_mcp")
        else:
            self.record_failure("jake_pai_mcp", str(mcp.get("error") or "mcp server check failed"))

        if owen["local_config_ok"]:
            self.record_success("owen_bridge")
        else:
            self.record_failure("owen_bridge", str(owen.get("error") or "owen cli/token check failed"))

        if owen["rpc_reachable"]:
            self.record_success("owen_autark_rpc")
        else:
            self.record_failure("owen_autark_rpc", str(owen.get("error") or "autark rpc unreachable"))

        dlq = self.replay_dlq(dry_run=dry_run)
        breakers = self.state.list_circuit_breakers()

        actions_taken: List[str] = []
        if wal.get("checkpoint_ran"):
            actions_taken.append("sqlite_wal_passive_checkpoint")
        if locks.get("removed_locks"):
            actions_taken.append(f"removed_{len(locks['removed_locks'])}_stale_locks")
        if worktrees.get("pruned_repos"):
            actions_taken.append(f"pruned_worktrees_{len(worktrees['pruned_repos'])}")
        if dlq.get("replayed_ids"):
            actions_taken.append(f"replayed_{len(dlq['replayed_ids'])}_dlq_items")

        local_ok = bool(wal["ok"] and mcp["ok"] and owen["local_config_ok"])
        external_ok = bool(owen["rpc_reachable"])
        degraded_dependencies = [] if external_ok else ["owen_autark_rpc"]
        overall_ok = local_ok
        report = {
            "ok": overall_ok,
            "local_ok": local_ok,
            "external_ok": external_ok,
            "degraded_dependencies": degraded_dependencies,
            "dry_run": dry_run,
            "ts": utc_now_iso(),
            "probes": {
                "sqlite_wal": wal,
                "stale_locks": locks,
                "jake_pai_mcp": mcp,
                "owen_bridge": owen,
                "orphan_worktrees": worktrees,
            },
            "dlq": dlq,
            "circuit_breakers": breakers,
            "actions_taken": actions_taken,
        }
        self.state.append_event(
            "self_healer.cycle",
            {
                "ok": overall_ok,
                "local_ok": local_ok,
                "external_ok": external_ok,
                "degraded_dependencies": degraded_dependencies,
                "dry_run": dry_run,
                "actions_taken": actions_taken,
            },
            actor="SelfHealer",
        )
        return report
