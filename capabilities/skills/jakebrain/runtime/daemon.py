#!/usr/bin/env python3
"""JakeBrain Always-On Watchdog & Heartbeat Daemon (`com.jakebrain.daemon`).

Supports `--once` (single complete cycle, exits 0), `--loop --interval 60`
(continuous launchd service with graceful SIGTERM/SIGINT shutdown), and `--json`.
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional

_RUNTIME_DIR = Path(__file__).resolve().parent
if str(_RUNTIME_DIR) not in sys.path:
    sys.path.insert(0, str(_RUNTIME_DIR))

from owen_bridge import OwenBridge  # noqa: E402
from self_healer import SelfHealer  # noqa: E402
from state_engine import JakeBrainState, utc_now_iso  # noqa: E402

WAL_COMPACT_THRESHOLD_BYTES = 4 * 1024 * 1024  # 4 MiB


class GracefulStop:
    """Signal flag holder for clean launchd SIGTERM/SIGINT exits."""

    def __init__(self) -> None:
        self.stop_requested = False

    def request_stop(self, signum: int, _frame: Any) -> None:
        self.stop_requested = True


def run_watchdog_cycle(
    state: Optional[JakeBrainState] = None,
    wal_threshold_bytes: int = WAL_COMPACT_THRESHOLD_BYTES,
) -> Dict[str, Any]:
    """Execute one complete inward-only watchdog & heartbeat cycle."""
    own_state = state is None
    st = state if state is not None else JakeBrainState()
    t0 = time.monotonic()

    try:
        pid = os.getpid()
        st.update_heartbeat(
            service="jakebrain-daemon",
            status="running",
            details={"phase": "cycle_start"},
            pid=pid,
        )

        expired_pruned = st.prune_expired_working_memory()

        # 1. Inspect jake_to_owen_queue depth
        staged_items = st.list_jake_to_owen(status="staged", limit=200)
        all_queue_items = st.list_jake_to_owen(limit=200)
        queue_summary = {
            "staged_depth": len(staged_items),
            "total_sampled": len(all_queue_items),
            "failed_count": sum(1 for x in all_queue_items if x["status"] == "send_failed"),
        }

        # 2. Sync Owen bridge status & incoming telemetry (read-only)
        bridge = OwenBridge(st)
        owen_sync = bridge.sync_status()

        # 3. Run Self-Healer cycle in read-only dry-run mode
        healer = SelfHealer(st)
        heal_report = healer.heal_cycle(dry_run=True)

        # 4. Check SQLite WAL compaction threshold (passive, non-blocking)
        wal_path = Path(str(st.db_path) + "-wal")
        wal_bytes_before = wal_path.stat().st_size if wal_path.exists() else 0
        wal_compacted = False
        wal_checkpoint_result = None
        if wal_bytes_before >= wal_threshold_bytes:
            row = st.connect().execute("PRAGMA wal_checkpoint(PASSIVE);").fetchone()
            wal_compacted = True
            wal_checkpoint_result = list(row) if row is not None else None
        wal_bytes_after = wal_path.stat().st_size if wal_path.exists() else 0

        # 5. Refresh procedural skills inventory from disk
        skills_sync = st.refresh_procedural_skills_from_disk()

        duration_ms = round((time.monotonic() - t0) * 1000.0, 2)
        overall_ok = bool(heal_report.get("local_ok", heal_report.get("ok", False)))
        external_ok = bool(heal_report.get("external_ok", owen_sync.get("autark_rpc_live", False)))
        degraded_dependencies = list(heal_report.get("degraded_dependencies", []))
        if overall_ok and external_ok:
            hb_status = "healthy"
        elif overall_ok:
            hb_status = "degraded_external"
        else:
            hb_status = "degraded"

        cycle_summary = {
            "ok": overall_ok,
            "local_ok": overall_ok,
            "external_ok": external_ok,
            "degraded_dependencies": degraded_dependencies,
            "service": "jakebrain-daemon",
            "pid": pid,
            "ts": utc_now_iso(),
            "duration_ms": duration_ms,
            "expired_working_pruned": expired_pruned,
            "owen_queue": queue_summary,
            "owen_sync": {
                "ok": owen_sync["ok"],
                "autark_rpc_live": owen_sync["autark_rpc_live"],
                "checkpoint_seq": owen_sync["checkpoint_seq"],
                "synced_count": owen_sync["synced_count"],
            },
            "self_healer": {
                "ok": heal_report["ok"],
                "dlq_inspected": heal_report["dlq"]["inspected"],
                "open_breakers": [
                    b["target"] for b in heal_report["circuit_breakers"] if b["state"] != "CLOSED"
                ],
            },
            "wal": {
                "bytes_before": wal_bytes_before,
                "bytes_after": wal_bytes_after,
                "threshold_bytes": wal_threshold_bytes,
                "passive_checkpoint_ran": wal_compacted,
                "checkpoint_tuple": wal_checkpoint_result,
            },
            "procedural_skills_synced": skills_sync["synced"],
        }

        st.update_heartbeat(
            service="jakebrain-daemon",
            status=hb_status,
            details={
                "duration_ms": duration_ms,
                "staged_owen_depth": queue_summary["staged_depth"],
                "procedural_skills": skills_sync["synced"],
                "autark_rpc_live": owen_sync["autark_rpc_live"],
            },
            pid=pid,
        )
        st.append_event("daemon.watchdog_cycle", cycle_summary, actor="jakebrain-daemon")
        return cycle_summary
    finally:
        if own_state:
            st.close()


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="daemon.py",
        description="JakeBrain Always-On Watchdog & Heartbeat Service.",
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument("--once", action="store_true", help="Run a single watchdog cycle and exit 0.")
    mode_group.add_argument("--loop", action="store_true", help="Run continuously on --interval seconds.")
    parser.add_argument("--interval", type=float, default=60.0, help="Seconds between loop cycles (default: 60).")
    parser.add_argument("--max-cycles", type=int, default=0, help="Optional cycle cap for bounded loop testing.")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output.")
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    run_once = args.once or not args.loop
    interval = max(1.0, float(args.interval))

    if run_once:
        summary = run_watchdog_cycle()
        if args.json:
            print(json.dumps(summary, indent=2, ensure_ascii=False))
        else:
            print(
                f"[jakebrain-daemon] ok={summary['ok']} duration_ms={summary['duration_ms']} "
                f"staged_queue={summary['owen_queue']['staged_depth']} "
                f"skills={summary['procedural_skills_synced']}"
            )
        return 0

    stopper = GracefulStop()
    signal.signal(signal.SIGTERM, stopper.request_stop)
    signal.signal(signal.SIGINT, stopper.request_stop)

    cycles = 0
    while not stopper.stop_requested:
        summary = run_watchdog_cycle()
        cycles += 1
        if args.json:
            print(json.dumps(summary, ensure_ascii=False), flush=True)
        else:
            print(
                f"[jakebrain-daemon] cycle={cycles} ok={summary['ok']} "
                f"duration_ms={summary['duration_ms']}",
                flush=True,
            )
        if args.max_cycles and cycles >= args.max_cycles:
            break
        slept = 0.0
        while slept < interval and not stopper.stop_requested:
            step = min(0.5, interval - slept)
            time.sleep(step)
            slept += step

    with JakeBrainState() as st:
        st.update_heartbeat(
            service="jakebrain-daemon",
            status="stopped",
            details={"cycles_completed": cycles},
        )
        st.append_event("daemon.stopped", {"cycles_completed": cycles}, actor="jakebrain-daemon")
    return 0


if __name__ == "__main__":
    sys.exit(main())
