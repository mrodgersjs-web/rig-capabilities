"""JakeBrain v30 Autonomic Brain Pulse — 12 Regular Autonomic Brain Duties.

Pure Python 3.9+ stdlib implementation (zero pip dependencies).
Spec: skills/user/jakebrain/architecture/brain-organs-and-levels.json
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import math
import os
import shutil
import socket
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

try:
    from appliance.ingest_and_qnap import (
        JAKE_DIRECTION_KEYWORDS,
        QNAPColdVault,
        SensoryIngestor,
        _open_sqlite,
        fetch_live_forage_feeds,
        score_salience,
        screen_content_immune,
        sha256_text,
        utc_now_iso,
    )
except ImportError:
    from .ingest_and_qnap import (  # type: ignore
        JAKE_DIRECTION_KEYWORDS,
        QNAPColdVault,
        SensoryIngestor,
        _open_sqlite,
        fetch_live_forage_feeds,
        score_salience,
        screen_content_immune,
        sha256_text,
        utc_now_iso,
    )


JAKE_AGENT_ID = "ag_anb0q33b"
OWEN_AGENT_ID = "ag_1m73yrcknax6r8frz"
DEFAULT_KILL_REVIEW_DATE = "2026-12-06"
L1_TOKEN_BUDGET = 3000

DUTY_SPECS: List[Dict[str, Any]] = [
    {
        "id": "01_forage_sweep",
        "name": "Multi-Source Web, Feed & Fleet Telemetry Forage Sweep",
        "cadence": "every 15 minutes",
        "interval_sec": 900,
        "organ": "wernicke_broca",
        "reasoning_level": "L1",
        "description": "Polls configured seed feeds/URLs or staged forage queue via SensoryIngestor, admitting clean items and quarantining poisoned ones.",
    },
    {
        "id": "02_salience_filter",
        "name": "Salience Scoring, Dedup & Attention Triage",
        "cadence": "every 15 minutes",
        "interval_sec": 900,
        "organ": "thalamus",
        "reasoning_level": "L1",
        "description": "Scores recent ingested/episodic items by novelty * urgency * direction_alignment (JAKE_DIRECTION) and tags top signals.",
    },
    {
        "id": "03_synaptic_consolidate",
        "name": "Working-to-Episodic-to-Semantic Synaptic Consolidation",
        "cadence": "every 30 minutes",
        "interval_sec": 1800,
        "organ": "hippocampus",
        "reasoning_level": "L1",
        "description": "Promotes recurring high-salience working/ingested items into durable episodic and semantic facts in SQLite.",
    },
    {
        "id": "04_synaptic_prune",
        "name": "TTL Expiry, Low-Utility Decay & WAL Compaction",
        "cadence": "every 6 hours",
        "interval_sec": 21600,
        "organ": "default_mode_network",
        "reasoning_level": "L0",
        "description": "Applies Ebbinghaus time-decay to working scratchpad keys, deduplicates hashes, and checks L1 USER.md + MEMORY.md <= 3000 tokens.",
    },
    {
        "id": "05_exemplar_distill",
        "name": "Decision-by-Example Distillation & Nomic Embedding Backfill",
        "cadence": "every 2 hours",
        "interval_sec": 7200,
        "organ": "exemplar_cortex",
        "reasoning_level": "L2",
        "description": "Scans high-outcome episodic traces (>=0.85) to register candidate exemplars and logs failures (<0.35) into graveyard_ledger.",
    },
    {
        "id": "06_belief_reconcile",
        "name": "Bi-Temporal Contradiction Resolution & Claim Audit",
        "cadence": "every 4 hours",
        "interval_sec": 14400,
        "organ": "anterior_cingulate",
        "reasoning_level": "L2",
        "description": "Scans semantic entities for duplicate active keys and resolves temporal contradictions by valid_to stamping older rows.",
    },
    {
        "id": "07_rem_dream_replay",
        "name": "Nightly REM Counterfactual Replay & Kaizen Heuristic Mining",
        "cadence": "daily at 02:15 America/Denver",
        "interval_sec": 86400,
        "organ": "default_mode_network",
        "reasoning_level": "L2",
        "description": "Generates deterministic counterfactual pre-mortem simulations on active tasks/goals before 2026-12-06 kill-review and stores dream_insights.",
    },
    {
        "id": "08_predictive_coding",
        "name": "Morning Anticipatory Brief & Pre-Hydrated Context Cache",
        "cadence": "daily at 06:30 America/Denver",
        "interval_sec": 86400,
        "organ": "prefrontal_cortex",
        "reasoning_level": "L2",
        "description": "Forecasts approaching deadlines, stalled tasks (>5 days), or zero-harvest build streaks, writing proactive alerts to brain_alerts.",
    },
    {
        "id": "09_immune_patrol",
        "name": "Memory-Poisoning Sweep, Secret Hygiene & Hard-Floor Integrity Audit",
        "cadence": "every 30 minutes",
        "interval_sec": 1800,
        "organ": "amygdala",
        "reasoning_level": "L0",
        "description": "Scans recent ingested_corpus, working_memory, and exemplars for secret patterns (wfx_, sk-, ghp_) or prompt-injection payloads and quarantines hits.",
    },
    {
        "id": "10_homeostasis_governor",
        "name": "Thermal/RAM/GPU Homeostasis, Local Model Watchdog & Breaker Probe",
        "cadence": "every 60 seconds",
        "interval_sec": 60,
        "organ": "cerebellum",
        "reasoning_level": "L0",
        "description": "Samples host CPU load, disk free bytes, SQLite WAL size, and local port health (:18082, :1235, :18191), returning OPTIMAL | THROTTLE_BACKGROUND | CRITICAL.",
    },
    {
        "id": "11_qnap_cold_sync",
        "name": "Online SQLite Backup, Merkle Receipt Seal & QNAP ZFS Vault Sync",
        "cadence": "every 1 hour",
        "interval_sec": 3600,
        "organ": "corpus_callosum",
        "reasoning_level": "L0",
        "description": "Calls QNAPColdVault.sync_snapshot() using online SQLite .backup() and SHA-256 Merkle receipt.",
    },
    {
        "id": "12_circadian_owen_sync",
        "name": "Bidirectional Jake <-> Owen Queue Drain, rig96gb Verification & Cockpit Sync",
        "cadence": "every 5 minutes",
        "interval_sec": 300,
        "organ": "basal_ganglia",
        "reasoning_level": "L1",
        "description": "Summarizes brain pulse state, alerts, and top priorities into a compact <40-line circadian sync packet in circadian_briefs for Jake and Owen.",
    },
]

DUTY_MAP: Dict[str, Dict[str, Any]] = {d["id"]: d for d in DUTY_SPECS}


def _parse_iso(ts: Optional[str]) -> Optional[_dt.datetime]:
    if not ts:
        return None
    s = ts.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = _dt.datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=_dt.timezone.utc)
        return dt
    except ValueError:
        return None


def _probe_tcp_port(host: str, port: int, timeout: float = 0.15) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


class AutonomicBrainPulse:
    """Executes and records all 12 regular autonomic brain duties against state.db."""

    def __init__(self, db_path: str, role: Optional[str] = None) -> None:
        self.db_path = db_path
        self.role = (role or os.environ.get("JAKEBRAIN_ROLE", "")).strip() or "LOCAL_APPLIANCE"
        self.ingestor = SensoryIngestor(db_path)
        self._init_schema()
        self._handlers: Dict[str, Callable[[Dict[str, Any]], Dict[str, Any]]] = {
            "01_forage_sweep": self._duty_01_forage_sweep,
            "02_salience_filter": self._duty_02_salience_filter,
            "03_synaptic_consolidate": self._duty_03_synaptic_consolidate,
            "04_synaptic_prune": self._duty_04_synaptic_prune,
            "05_exemplar_distill": self._duty_05_exemplar_distill,
            "06_belief_reconcile": self._duty_06_belief_reconcile,
            "07_rem_dream_replay": self._duty_07_rem_dream_replay,
            "08_predictive_coding": self._duty_08_predictive_coding,
            "09_immune_patrol": self._duty_09_immune_patrol,
            "10_homeostasis_governor": self._duty_10_homeostasis_governor,
            "11_qnap_cold_sync": self._duty_11_qnap_cold_sync,
            "12_circadian_owen_sync": self._duty_12_circadian_owen_sync,
        }

    def _init_schema(self) -> None:
        conn = _open_sqlite(self.db_path)
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS autonomic_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pulse_id TEXT NOT NULL,
                    duty_id TEXT NOT NULL,
                    organ TEXT NOT NULL,
                    status TEXT NOT NULL,
                    duration_ms REAL NOT NULL DEFAULT 0.0,
                    summary_json TEXT NOT NULL DEFAULT '{}',
                    receipt_sha256 TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_autonomic_runs_duty ON autonomic_runs(duty_id, created_at DESC);

                CREATE TABLE IF NOT EXISTS working_memory (
                    key TEXT PRIMARY KEY,
                    namespace TEXT NOT NULL DEFAULT 'appliance',
                    payload_json TEXT NOT NULL DEFAULT '{}',
                    owner TEXT NOT NULL DEFAULT 'jakebrain',
                    updated_at TEXT NOT NULL DEFAULT '',
                    value TEXT NOT NULL DEFAULT '',
                    salience REAL NOT NULL DEFAULT 0.5,
                    ttl_sec INTEGER NOT NULL DEFAULT 3600,
                    created_at TEXT NOT NULL DEFAULT '',
                    expires_at TEXT NOT NULL DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS episodic_memory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL DEFAULT '',
                    actor TEXT NOT NULL DEFAULT 'autonomic',
                    category TEXT NOT NULL DEFAULT 'general',
                    payload_json TEXT NOT NULL DEFAULT '{}',
                    tags TEXT NOT NULL DEFAULT '[]',
                    episode_uid TEXT UNIQUE,
                    domain TEXT NOT NULL DEFAULT 'general',
                    summary TEXT NOT NULL,
                    outcome_score REAL NOT NULL DEFAULT 0.5,
                    salience_score REAL NOT NULL DEFAULT 0.5,
                    source_hash TEXT NOT NULL DEFAULT '',
                    metadata TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS semantic_entities (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    entity_type TEXT NOT NULL,
                    name TEXT NOT NULL,
                    attributes_json TEXT NOT NULL DEFAULT '{}',
                    confidence REAL NOT NULL DEFAULT 1.0,
                    value TEXT NOT NULL DEFAULT '',
                    source TEXT NOT NULL DEFAULT '',
                    sha256 TEXT NOT NULL DEFAULT '',
                    valid_from TEXT NOT NULL,
                    valid_to TEXT,
                    created_at TEXT NOT NULL DEFAULT ''
                );
                CREATE INDEX IF NOT EXISTS idx_semantic_active ON semantic_entities(entity_type, name, valid_to);

                CREATE TABLE IF NOT EXISTS contradiction_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    entity_type TEXT NOT NULL,
                    entity_name TEXT NOT NULL,
                    superseded_id INTEGER NOT NULL,
                    winning_id INTEGER NOT NULL,
                    reason TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS exemplars (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    exemplar_uid TEXT UNIQUE NOT NULL,
                    domain TEXT NOT NULL,
                    situation TEXT NOT NULL,
                    reasoning_level TEXT NOT NULL CHECK(reasoning_level IN ('L0','L1','L2','L3','L4')),
                    gold_response TEXT NOT NULL,
                    anti_pattern TEXT NOT NULL,
                    outcome_score REAL NOT NULL DEFAULT 1.0,
                    citations TEXT NOT NULL DEFAULT '[]',
                    sha256 TEXT UNIQUE NOT NULL,
                    embedding_blob BLOB,
                    embedding_norm REAL NOT NULL DEFAULT 0.0,
                    embedding_model TEXT NOT NULL DEFAULT 'text-embedding-nomic-embed-text-v1.5',
                    embedding_status TEXT NOT NULL DEFAULT 'pending_backfill',
                    usage_count INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS graveyard_ledger (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fingerprint TEXT UNIQUE,
                    approach TEXT NOT NULL DEFAULT '',
                    failure_reason TEXT NOT NULL DEFAULT '',
                    never_repeat_rule TEXT NOT NULL DEFAULT '',
                    hits INTEGER NOT NULL DEFAULT 1,
                    first_seen TEXT NOT NULL DEFAULT '',
                    last_seen TEXT NOT NULL DEFAULT '',
                    failure_uid TEXT UNIQUE,
                    domain TEXT NOT NULL DEFAULT 'general',
                    summary TEXT NOT NULL DEFAULT '',
                    outcome_score REAL NOT NULL DEFAULT 0.0,
                    root_cause TEXT NOT NULL DEFAULT '',
                    source_episode_id INTEGER,
                    created_at TEXT NOT NULL DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS dream_insights (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_ref TEXT NOT NULL,
                    scenario TEXT NOT NULL,
                    failure_path TEXT NOT NULL,
                    mitigation TEXT NOT NULL,
                    kill_review_date TEXT NOT NULL DEFAULT '2026-12-06',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS brain_alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    alert_type TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    title TEXT NOT NULL,
                    detail TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'open',
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_brain_alerts_status ON brain_alerts(status, created_at DESC);

                CREATE TABLE IF NOT EXISTS task_checkpoints (
                    task_id TEXT PRIMARY KEY,
                    task_uid TEXT UNIQUE,
                    title TEXT NOT NULL,
                    current_step INTEGER NOT NULL DEFAULT 1,
                    stage INTEGER NOT NULL DEFAULT 1,
                    status TEXT NOT NULL DEFAULT 'active',
                    owner TEXT NOT NULL DEFAULT 'Jake',
                    dag_json TEXT NOT NULL DEFAULT '{}',
                    context_json TEXT NOT NULL DEFAULT '{}',
                    last_error TEXT,
                    deadline TEXT,
                    builds_without_harvest INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS circadian_briefs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    brief_uid TEXT UNIQUE NOT NULL,
                    target_agents TEXT NOT NULL,
                    line_count INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS appliance_heartbeats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    status TEXT NOT NULL,
                    load_avg_1m REAL NOT NULL DEFAULT 0.0,
                    disk_free_bytes INTEGER NOT NULL DEFAULT 0,
                    wal_bytes INTEGER NOT NULL DEFAULT 0,
                    ports_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                );
                """
            )
            migrations = {
                "working_memory": [
                    ("namespace", "TEXT NOT NULL DEFAULT 'appliance'"),
                    ("payload_json", "TEXT NOT NULL DEFAULT '{}'"),
                    ("owner", "TEXT NOT NULL DEFAULT 'jakebrain'"),
                    ("updated_at", "TEXT NOT NULL DEFAULT ''"),
                    ("value", "TEXT NOT NULL DEFAULT ''"),
                    ("salience", "REAL NOT NULL DEFAULT 0.5"),
                    ("ttl_sec", "INTEGER NOT NULL DEFAULT 3600"),
                    ("created_at", "TEXT NOT NULL DEFAULT ''"),
                    ("expires_at", "TEXT NOT NULL DEFAULT ''"),
                ],
                "episodic_memory": [
                    ("ts", "TEXT NOT NULL DEFAULT ''"),
                    ("actor", "TEXT NOT NULL DEFAULT 'autonomic'"),
                    ("category", "TEXT NOT NULL DEFAULT 'general'"),
                    ("payload_json", "TEXT NOT NULL DEFAULT '{}'"),
                    ("tags", "TEXT NOT NULL DEFAULT '[]'"),
                    ("episode_uid", "TEXT"),
                    ("domain", "TEXT NOT NULL DEFAULT 'general'"),
                    ("salience_score", "REAL NOT NULL DEFAULT 0.5"),
                    ("source_hash", "TEXT NOT NULL DEFAULT ''"),
                    ("metadata", "TEXT NOT NULL DEFAULT '{}'"),
                    ("created_at", "TEXT NOT NULL DEFAULT ''"),
                ],
                "semantic_entities": [
                    ("attributes_json", "TEXT NOT NULL DEFAULT '{}'"),
                    ("confidence", "REAL NOT NULL DEFAULT 1.0"),
                    ("value", "TEXT NOT NULL DEFAULT ''"),
                    ("created_at", "TEXT NOT NULL DEFAULT ''"),
                ],
                "graveyard_ledger": [
                    ("fingerprint", "TEXT"),
                    ("approach", "TEXT NOT NULL DEFAULT ''"),
                    ("failure_reason", "TEXT NOT NULL DEFAULT ''"),
                    ("never_repeat_rule", "TEXT NOT NULL DEFAULT ''"),
                    ("hits", "INTEGER NOT NULL DEFAULT 1"),
                    ("first_seen", "TEXT NOT NULL DEFAULT ''"),
                    ("last_seen", "TEXT NOT NULL DEFAULT ''"),
                    ("failure_uid", "TEXT"),
                    ("domain", "TEXT NOT NULL DEFAULT 'general'"),
                    ("summary", "TEXT NOT NULL DEFAULT ''"),
                    ("outcome_score", "REAL NOT NULL DEFAULT 0.0"),
                    ("source_episode_id", "INTEGER"),
                    ("created_at", "TEXT NOT NULL DEFAULT ''"),
                ],
                "task_checkpoints": [
                    ("task_uid", "TEXT"),
                    ("deadline", "TEXT"),
                    ("builds_without_harvest", "INTEGER NOT NULL DEFAULT 0"),
                    ("created_at", "TEXT NOT NULL DEFAULT ''"),
                ],
            }
            for tbl, col_defs in migrations.items():
                existing = {r[1] for r in conn.execute(f"PRAGMA table_info({tbl})").fetchall()}
                for col_name, col_sql in col_defs:
                    if col_name not in existing:
                        conn.execute(f"ALTER TABLE {tbl} ADD COLUMN {col_name} {col_sql}")

            conn.execute("UPDATE working_memory SET value = payload_json WHERE value = '' AND payload_json != ''")
            conn.execute("UPDATE working_memory SET created_at = updated_at WHERE created_at = '' AND updated_at != ''")
            conn.execute("UPDATE episodic_memory SET created_at = ts WHERE created_at = '' AND ts != ''")
            conn.execute("UPDATE episodic_memory SET episode_uid = 'ep-legacy-' || id WHERE episode_uid IS NULL OR episode_uid = ''")
            conn.execute("UPDATE task_checkpoints SET task_uid = task_id WHERE (task_uid IS NULL OR task_uid = '') AND task_id IS NOT NULL")
            conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_episodic_uid ON episodic_memory(episode_uid)")
            conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_graveyard_fuid ON graveyard_ledger(failure_uid)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_episodic_outcome ON episodic_memory(outcome_score DESC, created_at DESC)")
            conn.commit()
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def list_duties(self) -> List[Dict[str, Any]]:
        conn = _open_sqlite(self.db_path)
        try:
            last_runs: Dict[str, Optional[str]] = {}
            for row in conn.execute(
                "SELECT duty_id, MAX(created_at) AS last_run FROM autonomic_runs GROUP BY duty_id"
            ).fetchall():
                last_runs[row["duty_id"]] = row["last_run"]
        finally:
            conn.close()

        out: List[Dict[str, Any]] = []
        for spec in DUTY_SPECS:
            out.append(
                {
                    "id": spec["id"],
                    "name": spec["name"],
                    "cadence": spec["cadence"],
                    "interval_sec": spec["interval_sec"],
                    "organ": spec["organ"],
                    "reasoning_level": spec["reasoning_level"],
                    "description": spec["description"],
                    "last_run": last_runs.get(spec["id"]),
                }
            )
        return out

    def run_duty(
        self,
        duty_id: str,
        options: Optional[Dict[str, Any]] = None,
        pulse_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        if duty_id not in self._handlers:
            raise ValueError(f"Unknown autonomic duty_id: {duty_id}")

        opts = dict(options or {})
        spec = DUTY_MAP[duty_id]
        pid = pulse_id or f"single-{uuid.uuid4().hex[:10]}"
        t0 = time.perf_counter()
        status = "ok"
        try:
            result = self._handlers[duty_id](opts)
        except Exception as exc:
            status = "error"
            result = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
        duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        now = utc_now_iso()
        summary_json = json.dumps(result, sort_keys=True, default=str)
        receipt_sha256 = sha256_text(f"{pid}:{duty_id}:{status}:{now}:{summary_json}")

        conn = _open_sqlite(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO autonomic_runs
                (pulse_id, duty_id, organ, status, duration_ms, summary_json, receipt_sha256, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (pid, duty_id, spec["organ"], status, duration_ms, summary_json, receipt_sha256, now),
            )
            conn.commit()
        finally:
            conn.close()

        return {
            "ok": status == "ok",
            "duty_id": duty_id,
            "organ": spec["organ"],
            "status": status,
            "duration_ms": duration_ms,
            "receipt_sha256": receipt_sha256,
            "result": result,
        }

    def run_pulse(
        self,
        duties: Optional[List[str]] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        selected = list(duties) if duties else [d["id"] for d in DUTY_SPECS]
        pulse_id = f"pulse-{uuid.uuid4().hex[:12]}"
        opts = dict(options or {})
        t0 = time.perf_counter()

        results: List[Dict[str, Any]] = []
        for did in selected:
            res = self.run_duty(did, options=opts, pulse_id=pulse_id)
            results.append(res)

        duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        all_ok = all(r["ok"] for r in results)
        effective_role = str(opts.get("role") or self.role or "").strip()
        standby_passive = effective_role == "HOT_STANDBY"
        return {
            "ok": all_ok,
            "pulse_id": pulse_id,
            "duties_executed": len(results),
            "results": results,
            "duration_ms": duration_ms,
            "background_pulse": {
                "role": effective_role,
                "standby_passive": standby_passive,
            },
        }

    # ------------------------------------------------------------------
    # 12 Autonomic Brain Duties
    # ------------------------------------------------------------------

    def _duty_01_forage_sweep(self, options: Dict[str, Any]) -> Dict[str, Any]:
        skip_net = bool(options.get("skip_network_forage", False))
        allow_network = bool(options.get("allow_network", False)) and not skip_net
        ingested = 0
        quarantined = 0
        skipped_network = 0
        errors = 0
        live_feed_items = 0
        now = utc_now_iso()

        # 1) Drain staged forage_queue rows
        conn = _open_sqlite(self.db_path)
        try:
            pending_rows = conn.execute(
                "SELECT id, url_or_text, source_type, domain FROM forage_queue WHERE status = 'pending' ORDER BY id ASC LIMIT 25"
            ).fetchall()
        finally:
            conn.close()

        for row in pending_rows:
            payload = row["url_or_text"] or ""
            is_url = payload.strip().startswith(("http://", "https://"))
            if is_url and skip_net:
                skipped_network += 1
                continue
            res = self.ingestor.fetch_and_extract(
                payload,
                source_type=row["source_type"] or "auto",
                domain=row["domain"] or "auto",
            )
            verdict = res.get("verdict")
            new_status = "ingested" if verdict == "ALLOW" else ("quarantined" if verdict == "QUARANTINE" else "error")
            if verdict == "ALLOW":
                ingested += 1
            elif verdict == "QUARANTINE":
                quarantined += 1
            else:
                errors += 1

            conn = _open_sqlite(self.db_path)
            try:
                conn.execute(
                    "UPDATE forage_queue SET status = ?, processed_at = ? WHERE id = ?",
                    (new_status, now, row["id"]),
                )
                conn.commit()
            finally:
                conn.close()

        # 2) Poll configured seed URLs unless skip_network_forage=True
        seed_urls: List[str] = list(options.get("seed_urls") or [])
        env_seeds = os.environ.get("JAKEBRAIN_FORAGE_SEEDS", "").strip()
        if env_seeds and not seed_urls:
            seed_urls = [u.strip() for u in env_seeds.split(",") if u.strip()]

        if skip_net:
            skipped_network += len(seed_urls)
        else:
            for url in seed_urls[:10]:
                res = self.ingestor.fetch_and_extract(url, source_type="auto", timeout=float(options.get("timeout", 6.0)))
                if res.get("verdict") == "ALLOW":
                    ingested += 1
                elif res.get("verdict") == "QUARANTINE":
                    quarantined += 1
                else:
                    errors += 1

        # 3) Live HN + arXiv cs.AI forage feeds only when options.get("allow_network") is True
        if allow_network:
            feed_items = fetch_live_forage_feeds(
                max_items_per_feed=int(options.get("max_items_per_feed", 5)),
                timeout_sec=float(options.get("timeout", 5.0)),
            )
            live_feed_items = len(feed_items)
            for item in feed_items:
                payload_text = (
                    f"{item.get('title', '')}\n\n"
                    f"{item.get('summary', '')}\n"
                    f"Source: {item.get('url', '')}"
                ).strip()
                res = self.ingestor.fetch_and_extract(payload_text, source_type="text", domain="auto")
                if res.get("verdict") == "ALLOW":
                    ingested += 1
                elif res.get("verdict") == "QUARANTINE":
                    quarantined += 1
                else:
                    errors += 1

        return {
            "ingested_count": ingested,
            "quarantined_count": quarantined,
            "skipped_network": skipped_network,
            "errors": errors,
            "queue_checked": len(pending_rows),
            "allow_network": allow_network,
            "live_feed_items": live_feed_items,
        }

    def _duty_02_salience_filter(self, options: Dict[str, Any]) -> Dict[str, Any]:
        conn = _open_sqlite(self.db_path)
        now_dt = _dt.datetime.now(_dt.timezone.utc)
        now_iso = utc_now_iso()
        scored_count = 0
        top_signals: List[Dict[str, Any]] = []

        try:
            corpus_rows = conn.execute(
                "SELECT id, title, content, domain, created_at FROM ingested_corpus ORDER BY id DESC LIMIT 100"
            ).fetchall()
            for r in corpus_rows:
                created_dt = _parse_iso(r["created_at"]) or now_dt
                age_hours = max(0.0, (now_dt - created_dt).total_seconds() / 3600.0)
                novelty = max(0.35, min(1.0, math.exp(-age_hours / 72.0)))
                urgency = 0.95 if any(k in (r["content"] or "").lower() for k in ("deadline", "urgent", "missed calls", "kill-review", "revenue")) else 0.78
                score, tags = score_salience(r["content"] or "", title=r["title"] or "", novelty=novelty, urgency=urgency)
                conn.execute(
                    "UPDATE ingested_corpus SET salience_score = ?, tags = ?, updated_at = ? WHERE id = ?",
                    (score, json.dumps(tags), now_iso, r["id"]),
                )
                scored_count += 1
                top_signals.append(
                    {
                        "source": "ingested_corpus",
                        "id": int(r["id"]),
                        "title": r["title"],
                        "domain": r["domain"],
                        "salience_score": score,
                        "tags": tags,
                    }
                )

            ep_rows = conn.execute(
                "SELECT id, domain, summary, created_at FROM episodic_memory ORDER BY id DESC LIMIT 50"
            ).fetchall()
            for r in ep_rows:
                created_dt = _parse_iso(r["created_at"]) or now_dt
                age_hours = max(0.0, (now_dt - created_dt).total_seconds() / 3600.0)
                novelty = max(0.35, min(1.0, math.exp(-age_hours / 96.0)))
                score, tags = score_salience(r["summary"] or "", novelty=novelty, urgency=0.80)
                conn.execute(
                    "UPDATE episodic_memory SET salience_score = ? WHERE id = ?",
                    (score, r["id"]),
                )
                scored_count += 1
            conn.commit()
        finally:
            conn.close()

        top_signals.sort(key=lambda x: x["salience_score"], reverse=True)
        return {
            "scored_count": scored_count,
            "direction_keywords_count": len(JAKE_DIRECTION_KEYWORDS),
            "top_signals": top_signals[:5],
        }

    def _duty_03_synaptic_consolidate(self, options: Dict[str, Any]) -> Dict[str, Any]:
        threshold = float(options.get("salience_threshold", 0.50))
        now = utc_now_iso()
        episodes_created = 0
        entities_created = 0
        working_promoted = 0

        conn = _open_sqlite(self.db_path)
        try:
            # 1) Promote high-salience unconsolidated ingested_corpus rows
            rows = conn.execute(
                """
                SELECT id, content_hash, domain, title, content, salience_score
                FROM ingested_corpus
                WHERE consolidated = 0 AND salience_score >= ?
                ORDER BY salience_score DESC
                LIMIT 50
                """,
                (threshold,),
            ).fetchall()

            for r in rows:
                ep_uid = f"ep-ing-{r['content_hash'][:16]}"
                summary = f"{r['title']}: {(r['content'] or '')[:400]}".strip()
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO episodic_memory
                    (ts, actor, category, payload_json, tags, episode_uid, domain, summary, outcome_score, salience_score, source_hash, metadata, created_at)
                    VALUES (?, 'autonomic', ?, ?, '[]', ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        now,
                        r["domain"] or "general",
                        json.dumps({"ingested_id": int(r["id"])}),
                        ep_uid,
                        r["domain"] or "general",
                        summary,
                        round(min(0.95, 0.5 + 0.4 * float(r["salience_score"])), 4),
                        float(r["salience_score"]),
                        r["content_hash"],
                        json.dumps({"ingested_id": int(r["id"])}),
                        now,
                    ),
                )
                if cur.rowcount > 0:
                    episodes_created += 1

                # Register semantic entity for the consolidated topic
                ent_name = (r["title"] or f"signal-{r['id']}")[:120]
                ent_sha = sha256_text(f"signal:{ent_name}:{summary}")
                conn.execute(
                    """
                    INSERT INTO semantic_entities
                    (entity_type, name, attributes_json, confidence, value, source, sha256, valid_from, valid_to, created_at)
                    VALUES (?, ?, ?, 0.9, ?, ?, ?, ?, NULL, ?)
                    """,
                    ("ingested_signal", ent_name, json.dumps({"summary": summary[:500]}), summary[:500], f"ingested:{r['id']}", ent_sha, now, now),
                )
                entities_created += 1

                conn.execute("UPDATE ingested_corpus SET consolidated = 1, updated_at = ? WHERE id = ?", (now, r["id"]))

            # 2) Promote high-salience working_memory frames into episodic_memory
            wm_rows = conn.execute(
                "SELECT key, value, salience FROM working_memory WHERE salience >= ? LIMIT 25",
                (max(threshold, 0.70),),
            ).fetchall()
            for w in wm_rows:
                val_hash = sha256_text(f"{w['key']}:{w['value']}")
                ep_uid = f"ep-wm-{val_hash[:16]}"
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO episodic_memory
                    (ts, actor, category, payload_json, tags, episode_uid, domain, summary, outcome_score, salience_score, source_hash, metadata, created_at)
                    VALUES (?, 'autonomic', 'working_memory', ?, '[]', ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        now,
                        json.dumps({"working_key": w["key"]}),
                        ep_uid,
                        "working_memory",
                        f"{w['key']}: {str(w['value'])[:400]}",
                        0.75,
                        float(w["salience"]),
                        val_hash,
                        json.dumps({"working_key": w["key"]}),
                        now,
                    ),
                )
                if cur.rowcount > 0:
                    working_promoted += 1
                    episodes_created += 1

            conn.commit()
        finally:
            conn.close()

        return {
            "episodes_created": episodes_created,
            "entities_created": entities_created,
            "working_promoted": working_promoted,
        }

    def _duty_04_synaptic_prune(self, options: Dict[str, Any]) -> Dict[str, Any]:
        now_dt = _dt.datetime.now(_dt.timezone.utc)
        pruned_working = 0
        decayed_working = 0
        deduped_entities = 0
        wal_ckpt = None

        conn = _open_sqlite(self.db_path)
        try:
            wm_rows = conn.execute("SELECT key, salience, created_at, expires_at FROM working_memory").fetchall()
            for r in wm_rows:
                exp_dt = _parse_iso(r["expires_at"])
                created_dt = _parse_iso(r["created_at"]) or now_dt
                age_hours = max(0.0, (now_dt - created_dt).total_seconds() / 3600.0)
                # Ebbinghaus retention R = exp(-t / S) with S = 24h
                decayed = float(r["salience"]) * math.exp(-age_hours / 24.0)
                if (exp_dt and exp_dt <= now_dt) or decayed < 0.05:
                    conn.execute("DELETE FROM working_memory WHERE key = ?", (r["key"],))
                    pruned_working += 1
                else:
                    conn.execute("UPDATE working_memory SET salience = ? WHERE key = ?", (round(decayed, 4), r["key"]))
                    decayed_working += 1

            # Deduplicate identical sha256 rows in semantic_entities (keep newest)
            cur = conn.execute(
                """
                DELETE FROM semantic_entities
                WHERE sha256 != '' AND id NOT IN (
                    SELECT MAX(id) FROM semantic_entities WHERE sha256 != '' GROUP BY sha256
                )
                """
            )
            deduped_entities = max(0, cur.rowcount)
            conn.commit()
            wal_row = conn.execute("PRAGMA wal_checkpoint(PASSIVE);").fetchone()
            wal_ckpt = list(wal_row) if wal_row else None
        finally:
            conn.close()

        # Check L1 USER.md + MEMORY.md <= 3000 token invariant (bytes / 4)
        mem_dir = Path(options.get("memory_dir") or os.path.expanduser("~/.aside/u/0/memory"))
        user_md = mem_dir / "USER.md"
        memory_md = mem_dir / "MEMORY.md"
        l1_check: Dict[str, Any] = {
            "checked": False,
            "limit": L1_TOKEN_BUDGET,
            "estimated_tokens": 0,
            "within_budget": True,
        }
        if user_md.exists() and memory_md.exists():
            total_bytes = user_md.stat().st_size + memory_md.stat().st_size
            est_tokens = int(round(total_bytes / 4.0))
            l1_check = {
                "checked": True,
                "limit": L1_TOKEN_BUDGET,
                "total_bytes": total_bytes,
                "estimated_tokens": est_tokens,
                "within_budget": est_tokens <= L1_TOKEN_BUDGET,
            }

        return {
            "pruned_working": pruned_working,
            "decayed_working": decayed_working,
            "deduped_entities": deduped_entities,
            "l1_token_check": l1_check,
            "wal_checkpoint": wal_ckpt,
        }

    def _duty_05_exemplar_distill(self, options: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        exemplars_registered = 0
        graveyard_logged = 0

        conn = _open_sqlite(self.db_path)
        try:
            # High-outcome episodic traces -> candidate exemplars
            winners = conn.execute(
                """
                SELECT id, episode_uid, domain, summary, outcome_score
                FROM episodic_memory
                WHERE outcome_score >= 0.85
                ORDER BY outcome_score DESC, id DESC
                LIMIT 25
                """
            ).fetchall()
            for w in winners:
                ex_sha = sha256_text(f"exemplar:{w['domain']}:{w['summary']}")
                ex_uid = f"ex-{ex_sha[:14]}"
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO exemplars
                    (exemplar_uid, domain, situation, reasoning_level, gold_response, anti_pattern,
                     outcome_score, citations, sha256, embedding_status, created_at, updated_at)
                    VALUES (?, ?, ?, 'L2', ?, ?, ?, ?, ?, 'pending_backfill', ?, ?)
                    """,
                    (
                        ex_uid,
                        w["domain"] or "general",
                        (w["summary"] or "")[:300],
                        w["summary"] or "",
                        "Do not act without verified evidence or skip hard-floor gates.",
                        float(w["outcome_score"]),
                        json.dumps([w["episode_uid"]]),
                        ex_sha,
                        now,
                        now,
                    ),
                )
                if cur.rowcount > 0:
                    exemplars_registered += 1

            # Low-outcome episodic traces -> graveyard_ledger
            failures = conn.execute(
                """
                SELECT id, episode_uid, domain, summary, outcome_score
                FROM episodic_memory
                WHERE outcome_score < 0.35
                ORDER BY id DESC
                LIMIT 25
                """
            ).fetchall()
            for f in failures:
                f_uid = f"grave-{sha256_text(str(f['episode_uid']))[:14]}"
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO graveyard_ledger
                    (fingerprint, approach, failure_reason, never_repeat_rule, hits, first_seen, last_seen, failure_uid, domain, summary, outcome_score, root_cause, source_episode_id, created_at)
                    VALUES (?, ?, 'low_outcome_episodic_trace', 'Avoid unverified low-outcome approach', 1, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        f_uid,
                        (f["summary"] or "")[:240],
                        now,
                        now,
                        f_uid,
                        f["domain"] or "general",
                        f["summary"] or "",
                        float(f["outcome_score"]),
                        "low_outcome_episodic_trace",
                        int(f["id"]),
                        now,
                    ),
                )
                if cur.rowcount > 0:
                    graveyard_logged += 1

            pending_backfill = int(
                conn.execute(
                    "SELECT COUNT(*) FROM exemplars WHERE embedding_status = 'pending_backfill'"
                ).fetchone()[0]
            )
            conn.commit()
        finally:
            conn.close()

        return {
            "exemplars_registered": exemplars_registered,
            "graveyard_logged": graveyard_logged,
            "pending_embedding_backfill": pending_backfill,
        }

    def _duty_06_belief_reconcile(self, options: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        duplicate_groups = 0
        rows_superseded = 0

        conn = _open_sqlite(self.db_path)
        try:
            dups = conn.execute(
                """
                SELECT entity_type, name, COUNT(*) AS cnt, MAX(id) AS winning_id
                FROM semantic_entities
                WHERE valid_to IS NULL
                GROUP BY entity_type, name
                HAVING COUNT(*) > 1
                """
            ).fetchall()

            for d in dups:
                duplicate_groups += 1
                older = conn.execute(
                    """
                    SELECT id FROM semantic_entities
                    WHERE entity_type = ? AND name = ? AND valid_to IS NULL AND id < ?
                    """,
                    (d["entity_type"], d["name"], d["winning_id"]),
                ).fetchall()
                for o in older:
                    conn.execute(
                        "UPDATE semantic_entities SET valid_to = ? WHERE id = ?",
                        (now, o["id"]),
                    )
                    conn.execute(
                        """
                        INSERT INTO contradiction_log
                        (entity_type, entity_name, superseded_id, winning_id, reason, created_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            d["entity_type"],
                            d["name"],
                            int(o["id"]),
                            int(d["winning_id"]),
                            "temporal_supersede_active_duplicate",
                            now,
                        ),
                    )
                    rows_superseded += 1
            conn.commit()
        finally:
            conn.close()

        return {
            "duplicate_groups_found": duplicate_groups,
            "rows_superseded": rows_superseded,
        }

    def _duty_07_rem_dream_replay(self, options: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        kill_date = str(options.get("kill_review_date") or DEFAULT_KILL_REVIEW_DATE)
        insights: List[Dict[str, str]] = []

        conn = _open_sqlite(self.db_path)
        try:
            active_tasks = conn.execute(
                "SELECT task_uid, title, deadline, builds_without_harvest FROM task_checkpoints WHERE status = 'active' ORDER BY updated_at ASC LIMIT 5"
            ).fetchall()

            targets: List[Dict[str, Any]] = [dict(r) for r in active_tasks]
            if not targets:
                targets = [
                    {
                        "task_uid": "mission-client-relay-247",
                        "title": "Client-Relay-247 Denver commercial contractor pipeline",
                        "deadline": kill_date,
                        "builds_without_harvest": 0,
                    },
                    {
                        "task_uid": "mission-jakebrain-v30",
                        "title": "JakeBrain v30 dedicated appliance reliability & QNAP archival",
                        "deadline": kill_date,
                        "builds_without_harvest": 0,
                    },
                ]

            for t in targets:
                task_ref = t["task_uid"]
                title = t["title"]
                scenario = f"Pre-mortem before {kill_date} kill-review for {title}"
                if int(t.get("builds_without_harvest") or 0) >= 2:
                    failure_path = "Continued internal building without harvesting real customer replies or revenue proof."
                    mitigation = "Freeze new internal features and ship one measurable outreach/harvest loop within 48h."
                else:
                    failure_path = f"Silent drift or unverified handoff stalls '{title}' prior to {kill_date}."
                    mitigation = "Enforce single-owner next action, dual-path read-back verification, and weekly KPI check."

                conn.execute(
                    """
                    INSERT INTO dream_insights
                    (task_ref, scenario, failure_path, mitigation, kill_review_date, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (task_ref, scenario, failure_path, mitigation, kill_date, now),
                )
                insights.append(
                    {
                        "task_ref": task_ref,
                        "failure_path": failure_path,
                        "mitigation": mitigation,
                    }
                )
            conn.commit()
        finally:
            conn.close()

        return {
            "simulations_generated": len(insights),
            "kill_review_date": kill_date,
            "insights": insights,
        }

    def _duty_08_predictive_coding(self, options: Dict[str, Any]) -> Dict[str, Any]:
        now_dt = _dt.datetime.now(_dt.timezone.utc)
        now_iso = utc_now_iso()
        alerts_created = 0
        stalled_tasks = 0
        approaching_deadlines = 0
        zero_harvest_streaks = 0

        def _add_alert(conn: sqlite3.Connection, alert_type: str, severity: str, title: str, detail: str) -> None:
            nonlocal alerts_created
            existing = conn.execute(
                "SELECT id FROM brain_alerts WHERE status = 'open' AND title = ? LIMIT 1",
                (title,),
            ).fetchone()
            if existing:
                return
            conn.execute(
                """
                INSERT INTO brain_alerts (alert_type, severity, title, detail, status, created_at)
                VALUES (?, ?, ?, ?, 'open', ?)
                """,
                (alert_type, severity, title, detail, now_iso),
            )
            alerts_created += 1

        conn = _open_sqlite(self.db_path)
        try:
            tasks = conn.execute(
                "SELECT task_uid, title, deadline, builds_without_harvest, updated_at FROM task_checkpoints WHERE status = 'active'"
            ).fetchall()

            for t in tasks:
                upd_dt = _parse_iso(t["updated_at"]) or now_dt
                stalled_days = (now_dt - upd_dt).total_seconds() / 86400.0
                if stalled_days > 5.0:
                    stalled_tasks += 1
                    _add_alert(
                        conn,
                        "stalled_task",
                        "high",
                        f"Stalled task (>5d): {t['title']}",
                        f"Task {t['task_uid']} has not moved in {stalled_days:.1f} days.",
                    )

                if t["deadline"]:
                    dl_dt = _parse_iso(t["deadline"])
                    if dl_dt:
                        days_left = (dl_dt - now_dt).total_seconds() / 86400.0
                        if days_left <= 7.0:
                            approaching_deadlines += 1
                            _add_alert(
                                conn,
                                "deadline_approaching",
                                "high" if days_left <= 2.0 else "medium",
                                f"Deadline approaching: {t['title']}",
                                f"Task {t['task_uid']} due in {days_left:.1f} days ({t['deadline']}).",
                            )

                if int(t["builds_without_harvest"] or 0) >= 3:
                    zero_harvest_streaks += 1
                    _add_alert(
                        conn,
                        "zero_harvest_streak",
                        "high",
                        f"Zero-harvest build streak: {t['title']}",
                        f"Task {t['task_uid']} reached builds_without_harvest={t['builds_without_harvest']}.",
                    )

            open_alerts_total = int(
                conn.execute("SELECT COUNT(*) FROM brain_alerts WHERE status = 'open'").fetchone()[0]
            )

            # Cache pre-hydrated morning brief summary in working_memory
            exp_iso = (now_dt + _dt.timedelta(hours=12)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
            brief_payload = json.dumps(
                {
                    "generated_at": now_iso,
                    "open_alerts": open_alerts_total,
                    "stalled_tasks": stalled_tasks,
                    "approaching_deadlines": approaching_deadlines,
                    "zero_harvest_streaks": zero_harvest_streaks,
                }
            )
            conn.execute("DELETE FROM working_memory WHERE key = ?", ("morning_brief_latest",))
            wm_cols = {r[1] for r in conn.execute("PRAGMA table_info(working_memory)").fetchall()}
            candidate_row = {
                "key": "morning_brief_latest",
                "namespace": "autonomic",
                "payload_json": brief_payload,
                "owner": "JakeBrain",
                "updated_at": now_iso,
                "value": brief_payload,
                "salience": 0.85,
                "ttl_sec": 43200,
                "created_at": now_iso,
                "expires_at": exp_iso,
            }
            insert_cols = [col for col in candidate_row if col in wm_cols]
            placeholders = ", ".join("?" for _ in insert_cols)
            col_list = ", ".join(insert_cols)
            conn.execute(
                f"INSERT INTO working_memory ({col_list}) VALUES ({placeholders})",
                tuple(candidate_row[col] for col in insert_cols),
            )
            conn.commit()
        finally:
            conn.close()

        return {
            "alerts_created": alerts_created,
            "open_alerts_total": open_alerts_total,
            "stalled_tasks": stalled_tasks,
            "approaching_deadlines": approaching_deadlines,
            "zero_harvest_streaks": zero_harvest_streaks,
        }

    def _duty_09_immune_patrol(self, options: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        scanned_total = 0
        hits_found = 0
        quarantined_refs: List[str] = []

        conn = _open_sqlite(self.db_path)
        try:
            # 1) Scan recent ingested_corpus
            for r in conn.execute(
                "SELECT id, content_hash, source_url, title, content FROM ingested_corpus ORDER BY id DESC LIMIT 100"
            ).fetchall():
                scanned_total += 1
                res = screen_content_immune(f"{r['title']}\n{r['content']}", source_url=r["source_url"] or "")
                if not res["safe"]:
                    hits_found += 1
                    quarantined_refs.append(f"ingested_corpus:{r['id']}")
                    conn.execute(
                        """
                        INSERT INTO ingest_quarantine
                        (content_hash, source_url, source_type, verdict, reasons, redacted_excerpt, created_at)
                        VALUES (?, ?, 'patrol_ingested', 'QUARANTINE', ?, ?, ?)
                        """,
                        (r["content_hash"], r["source_url"] or "", json.dumps(res["reasons"]), res["redacted_text"][:500], now),
                    )
                    conn.execute("DELETE FROM ingested_corpus WHERE id = ?", (r["id"],))

            # 2) Scan working_memory
            for r in conn.execute("SELECT key, value FROM working_memory LIMIT 100").fetchall():
                scanned_total += 1
                res = screen_content_immune(str(r["value"]))
                if not res["safe"]:
                    hits_found += 1
                    quarantined_refs.append(f"working_memory:{r['key']}")
                    conn.execute(
                        """
                        INSERT INTO ingest_quarantine
                        (content_hash, source_url, source_type, verdict, reasons, redacted_excerpt, created_at)
                        VALUES (?, ?, 'patrol_working', 'QUARANTINE', ?, ?, ?)
                        """,
                        (sha256_text(str(r["value"])), r["key"], json.dumps(res["reasons"]), res["redacted_text"][:500], now),
                    )
                    conn.execute("DELETE FROM working_memory WHERE key = ?", (r["key"],))

            # 3) Scan exemplars
            for r in conn.execute(
                "SELECT id, exemplar_uid, situation, gold_response, anti_pattern FROM exemplars ORDER BY id DESC LIMIT 100"
            ).fetchall():
                scanned_total += 1
                blob = f"{r['situation']}\n{r['gold_response']}\n{r['anti_pattern']}"
                res = screen_content_immune(blob)
                if not res["safe"]:
                    hits_found += 1
                    quarantined_refs.append(f"exemplars:{r['exemplar_uid']}")
                    conn.execute(
                        """
                        INSERT INTO ingest_quarantine
                        (content_hash, source_url, source_type, verdict, reasons, redacted_excerpt, created_at)
                        VALUES (?, ?, 'patrol_exemplar', 'QUARANTINE', ?, ?, ?)
                        """,
                        (sha256_text(blob), r["exemplar_uid"], json.dumps(res["reasons"]), res["redacted_text"][:500], now),
                    )
                    conn.execute("DELETE FROM exemplars WHERE id = ?", (r["id"],))

            conn.commit()
        finally:
            conn.close()

        return {
            "status": "CLEAN" if hits_found == 0 else "QUARANTINED_HITS",
            "scanned_total": scanned_total,
            "hits_found": hits_found,
            "quarantined_refs": quarantined_refs,
        }

    def _duty_10_homeostasis_governor(self, options: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        try:
            load1, load5, load15 = os.getloadavg()
        except OSError:
            load1, load5, load15 = (0.0, 0.0, 0.0)
        cpu_count = os.cpu_count() or 1
        load_per_core = load1 / float(cpu_count)

        db_dir = os.path.dirname(os.path.abspath(self.db_path)) or "."
        usage = shutil.disk_usage(db_dir)
        disk_free_bytes = int(usage.free)
        disk_free_gib = round(disk_free_bytes / (1024 ** 3), 2)

        wal_path = f"{self.db_path}-wal"
        wal_bytes = os.path.getsize(wal_path) if os.path.exists(wal_path) else 0

        ports_to_check = [18082, 1235, 18191]
        ports_health = {str(p): _probe_tcp_port("127.0.0.1", p, timeout=0.12) for p in ports_to_check}

        if disk_free_gib < 2.0 or load_per_core > 2.5 or wal_bytes > 512 * 1024 * 1024:
            state = "CRITICAL"
        elif disk_free_gib < 10.0 or load_per_core > 1.2 or wal_bytes > 128 * 1024 * 1024:
            state = "THROTTLE_BACKGROUND"
        else:
            state = "OPTIMAL"

        conn = _open_sqlite(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO appliance_heartbeats (status, load_avg_1m, disk_free_bytes, wal_bytes, ports_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (state, round(load1, 3), disk_free_bytes, wal_bytes, json.dumps(ports_health), now),
            )
            conn.commit()
        finally:
            conn.close()

        return {
            "state": state,
            "load_avg": [round(load1, 3), round(load5, 3), round(load15, 3)],
            "cpu_count": cpu_count,
            "load_per_core": round(load_per_core, 3),
            "disk_free_bytes": disk_free_bytes,
            "disk_free_gib": disk_free_gib,
            "wal_bytes": wal_bytes,
            "ports": ports_health,
        }

    def _duty_11_qnap_cold_sync(self, options: Dict[str, Any]) -> Dict[str, Any]:
        vault = QNAPColdVault(target_dir=options.get("qnap_dir"))
        extra_paths: List[str] = list(options.get("extra_paths") or [])
        events_jsonl = os.path.join(os.path.dirname(os.path.abspath(self.db_path)), "events.jsonl")
        if os.path.exists(events_jsonl) and events_jsonl not in extra_paths:
            extra_paths.append(events_jsonl)
        return vault.sync_snapshot(
            db_path=self.db_path,
            extra_paths=extra_paths,
            allow_ssh=bool(options.get("allow_ssh", False)),
        )

    def _duty_12_circadian_owen_sync(self, options: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        conn = _open_sqlite(self.db_path)
        try:
            hb = conn.execute(
                "SELECT status, load_avg_1m, disk_free_bytes, ports_json, created_at FROM appliance_heartbeats ORDER BY id DESC LIMIT 1"
            ).fetchone()
            alerts = conn.execute(
                "SELECT severity, title FROM brain_alerts WHERE status = 'open' ORDER BY id DESC LIMIT 5"
            ).fetchall()
            top_corpus = conn.execute(
                "SELECT title, domain, salience_score FROM ingested_corpus ORDER BY salience_score DESC, id DESC LIMIT 5"
            ).fetchall()
            qnap_run = conn.execute(
                "SELECT summary_json, created_at FROM autonomic_runs WHERE duty_id = '11_qnap_cold_sync' ORDER BY id DESC LIMIT 1"
            ).fetchone()
            counts = {
                "corpus": int(conn.execute("SELECT COUNT(*) FROM ingested_corpus").fetchone()[0]),
                "quarantine": int(conn.execute("SELECT COUNT(*) FROM ingest_quarantine").fetchone()[0]),
                "episodes": int(conn.execute("SELECT COUNT(*) FROM episodic_memory").fetchone()[0]),
                "exemplars": int(conn.execute("SELECT COUNT(*) FROM exemplars").fetchone()[0]),
                "open_alerts": int(conn.execute("SELECT COUNT(*) FROM brain_alerts WHERE status = 'open'").fetchone()[0]),
            }
        finally:
            conn.close()

        merkle_short = "none"
        if qnap_run:
            try:
                q_summary = json.loads(qnap_run["summary_json"] or "{}")
                merkle_short = str(q_summary.get("merkle_root") or "none")[:16]
            except json.JSONDecodeError:
                pass

        hb_state = hb["status"] if hb else "UNKNOWN"
        hb_load = hb["load_avg_1m"] if hb else 0.0
        hb_free_gib = round((hb["disk_free_bytes"] or 0) / (1024 ** 3), 1) if hb else 0.0

        lines: List[str] = [
            f"JAKEBRAIN CIRCADIAN SYNC | {now}",
            f"TARGETS: Jake ({JAKE_AGENT_ID}) <-> Owen ({OWEN_AGENT_ID})",
            f"HOMEOSTASIS: {hb_state} | load1m={hb_load} | free={hb_free_gib}GiB | qnap_merkle={merkle_short}",
            f"MEMORY: corpus={counts['corpus']} quarantine={counts['quarantine']} episodes={counts['episodes']} exemplars={counts['exemplars']} alerts={counts['open_alerts']}",
            "OPEN ALERTS:",
        ]
        if alerts:
            for a in alerts:
                lines.append(f"- [{a['severity']}] {a['title'][:90]}")
        else:
            lines.append("- None")

        lines.append("TOP SALIENCE SIGNALS:")
        if top_corpus:
            for c in top_corpus:
                lines.append(f"- ({float(c['salience_score']):.2f}) [{c['domain']}] {c['title'][:80]}")
        else:
            lines.append("- None")

        lines.append(f"NEXT PRIORITY: Fitness > James > Learning > RIG | Kill-review: {DEFAULT_KILL_REVIEW_DATE}")

        # Guarantee compact <40-line packet
        lines = lines[:38]
        content = "\n".join(lines)
        brief_uid = f"brief-{sha256_text(now + content)[:14]}"
        targets = [JAKE_AGENT_ID, OWEN_AGENT_ID]

        conn = _open_sqlite(self.db_path)
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO circadian_briefs
                (brief_uid, target_agents, line_count, content, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (brief_uid, json.dumps(targets), len(lines), content, now),
            )
            conn.commit()
        finally:
            conn.close()

        return {
            "brief_uid": brief_uid,
            "target_agents": targets,
            "line_count": len(lines),
            "content": content,
        }
