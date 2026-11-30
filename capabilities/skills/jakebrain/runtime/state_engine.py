#!/usr/bin/env python3
"""JakeBrain Durable SQLite WAL State Engine + Hash-Chained JSONL Event Log.

Implements the 4-Tier Persistence Schema (Working, Episodic/Graveyard, Semantic,
Procedural) plus Execution & Durability tables (Checkpoints, Heartbeats,
Circuit Breakers, Dead-Letter Queue, Council Verdicts) using Python 3 stdlib.
"""
from __future__ import annotations

import contextlib
import datetime as dt
import hashlib
import json
import os
import re
import sqlite3
import time
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

try:
    import fcntl
except ImportError:  # pragma: no cover - non-POSIX fallback
    fcntl = None  # type: ignore[assignment]

DEFAULT_DATA_DIR = "/Users/rig128gb/.aside/u/0/data/jakebrain"
DEFAULT_SKILL_ROOT = "/Users/rig128gb/.aside/u/0/skills/user/jakebrain"
DEFAULT_STEP_SKILLS_GLOB_DIR = "/Users/rig128gb/.aside/u/0/skill-library"


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format with Z suffix."""
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def canonical_json(obj: Any) -> str:
    """Deterministic compact JSON serialization for hashing and storage."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def sha256_hex(text: str) -> str:
    """Compute SHA-256 hex digest of UTF-8 text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_fts5_query(raw_query: str) -> str:
    """Sanitize arbitrary natural-language input into a safe FTS5 MATCH query.

    Extracts alphanumeric/underscore tokens so characters like '-', ':', '/',
    quotes, or parentheses never trigger SQLite FTS5 syntax errors.
    """
    tokens = [t for t in re.findall(r"[A-Za-z0-9_]+", raw_query or "") if len(t) >= 2 or t.isdigit()]
    if not tokens:
        return ""
    seen: List[str] = []
    for tok in tokens[:16]:
        low = tok.lower()
        if low not in seen:
            seen.append(low)
    return " OR ".join(f'"{tok}"*' for tok in seen)


def resolve_data_dir(data_dir: Optional[str | Path] = None) -> Path:
    """Resolve active JakeBrain data directory, honoring JAKEBRAIN_DATA_DIR."""
    if data_dir is not None:
        return Path(data_dir).expanduser().resolve()
    env_dir = os.environ.get("JAKEBRAIN_DATA_DIR", "").strip()
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    return Path(DEFAULT_DATA_DIR)


SCHEMA_SQL = """
-- Tier 1: Working Memory & Inter-Agent Queues
CREATE TABLE IF NOT EXISTS working_memory (
    key TEXT NOT NULL,
    namespace TEXT NOT NULL DEFAULT 'default',
    payload_json TEXT NOT NULL,
    owner TEXT NOT NULL DEFAULT 'Jake',
    updated_at TEXT NOT NULL,
    ttl_sec INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (namespace, key)
);

CREATE TABLE IF NOT EXISTS jake_to_owen_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id TEXT NOT NULL,
    contract_type TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'staged',
    priority INTEGER NOT NULL DEFAULT 5,
    attempts INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_j2o_status_prio ON jake_to_owen_queue(status, priority, id);

CREATE TABLE IF NOT EXISTS owen_to_jake_telemetry (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_seq INTEGER UNIQUE,
    task_id TEXT,
    status TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    verified_on_rig96gb INTEGER NOT NULL DEFAULT 0,
    received_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_o2j_task ON owen_to_jake_telemetry(task_id, received_at);

-- Tier 2: Episodic Memory & Graveyard Ledger
CREATE TABLE IF NOT EXISTS episodic_memory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    actor TEXT NOT NULL,
    category TEXT NOT NULL,
    summary TEXT NOT NULL,
    payload_json TEXT NOT NULL DEFAULT '{}',
    outcome_score REAL NOT NULL DEFAULT 0.0,
    tags TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_episodic_ts ON episodic_memory(ts DESC);

CREATE VIRTUAL TABLE IF NOT EXISTS episodic_fts USING fts5(
    summary,
    category,
    actor,
    tags,
    payload_json,
    content='episodic_memory',
    content_rowid='id'
);

CREATE TRIGGER IF NOT EXISTS trg_episodic_ai AFTER INSERT ON episodic_memory BEGIN
    INSERT INTO episodic_fts(rowid, summary, category, actor, tags, payload_json)
    VALUES (new.id, new.summary, new.category, new.actor, new.tags, new.payload_json);
END;

CREATE TRIGGER IF NOT EXISTS trg_episodic_ad AFTER DELETE ON episodic_memory BEGIN
    INSERT INTO episodic_fts(episodic_fts, rowid, summary, category, actor, tags, payload_json)
    VALUES ('delete', old.id, old.summary, old.category, old.actor, old.tags, old.payload_json);
END;

CREATE TRIGGER IF NOT EXISTS trg_episodic_au AFTER UPDATE ON episodic_memory BEGIN
    INSERT INTO episodic_fts(episodic_fts, rowid, summary, category, actor, tags, payload_json)
    VALUES ('delete', old.id, old.summary, old.category, old.actor, old.tags, old.payload_json);
    INSERT INTO episodic_fts(rowid, summary, category, actor, tags, payload_json)
    VALUES (new.id, new.summary, new.category, new.actor, new.tags, new.payload_json);
END;

CREATE TABLE IF NOT EXISTS graveyard_ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fingerprint TEXT UNIQUE NOT NULL,
    approach TEXT NOT NULL,
    failure_reason TEXT NOT NULL,
    root_cause TEXT NOT NULL,
    never_repeat_rule TEXT NOT NULL,
    hits INTEGER NOT NULL DEFAULT 1,
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_graveyard_last_seen ON graveyard_ledger(last_seen DESC);

CREATE VIRTUAL TABLE IF NOT EXISTS graveyard_fts USING fts5(
    approach,
    failure_reason,
    root_cause,
    never_repeat_rule,
    content='graveyard_ledger',
    content_rowid='id'
);

CREATE TRIGGER IF NOT EXISTS trg_graveyard_ai AFTER INSERT ON graveyard_ledger BEGIN
    INSERT INTO graveyard_fts(rowid, approach, failure_reason, root_cause, never_repeat_rule)
    VALUES (new.id, new.approach, new.failure_reason, new.root_cause, new.never_repeat_rule);
END;

CREATE TRIGGER IF NOT EXISTS trg_graveyard_ad AFTER DELETE ON graveyard_ledger BEGIN
    INSERT INTO graveyard_fts(graveyard_fts, rowid, approach, failure_reason, root_cause, never_repeat_rule)
    VALUES ('delete', old.id, old.approach, old.failure_reason, old.root_cause, old.never_repeat_rule);
END;

CREATE TRIGGER IF NOT EXISTS trg_graveyard_au AFTER UPDATE ON graveyard_ledger BEGIN
    INSERT INTO graveyard_fts(graveyard_fts, rowid, approach, failure_reason, root_cause, never_repeat_rule)
    VALUES ('delete', old.id, old.approach, old.failure_reason, old.root_cause, old.never_repeat_rule);
    INSERT INTO graveyard_fts(rowid, approach, failure_reason, root_cause, never_repeat_rule)
    VALUES (new.id, new.approach, new.failure_reason, new.root_cause, new.never_repeat_rule);
END;

-- Tier 3: Semantic Memory (Temporal Knowledge Graph)
CREATE TABLE IF NOT EXISTS semantic_entities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,
    name TEXT NOT NULL,
    attributes_json TEXT NOT NULL DEFAULT '{}',
    valid_from TEXT NOT NULL,
    valid_to TEXT,
    confidence REAL NOT NULL DEFAULT 1.0,
    source TEXT NOT NULL,
    sha256 TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_semantic_active ON semantic_entities(entity_type, name, valid_to);

CREATE VIRTUAL TABLE IF NOT EXISTS semantic_fts USING fts5(
    entity_type,
    name,
    attributes_json,
    source,
    content='semantic_entities',
    content_rowid='id'
);

CREATE TRIGGER IF NOT EXISTS trg_semantic_ai AFTER INSERT ON semantic_entities BEGIN
    INSERT INTO semantic_fts(rowid, entity_type, name, attributes_json, source)
    VALUES (new.id, new.entity_type, new.name, new.attributes_json, new.source);
END;

CREATE TRIGGER IF NOT EXISTS trg_semantic_ad AFTER DELETE ON semantic_entities BEGIN
    INSERT INTO semantic_fts(semantic_fts, rowid, entity_type, name, attributes_json, source)
    VALUES ('delete', old.id, old.entity_type, old.name, old.attributes_json, old.source);
END;

CREATE TRIGGER IF NOT EXISTS trg_semantic_au AFTER UPDATE ON semantic_entities BEGIN
    INSERT INTO semantic_fts(semantic_fts, rowid, entity_type, name, attributes_json, source)
    VALUES ('delete', old.id, old.entity_type, old.name, old.attributes_json, old.source);
    INSERT INTO semantic_fts(rowid, entity_type, name, attributes_json, source)
    VALUES (new.id, new.entity_type, new.name, new.attributes_json, new.source);
END;

CREATE TABLE IF NOT EXISTS semantic_edges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    src_id INTEGER NOT NULL,
    relation TEXT NOT NULL,
    dst_id INTEGER NOT NULL,
    weight REAL NOT NULL DEFAULT 1.0,
    valid_from TEXT NOT NULL,
    valid_to TEXT,
    source TEXT NOT NULL,
    FOREIGN KEY(src_id) REFERENCES semantic_entities(id),
    FOREIGN KEY(dst_id) REFERENCES semantic_entities(id)
);
CREATE INDEX IF NOT EXISTS idx_edges_src ON semantic_edges(src_id, relation, valid_to);

-- Tier 4: Procedural Memory
CREATE TABLE IF NOT EXISTS procedural_skills (
    skill_id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    version TEXT NOT NULL DEFAULT '1.0',
    path TEXT NOT NULL,
    success_count INTEGER NOT NULL DEFAULT 0,
    failure_count INTEGER NOT NULL DEFAULT 0,
    quality_score REAL NOT NULL DEFAULT 1.0,
    status TEXT NOT NULL DEFAULT 'active',
    updated_at TEXT NOT NULL
);

-- Execution & Durability
CREATE TABLE IF NOT EXISTS task_checkpoints (
    task_id TEXT PRIMARY KEY,
    title TEXT NOT NULL DEFAULT '',
    current_step INTEGER NOT NULL DEFAULT 1,
    stage INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'in_progress',
    owner TEXT NOT NULL DEFAULT 'Jake',
    dag_json TEXT NOT NULL DEFAULT '{}',
    context_json TEXT NOT NULL DEFAULT '{}',
    last_error TEXT,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_checkpoints_updated ON task_checkpoints(updated_at DESC);

CREATE TABLE IF NOT EXISTS heartbeats (
    service TEXT PRIMARY KEY,
    pid INTEGER NOT NULL,
    status TEXT NOT NULL,
    details_json TEXT NOT NULL DEFAULT '{}',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS circuit_breakers (
    target TEXT PRIMARY KEY,
    state TEXT NOT NULL DEFAULT 'CLOSED',
    failure_count INTEGER NOT NULL DEFAULT 0,
    opened_at TEXT,
    cooldown_sec INTEGER NOT NULL DEFAULT 60,
    last_error TEXT
);

CREATE TABLE IF NOT EXISTS dead_letter_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_queue TEXT NOT NULL,
    item_id TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    error TEXT NOT NULL,
    retry_count INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_dlq_status ON dead_letter_queue(status, id);

CREATE TABLE IF NOT EXISTS council_verdicts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT UNIQUE NOT NULL,
    mode TEXT NOT NULL,
    question TEXT NOT NULL,
    recommendation TEXT NOT NULL,
    dissent TEXT NOT NULL,
    scores_json TEXT NOT NULL,
    seats_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""

REQUIRED_TABLES: Tuple[str, ...] = (
    "working_memory",
    "jake_to_owen_queue",
    "owen_to_jake_telemetry",
    "episodic_memory",
    "episodic_fts",
    "graveyard_ledger",
    "graveyard_fts",
    "semantic_entities",
    "semantic_fts",
    "semantic_edges",
    "procedural_skills",
    "task_checkpoints",
    "heartbeats",
    "circuit_breakers",
    "dead_letter_queue",
    "council_verdicts",
)


class JakeBrainState:
    """Durable SQLite WAL persistence engine + SHA-256 hash-chained JSONL event log."""

    def __init__(
        self,
        data_dir: Optional[str | Path] = None,
        db_filename: str = "state.db",
        events_filename: str = "events.jsonl",
    ) -> None:
        self.data_dir = resolve_data_dir(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        (self.data_dir / "logs").mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / db_filename
        self.events_path = self.data_dir / events_filename
        self._conn: Optional[sqlite3.Connection] = None
        self.init_schema()

    def connect(self) -> sqlite3.Connection:
        """Return configured SQLite WAL connection with foreign keys and busy timeout."""
        if self._conn is None:
            conn = sqlite3.connect(str(self.db_path), timeout=30.0, isolation_level=None)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA busy_timeout=10000;")
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA synchronous=NORMAL;")
            conn.execute("PRAGMA foreign_keys=ON;")
            self._conn = conn
        return self._conn

    def close(self) -> None:
        """Close open SQLite connection cleanly."""
        if self._conn is not None:
            try:
                self._conn.close()
            finally:
                self._conn = None

    def __enter__(self) -> "JakeBrainState":
        self.connect()
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    def init_schema(self) -> None:
        """Initialize all 4 tiers and durability tables idempotently."""
        conn = self.connect()
        conn.executescript(SCHEMA_SQL)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        if not self.events_path.exists():
            self.append_event(
                "state_engine.initialized",
                {"db_path": str(self.db_path), "schema_tables": len(REQUIRED_TABLES)},
                actor="system",
            )

    # ------------------------------------------------------------------
    # Append-Only JSONL Event Log (SHA-256 Hash-Chained, flock-Protected)
    # ------------------------------------------------------------------
    @contextlib.contextmanager
    def _events_lock(self, exclusive: bool = True):
        """Cross-process file lock protecting events.jsonl read-modify-append."""
        lock_path = self.events_path.with_name(f"{self.events_path.name}.lock")
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        lock_fd = os.open(str(lock_path), os.O_CREAT | os.O_RDWR, 0o644)
        try:
            if fcntl is not None:
                fcntl.flock(lock_fd, fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH)
            yield
        finally:
            try:
                if fcntl is not None:
                    fcntl.flock(lock_fd, fcntl.LOCK_UN)
            finally:
                os.close(lock_fd)

    def _last_event_hash(self) -> str:
        if not self.events_path.exists() or self.events_path.stat().st_size == 0:
            return "0" * 64
        try:
            with self.events_path.open("rb") as fh:
                fh.seek(0, os.SEEK_END)
                size = fh.tell()
                read_len = min(size, 8192)
                fh.seek(size - read_len)
                lines = [ln for ln in fh.read().decode("utf-8", errors="replace").splitlines() if ln.strip()]
                if lines:
                    last = json.loads(lines[-1])
                    return str(last.get("sha256") or ("0" * 64))
        except Exception:
            pass
        return "0" * 64

    def append_event(self, event_type: str, payload: Dict[str, Any], actor: str = "Jake") -> Dict[str, Any]:
        """Append a SHA-256 hash-chained event record to events.jsonl under an exclusive file lock."""
        with self._events_lock(exclusive=True):
            ts = utc_now_iso()
            prev_hash = self._last_event_hash()
            core = {
                "ts": ts,
                "actor": actor,
                "event_type": event_type,
                "payload": payload,
                "prev_sha256": prev_hash,
            }
            digest = sha256_hex(canonical_json(core))
            record = dict(core, sha256=digest)
            line = canonical_json(record) + "\n"
            fd = os.open(str(self.events_path), os.O_CREAT | os.O_WRONLY | os.O_APPEND, 0o644)
            try:
                os.write(fd, line.encode("utf-8"))
            finally:
                os.close(fd)
            return record

    def verify_event_log(self) -> Dict[str, Any]:
        """Verify SHA-256 hash chain across all lines in events.jsonl."""
        with self._events_lock(exclusive=False):
            if not self.events_path.exists():
                return {"ok": True, "events": 0, "head_sha256": "0" * 64}
            prev = "0" * 64
            count = 0
            with self.events_path.open("r", encoding="utf-8") as fh:
                for idx, raw in enumerate(fh, start=1):
                    raw = raw.strip()
                    if not raw:
                        continue
                    try:
                        rec = json.loads(raw)
                    except Exception as exc:
                        return {"ok": False, "line": idx, "error": f"invalid JSON: {exc}"}
                    expected_prev = rec.get("prev_sha256")
                    if expected_prev != prev:
                        return {
                            "ok": False,
                            "line": idx,
                            "error": f"prev_sha256 mismatch: expected {prev}, got {expected_prev}",
                        }
                    core = {
                        "ts": rec.get("ts"),
                        "actor": rec.get("actor"),
                        "event_type": rec.get("event_type"),
                        "payload": rec.get("payload"),
                        "prev_sha256": expected_prev,
                    }
                    computed = sha256_hex(canonical_json(core))
                    if computed != rec.get("sha256"):
                        return {
                            "ok": False,
                            "line": idx,
                            "error": f"sha256 mismatch: computed {computed}, got {rec.get('sha256')}",
                        }
                    prev = computed
                    count += 1
            return {"ok": True, "events": count, "head_sha256": prev}

    def repair_event_log(self, deduplicate_exact: bool = True) -> Dict[str, Any]:
        """Atomically repair hash-chain breaks in events.jsonl under an exclusive file lock.

        Drops exact consecutive duplicate records caused by pre-lock concurrent appends
        (when deduplicate_exact=True) and re-chains prev_sha256/sha256 from the first
        divergence onward, preserving all earlier hashes untouched.
        """
        with self._events_lock(exclusive=True):
            if not self.events_path.exists():
                return {"ok": True, "events": 0, "duplicates_removed": 0, "rechained": 0, "head_sha256": "0" * 64}
            raw_lines = [ln.strip() for ln in self.events_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
            rebuilt: List[str] = []
            prev = "0" * 64
            duplicates_removed = 0
            rechained = 0
            prev_raw_rec: Optional[Dict[str, Any]] = None
            for raw in raw_lines:
                rec = json.loads(raw)
                if (
                    deduplicate_exact
                    and prev_raw_rec is not None
                    and rec.get("sha256") == prev_raw_rec.get("sha256")
                    and rec.get("prev_sha256") == prev_raw_rec.get("prev_sha256")
                    and rec.get("ts") == prev_raw_rec.get("ts")
                    and rec.get("event_type") == prev_raw_rec.get("event_type")
                    and rec.get("actor") == prev_raw_rec.get("actor")
                    and rec.get("payload") == prev_raw_rec.get("payload")
                ):
                    duplicates_removed += 1
                    continue
                prev_raw_rec = rec
                core = {
                    "ts": rec.get("ts"),
                    "actor": rec.get("actor"),
                    "event_type": rec.get("event_type"),
                    "payload": rec.get("payload"),
                    "prev_sha256": prev,
                }
                computed = sha256_hex(canonical_json(core))
                if rec.get("prev_sha256") != prev or rec.get("sha256") != computed:
                    rechained += 1
                fixed = dict(core, sha256=computed)
                rebuilt.append(canonical_json(fixed))
                prev = computed
            tmp_path = self.events_path.with_name(f"{self.events_path.name}.repair.tmp.{os.getpid()}")
            with tmp_path.open("w", encoding="utf-8") as fh:
                if rebuilt:
                    fh.write("\n".join(rebuilt) + "\n")
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(str(tmp_path), str(self.events_path))
            return {
                "ok": True,
                "events": len(rebuilt),
                "duplicates_removed": duplicates_removed,
                "rechained": rechained,
                "head_sha256": prev,
            }

    # ------------------------------------------------------------------
    # Tier 1: Working Memory & Queues
    # ------------------------------------------------------------------
    def set_working_memory(
        self,
        key: str,
        payload: Any,
        namespace: str = "default",
        owner: str = "Jake",
        ttl_sec: int = 0,
    ) -> Dict[str, Any]:
        now = utc_now_iso()
        payload_str = canonical_json(payload)
        conn = self.connect()
        conn.execute(
            """
            INSERT INTO working_memory (key, namespace, payload_json, owner, updated_at, ttl_sec)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(namespace, key) DO UPDATE SET
                payload_json = excluded.payload_json,
                owner = excluded.owner,
                updated_at = excluded.updated_at,
                ttl_sec = excluded.ttl_sec
            """,
            (key, namespace, payload_str, owner, now, int(ttl_sec)),
        )
        return {
            "key": key,
            "namespace": namespace,
            "payload": payload,
            "owner": owner,
            "updated_at": now,
            "ttl_sec": int(ttl_sec),
        }

    @staticmethod
    def _is_expired(updated_at_iso: str, ttl_sec: int) -> bool:
        if not ttl_sec or ttl_sec <= 0:
            return False
        try:
            ts = dt.datetime.fromisoformat(updated_at_iso.replace("Z", "+00:00"))
            age = (dt.datetime.now(dt.timezone.utc) - ts).total_seconds()
            return age > ttl_sec
        except Exception:
            return False

    def get_working_memory(self, key: str, namespace: str = "default") -> Optional[Dict[str, Any]]:
        conn = self.connect()
        row = conn.execute(
            "SELECT * FROM working_memory WHERE namespace = ? AND key = ?",
            (namespace, key),
        ).fetchone()
        if row is None:
            return None
        if self._is_expired(row["updated_at"], row["ttl_sec"]):
            conn.execute("DELETE FROM working_memory WHERE namespace = ? AND key = ?", (namespace, key))
            return None
        return {
            "key": row["key"],
            "namespace": row["namespace"],
            "payload": json.loads(row["payload_json"]),
            "owner": row["owner"],
            "updated_at": row["updated_at"],
            "ttl_sec": row["ttl_sec"],
        }

    def delete_working_memory(self, key: str, namespace: str = "default") -> bool:
        cur = self.connect().execute(
            "DELETE FROM working_memory WHERE namespace = ? AND key = ?",
            (namespace, key),
        )
        return cur.rowcount > 0

    def prune_expired_working_memory(self) -> int:
        conn = self.connect()
        rows = conn.execute("SELECT namespace, key, updated_at, ttl_sec FROM working_memory WHERE ttl_sec > 0").fetchall()
        expired = [(r["namespace"], r["key"]) for r in rows if self._is_expired(r["updated_at"], r["ttl_sec"])]
        for ns, key in expired:
            conn.execute("DELETE FROM working_memory WHERE namespace = ? AND key = ?", (ns, key))
        return len(expired)

    def list_working_memory(self, namespace: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        self.prune_expired_working_memory()
        conn = self.connect()
        if namespace:
            rows = conn.execute(
                "SELECT * FROM working_memory WHERE namespace = ? ORDER BY updated_at DESC LIMIT ?",
                (namespace, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM working_memory ORDER BY updated_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "key": r["key"],
                "namespace": r["namespace"],
                "payload": json.loads(r["payload_json"]),
                "owner": r["owner"],
                "updated_at": r["updated_at"],
                "ttl_sec": r["ttl_sec"],
            }
            for r in rows
        ]

    def enqueue_jake_to_owen(
        self,
        task_id: str,
        contract_type: str,
        payload: Dict[str, Any],
        status: str = "staged",
        priority: int = 5,
    ) -> Dict[str, Any]:
        now = utc_now_iso()
        conn = self.connect()
        cur = conn.execute(
            """
            INSERT INTO jake_to_owen_queue
                (task_id, contract_type, payload_json, status, priority, attempts, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 0, ?, ?)
            """,
            (task_id, contract_type, canonical_json(payload), status, int(priority), now, now),
        )
        item_id = int(cur.lastrowid)
        self.append_event(
            "queue.jake_to_owen.enqueued",
            {"id": item_id, "task_id": task_id, "contract_type": contract_type, "status": status},
        )
        return {
            "id": item_id,
            "task_id": task_id,
            "contract_type": contract_type,
            "payload": payload,
            "status": status,
            "priority": int(priority),
            "attempts": 0,
            "created_at": now,
            "updated_at": now,
        }

    def list_jake_to_owen(self, status: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        conn = self.connect()
        if status:
            rows = conn.execute(
                "SELECT * FROM jake_to_owen_queue WHERE status = ? ORDER BY priority ASC, id ASC LIMIT ?",
                (status, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM jake_to_owen_queue ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "id": r["id"],
                "task_id": r["task_id"],
                "contract_type": r["contract_type"],
                "payload": json.loads(r["payload_json"]),
                "status": r["status"],
                "priority": r["priority"],
                "attempts": r["attempts"],
                "created_at": r["created_at"],
                "updated_at": r["updated_at"],
            }
            for r in rows
        ]

    def update_jake_to_owen_status(self, item_id: int, status: str, increment_attempts: bool = False) -> bool:
        now = utc_now_iso()
        conn = self.connect()
        if increment_attempts:
            cur = conn.execute(
                "UPDATE jake_to_owen_queue SET status = ?, attempts = attempts + 1, updated_at = ? WHERE id = ?",
                (status, now, int(item_id)),
            )
        else:
            cur = conn.execute(
                "UPDATE jake_to_owen_queue SET status = ?, updated_at = ? WHERE id = ?",
                (status, now, int(item_id)),
            )
        return cur.rowcount > 0

    def record_owen_telemetry(
        self,
        source_seq: Optional[int],
        task_id: Optional[str],
        status: str,
        payload: Dict[str, Any],
        verified_on_rig96gb: bool = False,
    ) -> Dict[str, Any]:
        now = utc_now_iso()
        conn = self.connect()
        ver_int = 1 if verified_on_rig96gb else 0
        if source_seq is not None:
            conn.execute(
                """
                INSERT INTO owen_to_jake_telemetry
                    (source_seq, task_id, status, payload_json, verified_on_rig96gb, received_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(source_seq) DO UPDATE SET
                    task_id = COALESCE(excluded.task_id, owen_to_jake_telemetry.task_id),
                    status = excluded.status,
                    payload_json = excluded.payload_json,
                    verified_on_rig96gb = MAX(owen_to_jake_telemetry.verified_on_rig96gb, excluded.verified_on_rig96gb)
                """,
                (int(source_seq), task_id, status, canonical_json(payload), ver_int, now),
            )
            row = conn.execute(
                "SELECT * FROM owen_to_jake_telemetry WHERE source_seq = ?",
                (int(source_seq),),
            ).fetchone()
        else:
            cur = conn.execute(
                """
                INSERT INTO owen_to_jake_telemetry
                    (source_seq, task_id, status, payload_json, verified_on_rig96gb, received_at)
                VALUES (NULL, ?, ?, ?, ?, ?)
                """,
                (task_id, status, canonical_json(payload), ver_int, now),
            )
            row = conn.execute("SELECT * FROM owen_to_jake_telemetry WHERE id = ?", (cur.lastrowid,)).fetchone()
        return {
            "id": row["id"],
            "source_seq": row["source_seq"],
            "task_id": row["task_id"],
            "status": row["status"],
            "payload": json.loads(row["payload_json"]),
            "verified_on_rig96gb": bool(row["verified_on_rig96gb"]),
            "received_at": row["received_at"],
        }

    def list_owen_telemetry(self, limit: int = 30) -> List[Dict[str, Any]]:
        rows = self.connect().execute(
            "SELECT * FROM owen_to_jake_telemetry ORDER BY COALESCE(source_seq, id) DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [
            {
                "id": r["id"],
                "source_seq": r["source_seq"],
                "task_id": r["task_id"],
                "status": r["status"],
                "payload": json.loads(r["payload_json"]),
                "verified_on_rig96gb": bool(r["verified_on_rig96gb"]),
                "received_at": r["received_at"],
            }
            for r in rows
        ]

    # ------------------------------------------------------------------
    # Tier 2: Episodic Memory & Graveyard Ledger (FTS5)
    # ------------------------------------------------------------------
    def record_episode(
        self,
        actor: str,
        category: str,
        summary: str,
        payload: Optional[Dict[str, Any]] = None,
        outcome_score: float = 0.0,
        tags: str | Sequence[str] = "",
        ts: Optional[str] = None,
    ) -> Dict[str, Any]:
        when = ts or utc_now_iso()
        tag_str = ",".join(tags) if isinstance(tags, (list, tuple, set)) else str(tags or "")
        payload_obj = payload or {}
        cur = self.connect().execute(
            """
            INSERT INTO episodic_memory (ts, actor, category, summary, payload_json, outcome_score, tags)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (when, actor, category, summary, canonical_json(payload_obj), float(outcome_score), tag_str),
        )
        ep_id = int(cur.lastrowid)
        return {
            "id": ep_id,
            "ts": when,
            "actor": actor,
            "category": category,
            "summary": summary,
            "payload": payload_obj,
            "outcome_score": float(outcome_score),
            "tags": tag_str,
        }

    def search_episodes(self, query: str = "", limit: int = 10) -> List[Dict[str, Any]]:
        conn = self.connect()
        fts_q = build_fts5_query(query)
        if fts_q:
            rows = conn.execute(
                """
                SELECT e.*, bm25(episodic_fts) AS rank_score
                FROM episodic_fts
                JOIN episodic_memory e ON e.id = episodic_fts.rowid
                WHERE episodic_fts MATCH ?
                ORDER BY rank_score ASC, e.outcome_score DESC, e.id DESC
                LIMIT ?
                """,
                (fts_q, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT *, 0.0 AS rank_score FROM episodic_memory ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "id": r["id"],
                "ts": r["ts"],
                "actor": r["actor"],
                "category": r["category"],
                "summary": r["summary"],
                "payload": json.loads(r["payload_json"]),
                "outcome_score": r["outcome_score"],
                "tags": r["tags"],
                "rank_score": float(r["rank_score"]),
            }
            for r in rows
        ]

    def record_graveyard(
        self,
        approach: str,
        failure_reason: str,
        root_cause: str,
        never_repeat_rule: str,
        fingerprint: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = utc_now_iso()
        fp = (fingerprint or "").strip() or (
            "gy-" + sha256_hex(f"{approach.strip().lower()}|{root_cause.strip().lower()}")[:16]
        )
        conn = self.connect()
        conn.execute(
            """
            INSERT INTO graveyard_ledger
                (fingerprint, approach, failure_reason, root_cause, never_repeat_rule, hits, first_seen, last_seen)
            VALUES (?, ?, ?, ?, ?, 1, ?, ?)
            ON CONFLICT(fingerprint) DO UPDATE SET
                failure_reason = excluded.failure_reason,
                root_cause = excluded.root_cause,
                never_repeat_rule = excluded.never_repeat_rule,
                hits = graveyard_ledger.hits + 1,
                last_seen = excluded.last_seen
            """,
            (fp, approach, failure_reason, root_cause, never_repeat_rule, now, now),
        )
        row = conn.execute("SELECT * FROM graveyard_ledger WHERE fingerprint = ?", (fp,)).fetchone()
        self.append_event(
            "graveyard.recorded",
            {"fingerprint": fp, "hits": row["hits"], "never_repeat_rule": never_repeat_rule},
        )
        return dict(row)

    def search_graveyard(self, query: str = "", limit: int = 10) -> List[Dict[str, Any]]:
        conn = self.connect()
        fts_q = build_fts5_query(query)
        if fts_q:
            rows = conn.execute(
                """
                SELECT g.*, bm25(graveyard_fts) AS rank_score
                FROM graveyard_fts
                JOIN graveyard_ledger g ON g.id = graveyard_fts.rowid
                WHERE graveyard_fts MATCH ?
                ORDER BY rank_score ASC, g.hits DESC, g.id DESC
                LIMIT ?
                """,
                (fts_q, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT *, 0.0 AS rank_score FROM graveyard_ledger ORDER BY hits DESC, id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def list_graveyard(self, limit: int = 25) -> List[Dict[str, Any]]:
        rows = self.connect().execute(
            "SELECT * FROM graveyard_ledger ORDER BY last_seen DESC, id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Tier 3: Semantic Memory & Contradiction Resolution
    # ------------------------------------------------------------------
    @staticmethod
    def _entity_hash(entity_type: str, name: str, attributes: Dict[str, Any]) -> str:
        return sha256_hex(canonical_json({"entity_type": entity_type, "name": name, "attributes": attributes}))

    def upsert_entity(
        self,
        entity_type: str,
        name: str,
        attributes: Dict[str, Any],
        source: str,
        confidence: float = 1.0,
        valid_from: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Insert or resolve contradiction for a semantic entity."""
        return self.resolve_contradiction(
            entity_type=entity_type,
            name=name,
            new_attributes=attributes,
            source=source,
            confidence=confidence,
            valid_from=valid_from,
        )

    def resolve_contradiction(
        self,
        entity_type: str,
        name: str,
        new_attributes: Dict[str, Any],
        source: str,
        confidence: float = 1.0,
        valid_from: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Supersede stale active facts with dated provenance instead of deleting history.

        - If no active entity (`valid_to IS NULL`) exists for `(entity_type, name)`,
          creates a new active entity row.
        - If an active entity has identical `sha256`, refreshes confidence if higher
          and returns idempotently (`superseded_ids=[]`).
        - If an active entity has different attributes (`sha256` differs), closes all
          prior active rows by setting `valid_to = valid_from`, inserts the new active
          row, creates `supersedes` edges in `semantic_edges`, and logs provenance.
        """
        now = valid_from or utc_now_iso()
        attr_json = canonical_json(new_attributes)
        new_hash = self._entity_hash(entity_type, name, new_attributes)
        conn = self.connect()

        active_rows = conn.execute(
            """
            SELECT * FROM semantic_entities
            WHERE entity_type = ? AND name = ? AND valid_to IS NULL
            ORDER BY id DESC
            """,
            (entity_type, name),
        ).fetchall()

        if active_rows and all(r["sha256"] == new_hash for r in active_rows):
            primary = active_rows[0]
            best_conf = max(float(primary["confidence"]), float(confidence))
            if best_conf != float(primary["confidence"]):
                conn.execute(
                    "UPDATE semantic_entities SET confidence = ? WHERE id = ?",
                    (best_conf, primary["id"]),
                )
            return {
                "id": primary["id"],
                "entity_type": entity_type,
                "name": name,
                "attributes": json.loads(primary["attributes_json"]),
                "valid_from": primary["valid_from"],
                "valid_to": None,
                "confidence": best_conf,
                "source": primary["source"],
                "sha256": new_hash,
                "superseded_ids": [],
                "action": "unchanged",
            }

        superseded_ids: List[int] = []
        for old_row in active_rows:
            superseded_ids.append(int(old_row["id"]))
            conn.execute(
                "UPDATE semantic_entities SET valid_to = ? WHERE id = ?",
                (now, old_row["id"]),
            )

        cur = conn.execute(
            """
            INSERT INTO semantic_entities
                (entity_type, name, attributes_json, valid_from, valid_to, confidence, source, sha256)
            VALUES (?, ?, ?, ?, NULL, ?, ?, ?)
            """,
            (entity_type, name, attr_json, now, float(confidence), source, new_hash),
        )
        new_id = int(cur.lastrowid)

        for old_id in superseded_ids:
            conn.execute(
                """
                INSERT INTO semantic_edges (src_id, relation, dst_id, weight, valid_from, valid_to, source)
                VALUES (?, 'supersedes', ?, 1.0, ?, NULL, ?)
                """,
                (new_id, old_id, now, source),
            )

        action = "superseded" if superseded_ids else "created"
        if superseded_ids:
            self.append_event(
                "semantic.contradiction_resolved",
                {
                    "entity_type": entity_type,
                    "name": name,
                    "new_id": new_id,
                    "superseded_ids": superseded_ids,
                    "source": source,
                    "valid_from": now,
                },
            )
        return {
            "id": new_id,
            "entity_type": entity_type,
            "name": name,
            "attributes": new_attributes,
            "valid_from": now,
            "valid_to": None,
            "confidence": float(confidence),
            "source": source,
            "sha256": new_hash,
            "superseded_ids": superseded_ids,
            "action": action,
        }

    def add_edge(
        self,
        src_id: int,
        relation: str,
        dst_id: int,
        source: str,
        weight: float = 1.0,
        valid_from: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = valid_from or utc_now_iso()
        cur = self.connect().execute(
            """
            INSERT INTO semantic_edges (src_id, relation, dst_id, weight, valid_from, valid_to, source)
            VALUES (?, ?, ?, ?, ?, NULL, ?)
            """,
            (int(src_id), relation, int(dst_id), float(weight), now, source),
        )
        return {
            "id": int(cur.lastrowid),
            "src_id": int(src_id),
            "relation": relation,
            "dst_id": int(dst_id),
            "weight": float(weight),
            "valid_from": now,
            "valid_to": None,
            "source": source,
        }

    def get_entity_history(self, entity_type: str, name: str) -> List[Dict[str, Any]]:
        rows = self.connect().execute(
            """
            SELECT * FROM semantic_entities
            WHERE entity_type = ? AND name = ?
            ORDER BY id ASC
            """,
            (entity_type, name),
        ).fetchall()
        return [
            {
                "id": r["id"],
                "entity_type": r["entity_type"],
                "name": r["name"],
                "attributes": json.loads(r["attributes_json"]),
                "valid_from": r["valid_from"],
                "valid_to": r["valid_to"],
                "confidence": r["confidence"],
                "source": r["source"],
                "sha256": r["sha256"],
            }
            for r in rows
        ]

    def search_semantic(self, query: str = "", active_only: bool = True, limit: int = 10) -> List[Dict[str, Any]]:
        conn = self.connect()
        fts_q = build_fts5_query(query)
        active_clause = "AND s.valid_to IS NULL" if active_only else ""
        if fts_q:
            rows = conn.execute(
                f"""
                SELECT s.*, bm25(semantic_fts) AS rank_score
                FROM semantic_fts
                JOIN semantic_entities s ON s.id = semantic_fts.rowid
                WHERE semantic_fts MATCH ? {active_clause}
                ORDER BY rank_score ASC, s.confidence DESC, s.id DESC
                LIMIT ?
                """,
                (fts_q, limit),
            ).fetchall()
        else:
            where = "WHERE valid_to IS NULL" if active_only else ""
            rows = conn.execute(
                f"SELECT *, 0.0 AS rank_score FROM semantic_entities {where} ORDER BY confidence DESC, id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "id": r["id"],
                "entity_type": r["entity_type"],
                "name": r["name"],
                "attributes": json.loads(r["attributes_json"]),
                "valid_from": r["valid_from"],
                "valid_to": r["valid_to"],
                "confidence": r["confidence"],
                "source": r["source"],
                "sha256": r["sha256"],
                "rank_score": float(r["rank_score"]),
            }
            for r in rows
        ]

    # ------------------------------------------------------------------
    # Tier 4: Procedural Memory
    # ------------------------------------------------------------------
    def upsert_procedural_skill(
        self,
        skill_id: str,
        kind: str,
        path: str,
        version: str = "1.0",
        status: str = "active",
    ) -> Dict[str, Any]:
        now = utc_now_iso()
        conn = self.connect()
        conn.execute(
            """
            INSERT INTO procedural_skills
                (skill_id, kind, version, path, success_count, failure_count, quality_score, status, updated_at)
            VALUES (?, ?, ?, ?, 0, 0, 1.0, ?, ?)
            ON CONFLICT(skill_id) DO UPDATE SET
                kind = excluded.kind,
                version = excluded.version,
                path = excluded.path,
                status = excluded.status,
                updated_at = excluded.updated_at
            """,
            (skill_id, kind, version, path, status, now),
        )
        row = conn.execute("SELECT * FROM procedural_skills WHERE skill_id = ?", (skill_id,)).fetchone()
        return dict(row)

    def record_skill_outcome(self, skill_id: str, success: bool) -> Optional[Dict[str, Any]]:
        now = utc_now_iso()
        conn = self.connect()
        row = conn.execute("SELECT * FROM procedural_skills WHERE skill_id = ?", (skill_id,)).fetchone()
        if row is None:
            return None
        succ = int(row["success_count"]) + (1 if success else 0)
        fail = int(row["failure_count"]) + (0 if success else 1)
        total = succ + fail
        q_score = round((succ + 1.0) / (total + 1.0), 4)
        conn.execute(
            """
            UPDATE procedural_skills
            SET success_count = ?, failure_count = ?, quality_score = ?, updated_at = ?
            WHERE skill_id = ?
            """,
            (succ, fail, q_score, now, skill_id),
        )
        updated = conn.execute("SELECT * FROM procedural_skills WHERE skill_id = ?", (skill_id,)).fetchone()
        return dict(updated)

    def refresh_procedural_skills_from_disk(
        self,
        skill_root: str = DEFAULT_SKILL_ROOT,
        step_lib_dir: str = DEFAULT_STEP_SKILLS_GLOB_DIR,
    ) -> Dict[str, int]:
        """Discover JakeBrain umbrella + jb-* step skills on disk and sync to Tier 4."""
        synced = 0
        root_md = Path(skill_root) / "SKILL.md"
        if root_md.is_file():
            self.upsert_procedural_skill("jakebrain", kind="meta-skill", path=str(root_md), version="20.0")
            synced += 1
        lib_path = Path(step_lib_dir)
        if lib_path.is_dir():
            for child in sorted(lib_path.glob("jb-*")):
                skill_md = child / "SKILL.md"
                if skill_md.is_file():
                    self.upsert_procedural_skill(child.name, kind="step-skill", path=str(skill_md), version="20.0")
                    synced += 1
        return {"synced": synced}

    def list_procedural_skills(self, limit: int = 100) -> List[Dict[str, Any]]:
        rows = self.connect().execute(
            "SELECT * FROM procedural_skills ORDER BY quality_score DESC, skill_id ASC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Execution & Durability: Checkpoints, Heartbeats, Breakers, DLQ, Verdicts
    # ------------------------------------------------------------------
    def save_checkpoint(
        self,
        task_id: str,
        current_step: int,
        stage: int,
        status: str,
        title: str = "",
        owner: str = "Jake",
        dag: Optional[Dict[str, Any]] = None,
        context: Optional[Dict[str, Any]] = None,
        last_error: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not (1 <= int(current_step) <= 95):
            raise ValueError(f"current_step must be in 1..95, got {current_step}")
        if not (1 <= int(stage) <= 8):
            raise ValueError(f"stage must be in 1..8, got {stage}")
        now = utc_now_iso()
        conn = self.connect()
        existing = conn.execute("SELECT * FROM task_checkpoints WHERE task_id = ?", (task_id,)).fetchone()
        resolved_title = title or (existing["title"] if existing else task_id)
        dag_obj = dag if dag is not None else (json.loads(existing["dag_json"]) if existing else {})
        ctx_obj = context if context is not None else (json.loads(existing["context_json"]) if existing else {})
        conn.execute(
            """
            INSERT INTO task_checkpoints
                (task_id, title, current_step, stage, status, owner, dag_json, context_json, last_error, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(task_id) DO UPDATE SET
                title = excluded.title,
                current_step = excluded.current_step,
                stage = excluded.stage,
                status = excluded.status,
                owner = excluded.owner,
                dag_json = excluded.dag_json,
                context_json = excluded.context_json,
                last_error = excluded.last_error,
                updated_at = excluded.updated_at
            """,
            (
                task_id,
                resolved_title,
                int(current_step),
                int(stage),
                status,
                owner,
                canonical_json(dag_obj),
                canonical_json(ctx_obj),
                last_error,
                now,
            ),
        )
        self.append_event(
            "checkpoint.saved",
            {"task_id": task_id, "step": int(current_step), "stage": int(stage), "status": status, "owner": owner},
            actor=owner,
        )
        return self.get_checkpoint(task_id)  # type: ignore[return-value]

    def get_checkpoint(self, task_id: str) -> Optional[Dict[str, Any]]:
        row = self.connect().execute("SELECT * FROM task_checkpoints WHERE task_id = ?", (task_id,)).fetchone()
        if row is None:
            return None
        return {
            "task_id": row["task_id"],
            "title": row["title"],
            "current_step": row["current_step"],
            "stage": row["stage"],
            "status": row["status"],
            "owner": row["owner"],
            "dag": json.loads(row["dag_json"]),
            "context": json.loads(row["context_json"]),
            "last_error": row["last_error"],
            "updated_at": row["updated_at"],
        }

    def get_latest_checkpoint(self) -> Optional[Dict[str, Any]]:
        row = self.connect().execute(
            "SELECT task_id FROM task_checkpoints ORDER BY updated_at DESC, rowid DESC LIMIT 1"
        ).fetchone()
        if row is None:
            return None
        return self.get_checkpoint(row["task_id"])

    def list_checkpoints(self, active_only: bool = False, limit: int = 25) -> List[Dict[str, Any]]:
        conn = self.connect()
        if active_only:
            rows = conn.execute(
                """
                SELECT * FROM task_checkpoints
                WHERE status NOT IN ('completed', 'done', 'cancelled', 'dropped')
                ORDER BY updated_at DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM task_checkpoints ORDER BY updated_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "task_id": r["task_id"],
                "title": r["title"],
                "current_step": r["current_step"],
                "stage": r["stage"],
                "status": r["status"],
                "owner": r["owner"],
                "dag": json.loads(r["dag_json"]),
                "context": json.loads(r["context_json"]),
                "last_error": r["last_error"],
                "updated_at": r["updated_at"],
            }
            for r in rows
        ]

    def update_heartbeat(
        self,
        service: str,
        status: str = "healthy",
        details: Optional[Dict[str, Any]] = None,
        pid: Optional[int] = None,
    ) -> Dict[str, Any]:
        now = utc_now_iso()
        proc_pid = int(pid if pid is not None else os.getpid())
        det_obj = details or {}
        self.connect().execute(
            """
            INSERT INTO heartbeats (service, pid, status, details_json, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(service) DO UPDATE SET
                pid = excluded.pid,
                status = excluded.status,
                details_json = excluded.details_json,
                updated_at = excluded.updated_at
            """,
            (service, proc_pid, status, canonical_json(det_obj), now),
        )
        return {
            "service": service,
            "pid": proc_pid,
            "status": status,
            "details": det_obj,
            "updated_at": now,
        }

    def get_heartbeat(self, service: str) -> Optional[Dict[str, Any]]:
        row = self.connect().execute("SELECT * FROM heartbeats WHERE service = ?", (service,)).fetchone()
        if row is None:
            return None
        return {
            "service": row["service"],
            "pid": row["pid"],
            "status": row["status"],
            "details": json.loads(row["details_json"]),
            "updated_at": row["updated_at"],
        }

    def list_heartbeats(self) -> List[Dict[str, Any]]:
        rows = self.connect().execute("SELECT * FROM heartbeats ORDER BY updated_at DESC").fetchall()
        return [
            {
                "service": r["service"],
                "pid": r["pid"],
                "status": r["status"],
                "details": json.loads(r["details_json"]),
                "updated_at": r["updated_at"],
            }
            for r in rows
        ]

    def get_circuit_breaker(self, target: str) -> Optional[Dict[str, Any]]:
        row = self.connect().execute("SELECT * FROM circuit_breakers WHERE target = ?", (target,)).fetchone()
        return dict(row) if row else None

    def upsert_circuit_breaker(
        self,
        target: str,
        state: str,
        failure_count: int,
        opened_at: Optional[str] = None,
        cooldown_sec: int = 60,
        last_error: Optional[str] = None,
    ) -> Dict[str, Any]:
        self.connect().execute(
            """
            INSERT INTO circuit_breakers (target, state, failure_count, opened_at, cooldown_sec, last_error)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(target) DO UPDATE SET
                state = excluded.state,
                failure_count = excluded.failure_count,
                opened_at = excluded.opened_at,
                cooldown_sec = excluded.cooldown_sec,
                last_error = excluded.last_error
            """,
            (target, state, int(failure_count), opened_at, int(cooldown_sec), last_error),
        )
        return self.get_circuit_breaker(target)  # type: ignore[return-value]

    def list_circuit_breakers(self) -> List[Dict[str, Any]]:
        rows = self.connect().execute("SELECT * FROM circuit_breakers ORDER BY target ASC").fetchall()
        return [dict(r) for r in rows]

    def enqueue_dlq(
        self,
        source_queue: str,
        item_id: str,
        payload: Dict[str, Any],
        error: str,
        retry_count: int = 0,
    ) -> Dict[str, Any]:
        now = utc_now_iso()
        cur = self.connect().execute(
            """
            INSERT INTO dead_letter_queue
                (source_queue, item_id, payload_json, error, retry_count, status, created_at)
            VALUES (?, ?, ?, ?, ?, 'pending', ?)
            """,
            (source_queue, str(item_id), canonical_json(payload), error, int(retry_count), now),
        )
        dlq_id = int(cur.lastrowid)
        self.append_event(
            "dlq.enqueued",
            {"id": dlq_id, "source_queue": source_queue, "item_id": str(item_id), "error": error},
        )
        return {
            "id": dlq_id,
            "source_queue": source_queue,
            "item_id": str(item_id),
            "payload": payload,
            "error": error,
            "retry_count": int(retry_count),
            "status": "pending",
            "created_at": now,
        }

    def list_dlq(self, status: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        conn = self.connect()
        if status:
            rows = conn.execute(
                "SELECT * FROM dead_letter_queue WHERE status = ? ORDER BY id ASC LIMIT ?",
                (status, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM dead_letter_queue ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "id": r["id"],
                "source_queue": r["source_queue"],
                "item_id": r["item_id"],
                "payload": json.loads(r["payload_json"]),
                "error": r["error"],
                "retry_count": r["retry_count"],
                "status": r["status"],
                "created_at": r["created_at"],
            }
            for r in rows
        ]

    def update_dlq_status(self, dlq_id: int, status: str, retry_count: Optional[int] = None) -> bool:
        conn = self.connect()
        if retry_count is not None:
            cur = conn.execute(
                "UPDATE dead_letter_queue SET status = ?, retry_count = ? WHERE id = ?",
                (status, int(retry_count), int(dlq_id)),
            )
        else:
            cur = conn.execute(
                "UPDATE dead_letter_queue SET status = ? WHERE id = ?",
                (status, int(dlq_id)),
            )
        return cur.rowcount > 0

    def save_council_verdict(
        self,
        run_id: str,
        mode: str,
        question: str,
        recommendation: str,
        dissent: str,
        scores: Dict[str, Any],
        seats: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        now = utc_now_iso()
        conn = self.connect()
        conn.execute(
            """
            INSERT INTO council_verdicts
                (run_id, mode, question, recommendation, dissent, scores_json, seats_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(run_id) DO UPDATE SET
                mode = excluded.mode,
                question = excluded.question,
                recommendation = excluded.recommendation,
                dissent = excluded.dissent,
                scores_json = excluded.scores_json,
                seats_json = excluded.seats_json
            """,
            (
                run_id,
                mode,
                question,
                recommendation,
                dissent,
                canonical_json(scores),
                canonical_json(seats),
                now,
            ),
        )
        row = conn.execute("SELECT * FROM council_verdicts WHERE run_id = ?", (run_id,)).fetchone()
        self.append_event("council.verdict_saved", {"run_id": run_id, "mode": mode, "recommendation": recommendation})
        return {
            "id": row["id"],
            "run_id": row["run_id"],
            "mode": row["mode"],
            "question": row["question"],
            "recommendation": row["recommendation"],
            "dissent": row["dissent"],
            "scores": json.loads(row["scores_json"]),
            "seats": json.loads(row["seats_json"]),
            "created_at": row["created_at"],
        }

    def get_council_verdict(self, run_id: str) -> Optional[Dict[str, Any]]:
        row = self.connect().execute("SELECT * FROM council_verdicts WHERE run_id = ?", (run_id,)).fetchone()
        if row is None:
            return None
        return {
            "id": row["id"],
            "run_id": row["run_id"],
            "mode": row["mode"],
            "question": row["question"],
            "recommendation": row["recommendation"],
            "dissent": row["dissent"],
            "scores": json.loads(row["scores_json"]),
            "seats": json.loads(row["seats_json"]),
            "created_at": row["created_at"],
        }

    # ------------------------------------------------------------------
    # Stage-1 Context Hydration & Diagnostics
    # ------------------------------------------------------------------
    def counts_summary(self) -> Dict[str, Any]:
        self.prune_expired_working_memory()
        conn = self.connect()
        journal_mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]

        def _cnt(sql: str) -> int:
            return int(conn.execute(sql).fetchone()[0])

        event_lines = 0
        if self.events_path.exists():
            with self.events_path.open("r", encoding="utf-8") as fh:
                event_lines = sum(1 for ln in fh if ln.strip())

        return {
            "db_path": str(self.db_path),
            "events_path": str(self.events_path),
            "journal_mode": str(journal_mode).lower(),
            "tier1_working": {
                "working_memory": _cnt("SELECT COUNT(*) FROM working_memory"),
                "jake_to_owen_staged": _cnt("SELECT COUNT(*) FROM jake_to_owen_queue WHERE status = 'staged'"),
                "jake_to_owen_total": _cnt("SELECT COUNT(*) FROM jake_to_owen_queue"),
                "owen_to_jake_telemetry": _cnt("SELECT COUNT(*) FROM owen_to_jake_telemetry"),
            },
            "tier2_episodic": {
                "episodic_memory": _cnt("SELECT COUNT(*) FROM episodic_memory"),
                "graveyard_ledger": _cnt("SELECT COUNT(*) FROM graveyard_ledger"),
            },
            "tier3_semantic": {
                "active_entities": _cnt("SELECT COUNT(*) FROM semantic_entities WHERE valid_to IS NULL"),
                "historical_entities": _cnt("SELECT COUNT(*) FROM semantic_entities WHERE valid_to IS NOT NULL"),
                "semantic_edges": _cnt("SELECT COUNT(*) FROM semantic_edges"),
            },
            "tier4_procedural": {
                "procedural_skills": _cnt("SELECT COUNT(*) FROM procedural_skills"),
            },
            "durability": {
                "active_checkpoints": _cnt(
                    "SELECT COUNT(*) FROM task_checkpoints WHERE status NOT IN ('completed', 'done', 'cancelled', 'dropped')"
                ),
                "total_checkpoints": _cnt("SELECT COUNT(*) FROM task_checkpoints"),
                "heartbeats": _cnt("SELECT COUNT(*) FROM heartbeats"),
                "circuit_breakers_open": _cnt("SELECT COUNT(*) FROM circuit_breakers WHERE state != 'CLOSED'"),
                "dlq_pending": _cnt("SELECT COUNT(*) FROM dead_letter_queue WHERE status = 'pending'"),
                "council_verdicts": _cnt("SELECT COUNT(*) FROM council_verdicts"),
                "event_log_entries": event_lines,
            },
        }

    def hydrate_context(
        self,
        query: str = "",
        limit: int = 8,
        heuristics_fn: Optional[Callable[[str, int], List[Dict[str, Any]]]] = None,
    ) -> Dict[str, Any]:
        """Compile a compact Stage-1 hydration packet across all memory tiers."""
        lim = max(1, int(limit))
        working = self.list_working_memory(limit=lim)
        checkpoints = self.list_checkpoints(active_only=True, limit=lim)
        episodes = self.search_episodes(query=query, limit=lim)
        graveyard = self.search_graveyard(query=query, limit=lim)
        semantic = self.search_semantic(query=query, active_only=True, limit=lim)

        heuristics: List[Dict[str, Any]] = []
        if heuristics_fn is not None:
            heuristics = heuristics_fn(query, lim)

        return {
            "hydrated_at": utc_now_iso(),
            "query": query,
            "limit": lim,
            "working_memory": working,
            "active_checkpoints": checkpoints,
            "episodic_matches": episodes,
            "graveyard_warnings": graveyard,
            "semantic_facts": semantic,
            "learned_heuristics": heuristics,
            "summary_counts": {
                "working": len(working),
                "checkpoints": len(checkpoints),
                "episodic": len(episodes),
                "graveyard": len(graveyard),
                "semantic": len(semantic),
                "heuristics": len(heuristics),
            },
        }
