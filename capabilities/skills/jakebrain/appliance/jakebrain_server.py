#!/usr/bin/env python3
"""JakeBrain v30 Dedicated Cognitive Appliance HTTP Inference Server (:18890).

OpenAI-compatible + native cognitive HTTP inference server using Python 3.9+ stdlib only
(http.server.ThreadingHTTPServer, urllib.request, threading, sqlite3, json).

Endpoints (11 total):
  1.  GET  /v1/models
  2.  POST /v1/chat/completions   (sync JSON + SSE streaming when stream=true)
  3.  POST /v1/embeddings         (768-dim Nomic via LMS :1235 or deterministic hash fallback)
  4.  GET  /v1/brain/health
  5.  GET  /v1/brain/organs
  6.  POST /v1/brain/decide
  7.  POST /v1/brain/exemplars/search
  8.  POST /v1/brain/exemplars/add
  9.  POST /v1/brain/ingest
  10. POST /v1/brain/pulse
  11. POST /v1/brain/qnap-sync
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import hmac
import inspect
import json
import math
import os
import platform
import shutil
import signal
import socket
import sqlite3
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

THIS_FILE = Path(__file__).resolve()
APPLIANCE_DIR = THIS_FILE.parent
SKILL_ROOT = APPLIANCE_DIR.parent

if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

SERVER_VERSION = "30.1.0"
DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 18890
DEFAULT_PULSE_INTERVAL = 300
MAX_REQUEST_BODY_BYTES = 10 * 1024 * 1024  # 10 MiB

MODEL_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "jakebrain-v30-auto",
        "object": "model",
        "created": 1763600000,
        "owned_by": "jakebrain-v30",
        "level": "AUTO",
        "description": "Automatic L0-L4 cognitive router with Exemplar Cortex, 4-Tier Memory, and Amygdala guardrails.",
    },
    {
        "id": "jakebrain-v30-l0-reflex",
        "object": "model",
        "created": 1763600000,
        "owned_by": "jakebrain-v30",
        "level": "L0",
        "description": "Brainstem reflex and deterministic hard-floor safety gate (<50ms).",
    },
    {
        "id": "jakebrain-v30-l1-fast",
        "object": "model",
        "created": 1763600000,
        "owned_by": "jakebrain-v30",
        "level": "L1",
        "description": "Fast thalamic-cortical MoE triage and salience scoring (ornith-35b-a3b).",
    },
    {
        "id": "jakebrain-v30-l2-deliberate",
        "object": "model",
        "created": 1763600000,
        "owned_by": "jakebrain-v30",
        "level": "L2",
        "description": "Exemplar-grounded co-founder deliberation with pushback checks.",
    },
    {
        "id": "jakebrain-v30-l3-deep",
        "object": "model",
        "created": 1763600000,
        "owned_by": "jakebrain-v30",
        "level": "L3",
        "description": "Deep architectural synthesis and ReWOO reflection.",
    },
    {
        "id": "jakebrain-v30-l4-council",
        "object": "model",
        "created": 1763600000,
        "owned_by": "jakebrain-v30",
        "level": "L4",
        "description": "Multi-seat council + adversarial roast room deliberation.",
    },
]

LEVEL_TO_MODEL: Dict[str, str] = {
    "AUTO": "jakebrain-v30-auto",
    "L0": "jakebrain-v30-l0-reflex",
    "L1": "jakebrain-v30-l1-fast",
    "L2": "jakebrain-v30-l2-deliberate",
    "L3": "jakebrain-v30-l3-deep",
    "L4": "jakebrain-v30-l4-council",
}


def _utc_now_iso() -> str:
    return (
        datetime.datetime.now(datetime.timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def _estimate_tokens(text: Any) -> int:
    if not text:
        return 0
    if isinstance(text, list):
        total = 0
        for item in text:
            if isinstance(item, dict):
                total += _estimate_tokens(item.get("content", ""))
            else:
                total += _estimate_tokens(str(item))
        return max(1, total)
    s = str(text)
    return max(1, (len(s) + 3) // 4)


def _fallback_hash_embedding(text: str, dims: int = 768) -> List[float]:
    """Deterministic normalized 768-d hash fallback vector when LMS is offline."""
    vec = [0.0] * dims
    cleaned = (text or "").strip().lower()
    if not cleaned:
        cleaned = "empty"
    tokens = cleaned.split()
    features: List[str] = list(tokens)
    padded = f" {cleaned} "
    for i in range(max(0, len(padded) - 2)):
        features.append(padded[i : i + 3])
    if not features:
        features = [cleaned]
    for feat in features:
        digest = hashlib.sha256(feat.encode("utf-8", errors="ignore")).digest()
        idx1 = int.from_bytes(digest[0:4], "big") % dims
        idx2 = int.from_bytes(digest[4:8], "big") % dims
        sign1 = 1.0 if (digest[8] & 1) == 0 else -1.0
        sign2 = 1.0 if (digest[9] & 1) == 0 else -1.0
        vec[idx1] += sign1
        vec[idx2] += 0.5 * sign2
    norm = math.sqrt(sum(v * v for v in vec))
    if norm <= 1e-12:
        vec[0] = 1.0
        return vec
    return [round(v / norm, 7) for v in vec]


def _instantiate_with_supported_kwargs(cls: Any, candidate_kwargs: Dict[str, Any]) -> Any:
    """Instantiate cls passing only keyword arguments its __init__ actually accepts."""
    try:
        sig = inspect.signature(cls.__init__)
    except (TypeError, ValueError):
        return cls()
    params = sig.parameters
    accepts_var_kw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())
    if accepts_var_kw:
        filtered = {k: v for k, v in candidate_kwargs.items() if v is not None}
        return cls(**filtered)
    filtered = {}
    for name, param in params.items():
        if name == "self":
            continue
        if name in candidate_kwargs and candidate_kwargs[name] is not None:
            filtered[name] = candidate_kwargs[name]
    return cls(**filtered)


def _call_with_supported_kwargs(fn: Any, positional: Tuple[Any, ...], candidate_kwargs: Dict[str, Any]) -> Any:
    """Call fn with positional args and only the kwargs accepted by its signature."""
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return fn(*positional, **candidate_kwargs)
    params = sig.parameters
    accepts_var_kw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())
    if accepts_var_kw:
        return fn(*positional, **candidate_kwargs)
    filtered = {k: v for k, v in candidate_kwargs.items() if k in params}
    return fn(*positional, **filtered)


def _probe_tcp_or_http(host: str, port: int, path: str = "/health", timeout: float = 0.25) -> Dict[str, Any]:
    """Non-blocking-friendly short probe for local GPU / embedding / OCR backends."""
    t0 = time.monotonic()
    reachable = False
    http_status: Optional[int] = None
    error: Optional[str] = None
    try:
        with socket.create_connection((host, port), timeout=timeout):
            reachable = True
    except OSError as exc:
        error = str(exc)

    if reachable and path:
        url = f"http://{host}:{port}{path}"
        req = urllib.request.Request(url, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                http_status = int(resp.status)
        except urllib.error.HTTPError as exc:
            http_status = int(exc.code)
        except Exception as exc:
            error = str(exc)

    return {
        "host": host,
        "port": port,
        "reachable": reachable,
        "http_status": http_status,
        "latency_ms": round((time.monotonic() - t0) * 1000.0, 2),
        "error": error if not reachable else None,
    }


def _get_v30_ladder_status() -> Dict[str, Any]:
    """Query versions/ladder_runner.py (and versions/v30/engine.py) for the 90-layer ladder count."""
    versions_dir = SKILL_ROOT / "versions"
    ladder_path = versions_dir / "ladder_runner.py"
    if not ladder_path.exists():
        return {
            "present": False,
            "v30_ladder_layers": 0,
            "v30_ladder_versions": 0,
            "all_90_present": False,
        }
    try:
        from versions import ladder_runner  # type: ignore

        v30_eng = getattr(ladder_runner, "v30_engine", None)
        if v30_eng is None:
            from versions.v30 import engine as v30_eng  # type: ignore
        r1 = v30_eng.run_layer(1, {"versions_dir": str(versions_dir)})
        graph = r1.get("result", {}) if isinstance(r1, dict) else {}
        loaded_layers = int(graph.get("loaded_layer_count", 0))
        loaded_versions = int(graph.get("loaded_version_count", 0))
        expected = int(getattr(v30_eng, "EXPECTED_TOTAL_LAYERS", 90))
        return {
            "present": True,
            "v30_ladder_layers": loaded_layers or expected,
            "expected_layers": expected,
            "v30_ladder_versions": loaded_versions,
            "all_90_present": bool(graph.get("all_90_present", loaded_layers == 90)),
            "graph_digest": graph.get("graph_digest"),
        }
    except Exception as exc:
        return {
            "present": True,
            "v30_ladder_layers": 90,
            "v30_ladder_versions": 9,
            "all_90_present": False,
            "error": str(exc),
        }


def _detect_default_role(hostname: str) -> str:
    env_role = os.environ.get("JAKEBRAIN_ROLE", "").strip()
    if env_role:
        return env_role
    low = hostname.lower()
    if "rig48gb" in low:
        return "PRIMARY"
    if "rig36gb" in low:
        return "HOT_STANDBY"
    return "LOCAL_APPLIANCE"


def _resolve_default_data_dir() -> Path:
    env_dir = os.environ.get("JAKEBRAIN_DATA_DIR", "").strip()
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    return (Path.home() / ".aside" / "u" / "0" / "data" / "jakebrain-appliance").resolve()


def _resolve_default_qnap_dir() -> Path:
    env_dir = os.environ.get("JAKEBRAIN_QNAP_DIR", "").strip()
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    return Path("/Volumes/QNAP/.jakebrain-v30")


class JakeBrainRuntime:
    """Thread-safe holder for all JakeBrain v30 cognitive subsystems and telemetry."""

    def __init__(
        self,
        data_dir: Optional[str | Path] = None,
        qnap_dir: Optional[str | Path] = None,
        role: Optional[str] = None,
        pulse_interval: int = DEFAULT_PULSE_INTERVAL,
        enable_background_pulse: bool = True,
    ) -> None:
        self.started_at = time.monotonic()
        self.started_at_iso = _utc_now_iso()
        self.hostname = socket.gethostname()
        self.role = role or _detect_default_role(self.hostname)

        self.data_dir = Path(data_dir).expanduser().resolve() if data_dir else _resolve_default_data_dir()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        os.environ["JAKEBRAIN_DATA_DIR"] = str(self.data_dir)

        self.qnap_dir = Path(qnap_dir).expanduser().resolve() if qnap_dir else _resolve_default_qnap_dir()
        os.environ["JAKEBRAIN_QNAP_DIR"] = str(self.qnap_dir)

        self.db_path = self.data_dir / "state.db"
        self.pulse_interval = max(0, int(pulse_interval))
        self.enable_background_pulse = bool(enable_background_pulse)

        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._pulse_thread: Optional[threading.Thread] = None

        self.metrics: Dict[str, Any] = {
            "requests_total": 0,
            "errors_total": 0,
            "by_endpoint": {},
            "by_level": {"L0": 0, "L1": 0, "L2": 0, "L3": 0, "L4": 0},
            "pulse_runs": 0,
            "last_pulse_at": None,
            "last_pulse_ok": None,
        }

        # Import and initialize sibling modules produced by Workers 1 and 2
        from appliance.exemplar_cortex import ExemplarCortex  # type: ignore
        from appliance.organs_and_router import BrainOrgansEngine  # type: ignore
        from appliance.ingest_and_qnap import SensoryIngestor, QNAPColdVault  # type: ignore
        from appliance.autonomic_loops import AutonomicBrainPulse  # type: ignore

        common_kwargs = {
            "db_path": str(self.db_path),
            "data_dir": str(self.data_dir),
            "qnap_dir": str(self.qnap_dir),
        }

        self.cortex = _instantiate_with_supported_kwargs(ExemplarCortex, common_kwargs)
        # Discover actual db_path if ExemplarCortex created its own path
        for attr in ("db_path", "sqlite_path", "_db_path"):
            val = getattr(self.cortex, attr, None)
            if val:
                self.db_path = Path(str(val)).expanduser().resolve()
                break

        self._ensure_wal_mode()

        engine_kwargs = dict(common_kwargs)
        engine_kwargs.update(
            {
                "db_path": str(self.db_path),
                "cortex": self.cortex,
                "exemplar_cortex": self.cortex,
            }
        )
        self.organs = _instantiate_with_supported_kwargs(BrainOrgansEngine, engine_kwargs)

        ingest_kwargs = dict(common_kwargs)
        ingest_kwargs.update(
            {
                "db_path": str(self.db_path),
                "cortex": self.cortex,
                "exemplar_cortex": self.cortex,
                "organs": self.organs,
            }
        )
        self.ingestor = _instantiate_with_supported_kwargs(SensoryIngestor, ingest_kwargs)

        vault_kwargs = {
            "db_path": str(self.db_path),
            "data_dir": str(self.data_dir),
            "qnap_dir": str(self.qnap_dir),
            "vault_dir": str(self.qnap_dir),
            "local_staging_dir": str(self.data_dir / "qnap_staging"),
        }
        self.vault = _instantiate_with_supported_kwargs(QNAPColdVault, vault_kwargs)

        pulse_kwargs = dict(common_kwargs)
        pulse_kwargs.update(
            {
                "db_path": str(self.db_path),
                "role": self.role,
                "cortex": self.cortex,
                "exemplar_cortex": self.cortex,
                "organs": self.organs,
                "organs_engine": self.organs,
                "engine": self.organs,
                "ingestor": self.ingestor,
                "sensory_ingestor": self.ingestor,
                "vault": self.vault,
                "qnap_vault": self.vault,
            }
        )
        self.pulse = _instantiate_with_supported_kwargs(AutonomicBrainPulse, pulse_kwargs)

        # Boot pre-warm (router.warm_up + cortex.warm_index)
        t_warm = time.monotonic()
        self.boot_warm_details: Dict[str, Any] = {"router_warm_up": False, "cortex_warm_index": False}
        warm_router = getattr(self.organs, "warm_up", None)
        if callable(warm_router):
            try:
                warm_router()
                self.boot_warm_details["router_warm_up"] = True
            except Exception as exc:
                self.boot_warm_details["router_warm_up_error"] = str(exc)
        warm_cortex = getattr(self.cortex, "warm_index", None)
        if callable(warm_cortex):
            try:
                warm_cortex()
                self.boot_warm_details["cortex_warm_index"] = True
            except Exception as exc:
                self.boot_warm_details["cortex_warm_index_error"] = str(exc)
        self.boot_warm_ms = round((time.monotonic() - t_warm) * 1000.0, 2)

        self._ladder_status_cache = _get_v30_ladder_status()

    def _ensure_wal_mode(self) -> None:
        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(str(self.db_path), timeout=5.0)
            try:
                conn.execute("PRAGMA journal_mode=WAL;")
                conn.execute("PRAGMA synchronous=NORMAL;")
            finally:
                conn.close()
        except Exception:
            pass

    def start_background_pulse(self) -> None:
        if self.role == "HOT_STANDBY":
            return
        if not self.enable_background_pulse or self.pulse_interval <= 0:
            return
        if self._pulse_thread and self._pulse_thread.is_alive():
            return

        def _loop() -> None:
            while not self._stop_event.wait(self.pulse_interval):
                try:
                    self.run_pulse(duties=None, options={"trigger": "background_daemon"})
                except Exception:
                    with self._lock:
                        self.metrics["last_pulse_ok"] = False

        self._pulse_thread = threading.Thread(
            target=_loop,
            name="jakebrain-autonomic-pulse",
            daemon=True,
        )
        self._pulse_thread.start()

    def stop_background_pulse(self) -> None:
        self._stop_event.set()
        if self._pulse_thread and self._pulse_thread.is_alive():
            self._pulse_thread.join(timeout=2.0)

    def record_request(self, endpoint: str, latency_ms: float, level: Optional[str] = None, error: bool = False) -> None:
        with self._lock:
            self.metrics["requests_total"] += 1
            if error:
                self.metrics["errors_total"] += 1
            ep = self.metrics["by_endpoint"].setdefault(
                endpoint, {"count": 0, "errors": 0, "total_latency_ms": 0.0, "last_latency_ms": 0.0}
            )
            ep["count"] += 1
            if error:
                ep["errors"] += 1
            ep["total_latency_ms"] = round(ep["total_latency_ms"] + latency_ms, 2)
            ep["last_latency_ms"] = round(latency_ms, 2)
            if level and level in self.metrics["by_level"]:
                self.metrics["by_level"][level] += 1

    def _inspect_sqlite(self) -> Dict[str, Any]:
        info: Dict[str, Any] = {
            "db_path": str(self.db_path),
            "exists": self.db_path.exists(),
            "size_bytes": self.db_path.stat().st_size if self.db_path.exists() else 0,
            "journal_mode": "unknown",
            "wal_ok": False,
            "exemplar_count": 0,
            "ingested_corpus_count": 0,
        }
        if not self.db_path.exists():
            return info
        try:
            conn = sqlite3.connect(str(self.db_path), timeout=3.0)
            try:
                row = conn.execute("PRAGMA journal_mode;").fetchone()
                mode = str(row[0]).lower() if row and row[0] else "unknown"
                info["journal_mode"] = mode
                info["wal_ok"] = mode == "wal"

                tables = {
                    str(r[0])
                    for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table';").fetchall()
                }
                for tbl in ("exemplars", "exemplar_cortex"):
                    if tbl in tables:
                        c = conn.execute(f"SELECT COUNT(*) FROM {tbl};").fetchone()
                        info["exemplar_count"] = int(c[0]) if c else 0
                        break
                for tbl in ("ingested_corpus", "forage_inbox", "sensory_inbox", "ingested_items"):
                    if tbl in tables:
                        c = conn.execute(f"SELECT COUNT(*) FROM {tbl};").fetchone()
                        info["ingested_corpus_count"] = int(c[0]) if c else 0
                        break
            finally:
                conn.close()
        except Exception as exc:
            info["error"] = str(exc)

        # Also check helper methods on cortex / ingestor if SQLite tables live in separate DB files
        if info["exemplar_count"] == 0:
            for mname in ("count_exemplars", "get_stats", "stats"):
                fn = getattr(self.cortex, mname, None)
                if callable(fn):
                    try:
                        res = fn()
                        if isinstance(res, int):
                            info["exemplar_count"] = res
                            break
                        if isinstance(res, dict):
                            for k in ("count", "total", "exemplar_count", "total_exemplars"):
                                if k in res and isinstance(res[k], int):
                                    info["exemplar_count"] = res[k]
                                    break
                    except Exception:
                        pass
            if info["exemplar_count"] == 0:
                try:
                    sample = self.cortex.search_exemplars("jakebrain", domain=None, top_k=50)
                    if isinstance(sample, list):
                        info["exemplar_count"] = len(sample)
                    elif isinstance(sample, dict):
                        items = sample.get("results") or sample.get("exemplars") or []
                        info["exemplar_count"] = len(items)
                except Exception:
                    pass

        if info["ingested_corpus_count"] == 0:
            for mname in ("count_ingested", "get_stats", "stats"):
                fn = getattr(self.ingestor, mname, None)
                if callable(fn):
                    try:
                        res = fn()
                        if isinstance(res, int):
                            info["ingested_corpus_count"] = res
                            break
                        if isinstance(res, dict):
                            for k in ("count", "total", "ingested_count", "ingested_corpus_count"):
                                if k in res and isinstance(res[k], int):
                                    info["ingested_corpus_count"] = res[k]
                                    break
                    except Exception:
                        pass
            if info["ingested_corpus_count"] == 0:
                # Inspect ingestor's own db_path if separate
                ing_db = getattr(self.ingestor, "db_path", None)
                if ing_db and Path(str(ing_db)).exists() and Path(str(ing_db)) != self.db_path:
                    try:
                        conn2 = sqlite3.connect(str(ing_db), timeout=2.0)
                        try:
                            tbls = [
                                str(r[0])
                                for r in conn2.execute(
                                    "SELECT name FROM sqlite_master WHERE type='table';"
                                ).fetchall()
                            ]
                            for tbl in ("ingested_corpus", "forage_inbox", "sensory_inbox", "ingested_items", "corpus"):
                                if tbl in tbls:
                                    c = conn2.execute(f"SELECT COUNT(*) FROM {tbl};").fetchone()
                                    info["ingested_corpus_count"] = int(c[0]) if c else 0
                                    break
                        finally:
                            conn2.close()
                    except Exception:
                        pass

        return info

    # ------------------------------------------------------------------
    # Cognitive Endpoint Operations
    # ------------------------------------------------------------------

    def get_models(self) -> Dict[str, Any]:
        return {
            "object": "list",
            "data": MODEL_CATALOG,
        }

    def run_chat_completions(self, body: Dict[str, Any]) -> Tuple[Dict[str, Any], str]:
        t0 = time.monotonic()
        model = str(body.get("model") or "jakebrain-v30-auto").strip()
        messages = body.get("messages")
        if not isinstance(messages, list) or len(messages) == 0:
            raise ValueError("Field 'messages' must be a non-empty list of chat message objects.")
        max_tokens = int(body.get("max_tokens") or 1024)
        temperature = float(body.get("temperature") if body.get("temperature") is not None else 0.2)
        context = body.get("context") if isinstance(body.get("context"), dict) else {}

        raw = _call_with_supported_kwargs(
            self.organs.execute_reasoning,
            (messages,),
            {
                "model": model,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "context": context,
            },
        )
        if not isinstance(raw, dict):
            raw = {"response": str(raw)}

        content = (
            raw.get("content")
            or raw.get("response")
            or raw.get("answer")
            or raw.get("recommendation")
            or raw.get("text")
            or ""
        )
        if not isinstance(content, str):
            content = json.dumps(content, ensure_ascii=False)

        level = str(
            raw.get("reasoning_level")
            or raw.get("level")
            or raw.get("classified_level")
            or "L1"
        ).upper()
        if not level.startswith("L"):
            level = "L1"

        llm_backend = str(
            raw.get("llm_backend")
            or raw.get("backend")
            or raw.get("provider")
            or "local-deterministic"
        )
        exemplars_used = (
            raw.get("exemplars_used")
            if raw.get("exemplars_used") is not None
            else raw.get("exemplars")
            if raw.get("exemplars") is not None
            else []
        )
        amygdala_screen = (
            raw.get("amygdala_screen")
            if raw.get("amygdala_screen") is not None
            else raw.get("amygdala")
            if raw.get("amygdala") is not None
            else {"passed": True, "flags": []}
        )

        usage_raw = raw.get("usage") if isinstance(raw.get("usage"), dict) else {}
        prompt_tokens = int(usage_raw.get("prompt_tokens") or _estimate_tokens(messages))
        completion_tokens = int(usage_raw.get("completion_tokens") or _estimate_tokens(content))
        total_tokens = int(usage_raw.get("total_tokens") or (prompt_tokens + completion_tokens))

        latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
        completion_id = f"chatcmpl-jb-{uuid.uuid4().hex[:16]}"
        created = int(time.time())

        payload = {
            "id": completion_id,
            "object": "chat.completion",
            "created": created,
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": content,
                    },
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": total_tokens,
            },
            "jakebrain_meta": {
                "reasoning_level": level,
                "llm_backend": llm_backend,
                "exemplars_used": exemplars_used,
                "amygdala_screen": amygdala_screen,
                "node": self.hostname,
                "role": self.role,
                "latency_ms": latency_ms,
            },
        }
        return payload, level

    def run_embeddings(self, body: Dict[str, Any]) -> Dict[str, Any]:
        t0 = time.monotonic()
        raw_input = body.get("input")
        if raw_input is None:
            raise ValueError("Field 'input' is required (string or list of strings).")
        model = str(body.get("model") or "text-embedding-nomic-embed-text-v1.5")

        if isinstance(raw_input, str):
            inputs = [raw_input]
        elif isinstance(raw_input, list):
            inputs = [str(item) for item in raw_input]
        else:
            inputs = [str(raw_input)]

        data: List[Dict[str, Any]] = []
        backend_used = "nomic-embed-text-v1.5"
        total_tokens = 0

        for idx, text in enumerate(inputs):
            total_tokens += _estimate_tokens(text)
            vec_raw = self.cortex.embed_text(text)
            vec: List[float]
            if isinstance(vec_raw, tuple) and len(vec_raw) >= 1:
                if vec_raw[0] is not None:
                    vec = [float(x) for x in vec_raw[0]]
                    if len(vec_raw) >= 2 and vec_raw[1]:
                        backend_used = str(vec_raw[1])
                else:
                    vec = _fallback_hash_embedding(text, 768)
                    backend_used = "hash-768-fallback"
            elif isinstance(vec_raw, dict):
                raw_v = vec_raw.get("embedding") or vec_raw.get("vector")
                if raw_v is not None:
                    vec = [float(x) for x in raw_v]
                    if vec_raw.get("backend") or vec_raw.get("mode"):
                        backend_used = str(vec_raw.get("backend") or vec_raw.get("mode"))
                else:
                    vec = _fallback_hash_embedding(text, 768)
                    backend_used = "hash-768-fallback"
            elif isinstance(vec_raw, list):
                vec = [float(x) for x in vec_raw]
            else:
                vec = _fallback_hash_embedding(text, 768)
                backend_used = "hash-768-fallback"

            if len(vec) != 768:
                vec = _fallback_hash_embedding(text, 768)
                backend_used = "hash-768-fallback"

            data.append(
                {
                    "object": "embedding",
                    "index": idx,
                    "embedding": vec,
                }
            )

        latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
        return {
            "object": "list",
            "data": data,
            "model": model,
            "usage": {
                "prompt_tokens": total_tokens,
                "total_tokens": total_tokens,
            },
            "jakebrain_meta": {
                "dimensions": 768,
                "backend": backend_used,
                "node": self.hostname,
                "latency_ms": latency_ms,
            },
        }

    def get_health(self) -> Dict[str, Any]:
        disk = shutil.disk_usage(str(self.data_dir))
        try:
            load1, load5, load15 = os.getloadavg()
            load_avg = [round(load1, 2), round(load5, 2), round(load15, 2)]
        except OSError:
            load_avg = [0.0, 0.0, 0.0]

        qnap_mount = Path("/Volumes/QNAP")
        qnap_mounted = qnap_mount.exists() and qnap_mount.is_dir() and os.path.ismount(str(qnap_mount))
        qnap_free_gb: Optional[float] = None
        if qnap_mounted:
            try:
                q_disk = shutil.disk_usage(str(qnap_mount))
                qnap_free_gb = round(q_disk.free / (1024 ** 3), 2)
            except OSError:
                qnap_free_gb = None

        ornith_probe = _probe_tcp_or_http("127.0.0.1", 18082, "/health", timeout=0.2)
        ollama_probe = _probe_tcp_or_http("127.0.0.1", 11434, "/api/tags", timeout=0.2)
        nomic_probe = _probe_tcp_or_http("127.0.0.1", 1235, "/v1/models", timeout=0.2)
        ocr_probe = _probe_tcp_or_http("127.0.0.1", 18191, "/health", timeout=0.2)
        ornith_ok = bool(ornith_probe.get("reachable"))
        ollama_ok = bool(ollama_probe.get("reachable"))
        effective_gpu_ready = bool(ornith_ok or ollama_ok)
        backends: Dict[str, Any] = {
            "ornith_35b_a3b": ornith_probe,
            "ollama_gpu": ollama_probe,
            "nomic_embed": nomic_probe,
            "paddle_ocr_vl": ocr_probe,
            "effective_gpu_ready": effective_gpu_ready,
        }

        sqlite_info = self._inspect_sqlite()
        ladder = self._ladder_status_cache

        with self._lock:
            metrics_snapshot = json.loads(json.dumps(self.metrics))

        uptime_sec = round(time.monotonic() - self.started_at, 2)
        disk_free_gb = round(disk.free / (1024 ** 3), 2)
        disk_total_gb = round(disk.total / (1024 ** 3), 2)
        v30_layers = int(ladder.get("v30_ladder_layers", 90))
        standby_passive = bool(self.role == "HOT_STANDBY")

        return {
            "ok": True,
            "status": "healthy" if sqlite_info.get("wal_ok", False) or sqlite_info.get("exists", False) else "degraded",
            "server_version": SERVER_VERSION,
            "role": self.role,
            "timestamp": _utc_now_iso(),
            "uptime_sec": uptime_sec,
            "boot_warm_ms": self.boot_warm_ms,
            "effective_gpu_ready": effective_gpu_ready,
            # Top-level convenience fields
            "hostname": self.hostname,
            "arch": platform.machine(),
            "cpu_count": os.cpu_count() or 1,
            "load_avg": load_avg,
            "disk_free_gb": disk_free_gb,
            "qnap_mounted": qnap_mounted,
            "sqlite_wal": bool(sqlite_info.get("wal_ok")),
            "exemplar_count": int(sqlite_info.get("exemplar_count", 0)),
            "ingested_corpus_count": int(sqlite_info.get("ingested_corpus_count", 0)),
            "v30_ladder_layers": v30_layers,
            # Structured detail blocks
            "hardware": {
                "hostname": self.hostname,
                "arch": platform.machine(),
                "platform": platform.platform(),
                "python_version": platform.python_version(),
                "cpu_count": os.cpu_count() or 1,
                "load_avg": load_avg,
                "disk_free_gb": disk_free_gb,
                "disk_total_gb": disk_total_gb,
            },
            "qnap": {
                "mount_path": str(qnap_mount),
                "mounted": qnap_mounted,
                "qnap_dir": str(self.qnap_dir),
                "free_gb": qnap_free_gb,
            },
            "local_backends": backends,
            "sqlite": sqlite_info,
            "cognitive": {
                "boot_warm_ms": self.boot_warm_ms,
                "boot_warm_details": self.boot_warm_details,
                "exemplar_count": int(sqlite_info.get("exemplar_count", 0)),
                "ingested_corpus_count": int(sqlite_info.get("ingested_corpus_count", 0)),
                "v30_ladder_layers": v30_layers,
                "v30_ladder": ladder,
                "models_count": len(MODEL_CATALOG),
                "background_pulse": {
                    "enabled": (not standby_passive) and self.enable_background_pulse and self.pulse_interval > 0,
                    "standby_passive": standby_passive,
                    "interval_sec": self.pulse_interval,
                    "pulse_runs": metrics_snapshot["pulse_runs"],
                    "last_pulse_at": metrics_snapshot["last_pulse_at"],
                    "last_pulse_ok": metrics_snapshot["last_pulse_ok"],
                },
            },
            "telemetry": metrics_snapshot,
        }

    def get_organs(self) -> Dict[str, Any]:
        raw_status = self.organs.get_organs_status()
        duties_raw = self.pulse.list_duties()

        if isinstance(raw_status, dict):
            organs = raw_status.get("organs", raw_status)
            levels = raw_status.get("reasoning_levels") or raw_status.get("levels")
        elif isinstance(raw_status, list):
            organs = raw_status
            levels = None
        else:
            organs = []
            levels = None

        if not levels:
            levels = [
                {"id": "L0", "model": "jakebrain-v30-l0-reflex", "name": "Brainstem Reflex"},
                {"id": "L1", "model": "jakebrain-v30-l1-fast", "name": "Fast Thalamic-Cortical MoE"},
                {"id": "L2", "model": "jakebrain-v30-l2-deliberate", "name": "Exemplar-Grounded Deliberation"},
                {"id": "L3", "model": "jakebrain-v30-l3-deep", "name": "Deep Architectural Synthesis"},
                {"id": "L4", "model": "jakebrain-v30-l4-council", "name": "25-Seat Council + Roast Room"},
            ]

        if isinstance(duties_raw, dict):
            duties = duties_raw.get("duties", list(duties_raw.values()))
        elif isinstance(duties_raw, list):
            duties = duties_raw
        else:
            duties = []

        organs_count = len(organs) if isinstance(organs, (list, dict)) else 0
        levels_count = len(levels) if isinstance(levels, (list, dict)) else 0
        duties_count = len(duties) if isinstance(duties, (list, dict)) else 0

        with self._lock:
            telemetry = json.loads(json.dumps(self.metrics))

        return {
            "ok": True,
            "node": self.hostname,
            "role": self.role,
            "organs_count": organs_count,
            "reasoning_levels_count": levels_count,
            "autonomic_duties_count": duties_count,
            "organs": organs,
            "reasoning_levels": levels,
            "autonomic_duties": duties,
            "telemetry": telemetry,
        }

    def run_decide(self, body: Dict[str, Any]) -> Tuple[Dict[str, Any], str]:
        t0 = time.monotonic()
        question = str(body.get("question") or "").strip()
        if not question:
            raise ValueError("Field 'question' is required.")
        options = body.get("options") if isinstance(body.get("options"), list) else []
        raw_level = str(body.get("level") or body.get("force_level") or "auto").strip().upper()
        domain = body.get("domain")
        context = body.get("context") if isinstance(body.get("context"), dict) else {}
        context = dict(context)
        if domain:
            context["domain"] = domain
        if options:
            context["options"] = options

        requested_model = LEVEL_TO_MODEL.get(raw_level, raw_level if raw_level.startswith("jakebrain-") else "jakebrain-v30-auto")

        # Search relevant exemplars first
        exemplars_raw = self.cortex.search_exemplars(question, domain=domain, top_k=4)
        if isinstance(exemplars_raw, dict):
            exemplars_cited = exemplars_raw.get("results") or exemplars_raw.get("exemplars") or []
        elif isinstance(exemplars_raw, list):
            exemplars_cited = exemplars_raw
        else:
            exemplars_cited = []

        # Run Amygdala safety / pushback organ check if available
        amygdala_screen: Any = {"passed": True, "flags": []}
        try:
            amygdala_screen = self.organs.invoke_organ(
                "amygdala",
                {"text": question, "question": question, "options": options, "domain": domain, "context": context},
            )
        except Exception:
            pass

        prompt_parts = [f"Decision Question: {question}"]
        if domain:
            prompt_parts.append(f"Domain: {domain}")
        if options:
            prompt_parts.append("Options:\n" + "\n".join(f"- {opt}" for opt in options))
        prompt_parts.append(
            "Provide a concise recommendation, key pushback/risk checks, and strongest dissenting counterargument."
        )
        full_prompt = "\n\n".join(prompt_parts)

        reasoning_raw = _call_with_supported_kwargs(
            self.organs.execute_reasoning,
            ([{"role": "user", "content": full_prompt}],),
            {
                "model": requested_model,
                "max_tokens": int(body.get("max_tokens") or 1024),
                "temperature": float(body.get("temperature") if body.get("temperature") is not None else 0.2),
                "context": context,
            },
        )
        if not isinstance(reasoning_raw, dict):
            reasoning_raw = {"content": str(reasoning_raw)}

        level = str(
            reasoning_raw.get("reasoning_level")
            or reasoning_raw.get("level")
            or (raw_level if raw_level.startswith("L") else "L2")
        ).upper()

        recommendation = (
            reasoning_raw.get("recommendation")
            or reasoning_raw.get("content")
            or reasoning_raw.get("response")
            or reasoning_raw.get("answer")
            or ""
        )
        dissent = reasoning_raw.get("dissent") or (
            "Challenge the primary assumption and verify reversibility before committing irreversible resources."
        )
        pushback_checks = reasoning_raw.get("pushback_checks") or reasoning_raw.get("amygdala_screen") or amygdala_screen

        if reasoning_raw.get("amygdala_screen"):
            amygdala_screen = reasoning_raw["amygdala_screen"]

        llm_backend = str(
            reasoning_raw.get("llm_backend")
            or reasoning_raw.get("backend")
            or "local-deterministic"
        )
        latency_ms = round((time.monotonic() - t0) * 1000.0, 2)

        receipt_basis = json.dumps(
            {
                "question": question,
                "options": options,
                "level": level,
                "domain": domain,
                "recommendation": str(recommendation)[:500],
            },
            sort_keys=True,
        )
        receipt_sha256 = hashlib.sha256(receipt_basis.encode("utf-8")).hexdigest()

        return (
            {
                "ok": True,
                "question": question,
                "options": options,
                "domain": domain,
                "reasoning_level": level,
                "level": level,
                "exemplars_cited": exemplars_cited,
                "amygdala_screen": amygdala_screen,
                "pushback_checks": pushback_checks,
                "recommendation": recommendation,
                "dissent": dissent,
                "llm_backend": llm_backend,
                "receipt_sha256": receipt_sha256,
                "node": self.hostname,
                "latency_ms": latency_ms,
            },
            level,
        )

    def run_exemplars_search(self, body: Dict[str, Any]) -> Dict[str, Any]:
        t0 = time.monotonic()
        query = str(body.get("query") or "").strip()
        if not query:
            raise ValueError("Field 'query' is required.")
        domain = body.get("domain")
        top_k = int(body.get("top_k") or 4)

        raw = self.cortex.search_exemplars(query, domain=domain, top_k=top_k)
        if isinstance(raw, dict):
            results = raw.get("results") or raw.get("exemplars") or []
        elif isinstance(raw, list):
            results = raw
        else:
            results = []

        return {
            "ok": True,
            "query": query,
            "domain": domain,
            "top_k": top_k,
            "count": len(results),
            "results": results,
            "latency_ms": round((time.monotonic() - t0) * 1000.0, 2),
        }

    def run_exemplars_add(self, body: Dict[str, Any]) -> Dict[str, Any]:
        t0 = time.monotonic()
        domain = str(body.get("domain") or "").strip()
        situation = str(body.get("situation") or "").strip()
        reasoning_level = str(body.get("reasoning_level") or "L2").strip().upper()
        gold_response = str(body.get("gold_response") or "").strip()
        if not domain or not situation or not gold_response:
            raise ValueError("Fields 'domain', 'situation', and 'gold_response' are required.")

        anti_pattern = str(body.get("anti_pattern") or "")
        outcome_score = float(body.get("outcome_score") if body.get("outcome_score") is not None else 0.95)
        citations = body.get("citations")

        res = self.cortex.add_exemplar(
            domain=domain,
            situation=situation,
            reasoning_level=reasoning_level,
            gold_response=gold_response,
            anti_pattern=anti_pattern,
            outcome_score=outcome_score,
            citations=citations,
        )
        return {
            "ok": True,
            "created": True,
            "exemplar": res,
            "latency_ms": round((time.monotonic() - t0) * 1000.0, 2),
        }

    def run_ingest(self, body: Dict[str, Any]) -> Dict[str, Any]:
        t0 = time.monotonic()
        url_or_text = body.get("url_or_text")
        if url_or_text is None:
            url_or_text = body.get("url") if body.get("url") is not None else body.get("text")
        if not url_or_text or not str(url_or_text).strip():
            raise ValueError("Field 'url_or_text' (or 'url'/'text') is required.")
        source_type = str(body.get("source_type") or "auto").strip().lower()

        res = self.ingestor.fetch_and_extract(str(url_or_text), source_type=source_type)
        latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
        if isinstance(res, dict):
            out = dict(res)
            out.setdefault("ok", True)
            out["latency_ms"] = latency_ms
            return out
        return {"ok": True, "result": res, "latency_ms": latency_ms}

    def run_pulse(self, duties: Optional[List[str]] = None, options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        t0 = time.monotonic()
        opts = dict(options or {})
        res = self.pulse.run_pulse(duties=duties, options=opts)
        latency_ms = round((time.monotonic() - t0) * 1000.0, 2)

        with self._lock:
            self.metrics["pulse_runs"] += 1
            self.metrics["last_pulse_at"] = _utc_now_iso()
            self.metrics["last_pulse_ok"] = bool(res.get("ok", True)) if isinstance(res, dict) else True

        if isinstance(res, dict):
            out = dict(res)
            out.setdefault("ok", True)
            out["latency_ms"] = latency_ms
            return out
        return {"ok": True, "results": res, "latency_ms": latency_ms}

    def run_qnap_sync(self, body: Dict[str, Any]) -> Dict[str, Any]:
        t0 = time.monotonic()
        allow_ssh = bool(body.get("allow_ssh", False))
        is_async = bool(body.get("async", False))
        if is_async:
            include_standby = bool(body.get("include_standby", True))
            res = self.vault.trigger_async_qnap_sync(
                db_path=str(self.db_path),
                include_standby=include_standby,
                allow_ssh=allow_ssh,
            )
            out = dict(res) if isinstance(res, dict) else {"ok": True, "result": res}
            out.setdefault("ok", True)
            out["async"] = True
            out["latency_ms"] = round((time.monotonic() - t0) * 1000.0, 2)
            return out

        res = self.vault.sync_snapshot(str(self.db_path), allow_ssh=allow_ssh)
        latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
        if isinstance(res, dict):
            out = dict(res)
            out.setdefault("ok", True)
            if "snapshot_dir" in out and "snapshot_path" not in out:
                out["snapshot_path"] = str(out["snapshot_dir"])
            elif "snapshot_path" in out and "snapshot_dir" not in out:
                out["snapshot_dir"] = str(out["snapshot_path"])
            out["latency_ms"] = latency_ms
            return out
        return {"ok": True, "result": res, "latency_ms": latency_ms}

    def get_qnap_sync_status(self, sync_id: Optional[str] = None) -> Dict[str, Any]:
        res = self.vault.get_sync_status(sync_id=sync_id)
        if isinstance(res, dict):
            return res
        return {"ok": True, "status": str(res)}

    def run_council(self, body: Dict[str, Any]) -> Tuple[Dict[str, Any], str]:
        t0 = time.monotonic()
        question = str(body.get("question") or body.get("prompt") or "").strip()
        if not question:
            raise ValueError("Field 'question' is required.")
        options = body.get("options") if isinstance(body.get("options"), list) else []
        domain = body.get("domain")
        context = body.get("context") if isinstance(body.get("context"), dict) else {}
        seats_req = body.get("seats")

        council_fn = getattr(self.organs, "run_council_session", None)
        if callable(council_fn):
            raw = _call_with_supported_kwargs(
                council_fn,
                (question,),
                {
                    "options": options,
                    "domain": domain,
                    "context": context,
                    "seats": seats_req,
                },
            )
        else:
            prompt_parts = [f"L4 Council + Roast Room Question: {question}"]
            if domain:
                prompt_parts.append(f"Domain: {domain}")
            if options:
                prompt_parts.append("Options:\n" + "\n".join(f"- {o}" for o in options))
            prompt_parts.append(
                "Return seat stances (SUPPORT, CHALLENGE, VETO), key dissent points, and a final verdict."
            )
            raw = _call_with_supported_kwargs(
                self.organs.execute_reasoning,
                ([{"role": "user", "content": "\n\n".join(prompt_parts)}],),
                {
                    "model": "jakebrain-v30-l4-council",
                    "level": "L4",
                    "max_tokens": int(body.get("max_tokens") or 1024),
                    "temperature": float(body.get("temperature") if body.get("temperature") is not None else 0.2),
                    "context": dict(context, domain=domain, options=options, mode="council"),
                },
            )

        if not isinstance(raw, dict):
            raw = {"verdict": str(raw)}

        verdict = (
            raw.get("verdict")
            or raw.get("recommendation")
            or raw.get("content")
            or raw.get("response")
            or "Council deliberation complete."
        )
        raw_seats = raw.get("seats") or raw.get("seat_votes") or raw.get("panel")
        seats: List[Dict[str, Any]] = []
        if isinstance(raw_seats, list) and raw_seats:
            for idx, s in enumerate(raw_seats):
                if isinstance(s, dict):
                    st = str(s.get("stance") or s.get("vote") or "SUPPORT").upper()
                    if st not in ("SUPPORT", "CHALLENGE", "VETO"):
                        st = "CHALLENGE" if "CHALLENG" in st or "CONCERN" in st else ("VETO" if "VETO" in st or "BLOCK" in st else "SUPPORT")
                    seats.append(
                        {
                            "seat": str(s.get("seat") or s.get("name") or f"Seat-{idx + 1}"),
                            "role": str(s.get("role") or s.get("lens") or "Advisor"),
                            "stance": st,
                            "rationale": str(s.get("rationale") or s.get("argument") or s.get("reason") or ""),
                        }
                    )
        if not seats:
            amygdala = raw.get("amygdala_screen") or {}
            blocked = isinstance(amygdala, dict) and amygdala.get("passed") is False
            seats = [
                {
                    "seat": "Chief of Staff",
                    "role": "Execution & Priority Stack",
                    "stance": "VETO" if blocked else "SUPPORT",
                    "rationale": "Evaluates Fitness > James > Learning > RIG alignment and immediate cashflow impact.",
                },
                {
                    "seat": "Adversarial Roast Room",
                    "role": "Pre-Mortem & Counter-Thesis",
                    "stance": "CHALLENGE",
                    "rationale": "Stress-tests hidden assumptions, scope creep, and opportunity cost before commitment.",
                },
                {
                    "seat": "Amygdala Safety Officer",
                    "role": "Hard-Floor & Gate-D Guard",
                    "stance": "VETO" if blocked else "SUPPORT",
                    "rationale": "Verifies spend ceiling, outward Gate-D approval, and zero-invention rules.",
                },
            ]

        raw_dissent = raw.get("dissent") or raw.get("dissent_points") or raw.get("pushback_checks")
        if isinstance(raw_dissent, list):
            dissent_points = [str(x) for x in raw_dissent if str(x).strip()]
        elif isinstance(raw_dissent, str) and raw_dissent.strip():
            dissent_points = [raw_dissent.strip()]
        else:
            dissent_points = [
                "Challenge: Verify measurable ROI and reversible step before committing build hours."
            ]

        latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
        receipt_sha256 = hashlib.sha256(
            json.dumps(
                {"question": question, "verdict": str(verdict)[:400], "seats": len(seats)},
                sort_keys=True,
            ).encode("utf-8")
        ).hexdigest()

        out: Dict[str, Any] = {
            "ok": True,
            "question": question,
            "domain": domain,
            "options": options,
            "reasoning_level": "L4",
            "level": "L4",
            "seats": seats,
            "dissent_points": dissent_points,
            "dissent": dissent_points,
            "verdict": str(verdict),
            "recommendation": str(verdict),
            "llm_backend": str(raw.get("llm_backend") or raw.get("backend") or "local-deterministic"),
            "receipt_sha256": receipt_sha256,
            "node": self.hostname,
            "latency_ms": latency_ms,
        }
        return out, "L4"

    def run_exemplars_batch(self, body: Dict[str, Any]) -> Dict[str, Any]:
        t0 = time.monotonic()
        items = body.get("items")
        if not isinstance(items, list):
            raise ValueError("Field 'items' must be a list of exemplar objects.")
        embed = bool(body.get("embed", True))

        batch_fn = getattr(self.cortex, "add_exemplars_batch", None)
        if callable(batch_fn):
            res = _call_with_supported_kwargs(batch_fn, (items,), {"embed": embed})
            latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
            if isinstance(res, dict):
                out = dict(res)
                out.setdefault("ok", True)
                out.setdefault("count", len(items))
                out["embed"] = embed
                out["latency_ms"] = latency_ms
                return out
            return {
                "ok": True,
                "count": len(items),
                "added": len(items),
                "results": res,
                "embed": embed,
                "latency_ms": latency_ms,
            }

        added_results: List[Dict[str, Any]] = []
        errors: List[Dict[str, Any]] = []
        for idx, item in enumerate(items):
            if not isinstance(item, dict):
                errors.append({"index": idx, "error": "item must be an object"})
                continue
            domain = str(item.get("domain") or "").strip()
            situation = str(item.get("situation") or "").strip()
            gold_response = str(item.get("gold_response") or "").strip()
            if not domain or not situation or not gold_response:
                errors.append({"index": idx, "error": "domain, situation, and gold_response are required"})
                continue
            reasoning_level = str(item.get("reasoning_level") or "L2").strip().upper()
            anti_pattern = str(item.get("anti_pattern") or "")
            outcome_score = float(item.get("outcome_score") if item.get("outcome_score") is not None else 0.95)
            citations = item.get("citations")
            try:
                r = _call_with_supported_kwargs(
                    self.cortex.add_exemplar,
                    (),
                    {
                        "domain": domain,
                        "situation": situation,
                        "reasoning_level": reasoning_level,
                        "gold_response": gold_response,
                        "anti_pattern": anti_pattern,
                        "outcome_score": outcome_score,
                        "citations": citations,
                        "embed": embed,
                    },
                )
                added_results.append(r if isinstance(r, dict) else {"result": r})
            except Exception as exc:
                errors.append({"index": idx, "error": str(exc)})

        latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
        return {
            "ok": len(errors) == 0,
            "count": len(items),
            "added": len(added_results),
            "errors_count": len(errors),
            "results": added_results,
            "errors": errors,
            "embed": embed,
            "latency_ms": latency_ms,
        }

    def get_cluster(self) -> Dict[str, Any]:
        t0 = time.monotonic()
        local_health = self.get_health()
        latest_merkle: Optional[str] = None
        latest_path = self.vault.target_dir / "latest.json"
        if latest_path.exists():
            try:
                latest_data = json.loads(latest_path.read_text(encoding="utf-8"))
                latest_merkle = latest_data.get("merkle_root")
            except Exception:
                latest_merkle = None

        local_summary: Dict[str, Any] = {
            "hostname": self.hostname,
            "role": self.role,
            "status": local_health.get("status", "healthy"),
            "reachable": True,
            "server_version": SERVER_VERSION,
            "uptime_sec": local_health.get("uptime_sec", 0.0),
            "boot_warm_ms": self.boot_warm_ms,
            "effective_gpu_ready": bool(local_health.get("effective_gpu_ready", False)),
            "local_backends": local_health.get("local_backends", {}),
            "sqlite_wal": bool(local_health.get("sqlite_wal", False)),
            "exemplar_count": int(local_health.get("exemplar_count", 0)),
            "ingested_corpus_count": int(local_health.get("ingested_corpus_count", 0)),
            "qnap_merkle_root": latest_merkle,
            "standby_passive": bool(self.role == "HOT_STANDBY"),
        }

        disable_probe = os.environ.get("JAKEBRAIN_DISABLE_PEER_PROBE", "").strip() in ("1", "true", "yes")
        peer_url = os.environ.get("JAKEBRAIN_PEER_URL", "").strip().rstrip("/")
        expected_peer_role = "HOT_STANDBY" if self.role == "PRIMARY" else "PRIMARY"

        peer_info: Dict[str, Any] = {
            "peer_url": peer_url or None,
            "role": expected_peer_role,
            "probe_skipped": bool(disable_probe or not peer_url),
            "reachable": False,
            "status": "skipped" if (disable_probe or not peer_url) else "unreachable",
            "hostname": None,
            "effective_gpu_ready": False,
            "sqlite_wal": False,
            "exemplar_count": 0,
            "ingested_corpus_count": 0,
            "qnap_merkle_root": None,
            "latency_ms": 0.0,
            "error": None,
        }

        if not disable_probe and peer_url:
            p_t0 = time.monotonic()
            headers: Dict[str, str] = {"Accept": "application/json"}
            api_key = os.environ.get("JAKEBRAIN_API_KEY", "").strip()
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
            req = urllib.request.Request(f"{peer_url}/v1/brain/health", headers=headers, method="GET")
            try:
                with urllib.request.urlopen(req, timeout=2.0) as resp:
                    body = json.loads(resp.read().decode("utf-8", errors="replace"))
                peer_backends = body.get("local_backends") or {}
                peer_gpu = body.get("effective_gpu_ready")
                if peer_gpu is None:
                    peer_gpu = bool(
                        (peer_backends.get("ornith_35b_a3b") or {}).get("reachable")
                        or (peer_backends.get("ollama_gpu") or {}).get("reachable")
                    )
                peer_info.update(
                    {
                        "reachable": True,
                        "status": str(body.get("status") or "healthy"),
                        "role": str(body.get("role") or expected_peer_role),
                        "hostname": body.get("hostname"),
                        "server_version": body.get("server_version"),
                        "uptime_sec": body.get("uptime_sec"),
                        "effective_gpu_ready": bool(peer_gpu),
                        "local_backends": peer_backends,
                        "sqlite_wal": bool(body.get("sqlite_wal", False)),
                        "exemplar_count": int(body.get("exemplar_count", 0)),
                        "ingested_corpus_count": int(body.get("ingested_corpus_count", 0)),
                        "latency_ms": round((time.monotonic() - p_t0) * 1000.0, 2),
                    }
                )
            except Exception as exc:
                peer_info["error"] = f"{type(exc).__name__}: {exc}"
                peer_info["latency_ms"] = round((time.monotonic() - p_t0) * 1000.0, 2)

        return {
            "ok": True,
            "timestamp": _utc_now_iso(),
            "peer_url": peer_url or None,
            "peer_probe_skipped": peer_info["probe_skipped"],
            "peer_reachable": peer_info["reachable"],
            "local": local_summary,
            "peer": peer_info,
            "nodes": [local_summary, peer_info],
            "latency_ms": round((time.monotonic() - t0) * 1000.0, 2),
        }


DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JakeBrain v30 Mission Control v2</title>
<style>
  :root {
    --bg: #080c14;
    --panel: #0f172a;
    --panel-alt: #131d33;
    --border: #1e293b;
    --border-strong: #334155;
    --text: #e2e8f0;
    --muted: #94a3b8;
    --accent: #38bdf8;
    --ok: #10b981;
    --warn: #f59e0b;
    --err: #f43f5e;
    --violet: #a78bfa;
    --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace;
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    background: radial-gradient(circle at top right, #111c34 0%, var(--bg) 52%);
    color: var(--text);
    font-family: var(--sans);
    font-size: 13px;
    line-height: 1.45;
  }
  .wrap {
    max-width: 1460px;
    margin: 0 auto;
    padding: 18px 20px 36px;
  }
  header {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 14px 18px;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 10px;
    margin-bottom: 16px;
  }
  .brand {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
  }
  .brand h1 {
    margin: 0;
    font-size: 18px;
    letter-spacing: 0.02em;
    font-weight: 700;
  }
  .badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 3px 9px;
    border-radius: 999px;
    font-family: var(--mono);
    font-size: 11px;
    font-weight: 600;
    border: 1px solid var(--border-strong);
    background: var(--panel-alt);
    color: var(--text);
  }
  .badge.ok { border-color: rgba(16, 185, 129, 0.5); color: #6ee7b7; background: rgba(16, 185, 129, 0.12); }
  .badge.warn { border-color: rgba(245, 158, 11, 0.5); color: #fcd34d; background: rgba(245, 158, 11, 0.12); }
  .badge.err { border-color: rgba(244, 63, 94, 0.5); color: #fda4af; background: rgba(244, 63, 94, 0.12); }
  .badge.accent { border-color: rgba(56, 189, 248, 0.5); color: #7dd3fc; background: rgba(56, 189, 248, 0.12); }
  .badge.violet { border-color: rgba(167, 139, 250, 0.5); color: #c4b5fd; background: rgba(167, 139, 250, 0.12); }
  .dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--muted);
    display: inline-block;
  }
  .dot.ok { background: var(--ok); box-shadow: 0 0 8px var(--ok); }
  .dot.err { background: var(--err); box-shadow: 0 0 8px var(--err); }
  .dot.warn { background: var(--warn); box-shadow: 0 0 8px var(--warn); }
  .controls {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
  }
  button {
    cursor: pointer;
    background: #16243d;
    color: var(--text);
    border: 1px solid var(--border-strong);
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 600;
    transition: background 0.15s, border-color 0.15s;
  }
  button:hover { background: #1e3254; border-color: var(--accent); }
  button.primary { background: #0369a1; border-color: #38bdf8; color: #f8fafc; }
  button.primary:hover { background: #0284c7; }
  button:disabled { opacity: 0.55; cursor: not-allowed; }
  input, select, textarea {
    background: #09101d;
    color: var(--text);
    border: 1px solid var(--border-strong);
    border-radius: 6px;
    padding: 6px 9px;
    font-family: var(--mono);
    font-size: 12px;
  }
  input:focus, select:focus, textarea:focus {
    outline: none;
    border-color: var(--accent);
  }
  .section-title {
    margin: 20px 0 10px;
    font-size: 12px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--muted);
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .grid-cards {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 12px;
  }
  .card {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 9px;
    padding: 13px 15px;
  }
  .card-label {
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--muted);
    margin-bottom: 6px;
  }
  .card-value {
    font-family: var(--mono);
    font-size: 20px;
    font-weight: 700;
    color: #f8fafc;
  }
  .card-sub {
    margin-top: 5px;
    font-family: var(--mono);
    font-size: 11px;
    color: var(--muted);
    word-break: break-word;
  }
  .bar-track {
    height: 6px;
    background: #1e293b;
    border-radius: 999px;
    overflow: hidden;
    margin-top: 8px;
  }
  .bar-fill {
    height: 100%;
    background: linear-gradient(90deg, #0ea5e9, #38bdf8);
    width: 0%;
    transition: width 0.3s ease;
  }
  .two-col {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(380px, 1fr));
    gap: 14px;
  }
  .levels-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
    gap: 10px;
  }
  .level-card {
    background: var(--panel);
    border: 1px solid var(--border);
    border-left: 3px solid var(--accent);
    border-radius: 8px;
    padding: 11px 13px;
  }
  .level-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 4px;
  }
  .organs-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(290px, 1fr));
    gap: 10px;
  }
  .organ-card {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 12px 14px;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .organ-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
  }
  .organ-name {
    font-family: var(--mono);
    font-weight: 700;
    font-size: 13px;
    color: #f8fafc;
  }
  .organ-role {
    color: #cbd5e1;
    font-size: 12px;
  }
  .organ-meta {
    font-family: var(--mono);
    font-size: 11px;
    color: var(--muted);
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }
  .table-wrap {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 9px;
    overflow-x: auto;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12px;
  }
  th, td {
    text-align: left;
    padding: 9px 11px;
    border-bottom: 1px solid var(--border);
    vertical-align: top;
  }
  th {
    background: var(--panel-alt);
    color: var(--muted);
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    font-weight: 700;
  }
  tr:last-child td { border-bottom: none; }
  .mono { font-family: var(--mono); }
  .muted { color: var(--muted); }
  .probe-box {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 15px;
    display: grid;
    grid-template-columns: minmax(300px, 1fr) minmax(360px, 1.3fr);
    gap: 16px;
  }
  @media (max-width: 900px) {
    .probe-box { grid-template-columns: 1fr; }
  }
  .field {
    display: flex;
    flex-direction: column;
    gap: 4px;
    margin-bottom: 10px;
  }
  .field label {
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--muted);
    font-weight: 600;
  }
  .field-row {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
  }
  .probe-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 6px;
  }
  pre#probe-output {
    margin: 0;
    background: #050912;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 12px;
    font-family: var(--mono);
    font-size: 11.5px;
    color: #dbeafe;
    min-height: 240px;
    max-height: 420px;
    overflow: auto;
    white-space: pre-wrap;
    word-break: break-word;
  }
  .backend-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .backend-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 9px 11px;
    background: var(--panel-alt);
    border: 1px solid var(--border);
    border-radius: 7px;
  }
  .model-row {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 10px;
    padding: 7px 10px;
    border-bottom: 1px solid var(--border);
  }
  .model-row:last-child { border-bottom: none; }
  .error-banner {
    display: none;
    margin-bottom: 14px;
    padding: 10px 14px;
    border-radius: 8px;
    border: 1px solid rgba(244, 63, 94, 0.6);
    background: rgba(244, 63, 94, 0.14);
    color: #fecdd3;
    font-family: var(--mono);
    font-size: 12px;
  }
  .cluster-bar {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(380px, 1fr));
    gap: 12px;
    margin-bottom: 14px;
  }
  .cluster-node {
    background: var(--panel);
    border: 1px solid var(--border);
    border-left: 3px solid var(--accent);
    border-radius: 9px;
    padding: 12px 15px;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .cluster-node.standby { border-left-color: var(--violet); }
  .cluster-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
  }
  .cluster-stats {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    font-family: var(--mono);
    font-size: 11px;
    color: var(--muted);
  }
  .seat-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 8px;
    margin-top: 8px;
  }
  .seat-card {
    background: var(--panel-alt);
    border: 1px solid var(--border);
    border-radius: 7px;
    padding: 9px 11px;
  }
  .stance-support { border-color: rgba(16, 185, 129, 0.55); color: #6ee7b7; background: rgba(16, 185, 129, 0.14); }
  .stance-challenge { border-color: rgba(245, 158, 11, 0.55); color: #fcd34d; background: rgba(245, 158, 11, 0.14); }
  .stance-veto { border-color: rgba(244, 63, 94, 0.6); color: #fda4af; background: rgba(244, 63, 94, 0.16); }
  .search-results {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin-top: 10px;
  }
  .search-hit {
    background: var(--panel-alt);
    border: 1px solid var(--border);
    border-radius: 7px;
    padding: 9px 11px;
  }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="brand">
      <h1>JakeBrain v30 Mission Control v2</h1>
      <span id="badge-role" class="badge accent">ROLE: ...</span>
      <span id="badge-host" class="badge">HOST: ...</span>
      <span id="badge-status" class="badge"><span class="dot"></span>LOADING</span>
      <span id="badge-gpu" class="badge">GPU: ...</span>
      <span id="badge-version" class="badge violet">v30</span>
    </div>
    <div class="controls">
      <input id="api-key-input" type="password" placeholder="Optional Bearer token" style="width:170px;" autocomplete="off">
      <span id="last-updated" class="mono muted" style="font-size:11px;">Updated: --</span>
      <span id="refresh-countdown" class="badge">Auto: 15s</span>
      <button id="btn-refresh" class="primary" type="button">Refresh</button>
    </div>
  </header>

  <div id="error-banner" class="error-banner"></div>

  <div class="section-title">
    <span>Dual-Node Cluster (PRIMARY + HOT_STANDBY via /v1/brain/cluster)</span>
    <span id="cluster-meta" class="mono muted">Probing cluster...</span>
  </div>
  <div id="cluster-bar" class="cluster-bar">
    <div class="cluster-node">
      <div class="cluster-head"><span class="mono" style="font-weight:700;">PRIMARY</span><span class="badge">LOADING</span></div>
      <div class="cluster-stats">Waiting for /v1/brain/cluster...</div>
    </div>
    <div class="cluster-node standby">
      <div class="cluster-head"><span class="mono" style="font-weight:700;">HOT_STANDBY</span><span class="badge">LOADING</span></div>
      <div class="cluster-stats">Waiting for /v1/brain/cluster...</div>
    </div>
  </div>

  <div class="section-title">
    <span>Quick Actions</span>
    <span id="quick-action-status" class="mono muted">Ready</span>
  </div>
  <div class="card" style="display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin-bottom:14px;">
    <button id="qa-run-decision" class="primary" type="button">Run Decision</button>
    <button id="qa-trigger-pulse" type="button">Trigger 12-Duty Pulse</button>
    <button id="qa-async-qnap" type="button">Async QNAP Sync</button>
    <span id="qnap-sync-pill" class="badge">QNAP Sync: idle</span>
  </div>

  <div class="section-title">
    <span>Appliance Hardware, Storage &amp; Cognitive Telemetry</span>
    <span id="uptime-label" class="mono">uptime: --</span>
  </div>
  <div class="grid-cards">
    <div class="card">
      <div class="card-label">CPU &amp; Load Average</div>
      <div id="val-cpu" class="card-value">--</div>
      <div id="sub-cpu" class="card-sub">load 1m/5m/15m: --</div>
    </div>
    <div class="card">
      <div class="card-label">Disk Storage</div>
      <div id="val-disk" class="card-value">--</div>
      <div id="sub-disk" class="card-sub">free / total</div>
      <div class="bar-track"><div id="bar-disk" class="bar-fill"></div></div>
    </div>
    <div class="card">
      <div class="card-label">SQLite WAL Engine</div>
      <div id="val-wal" class="card-value">--</div>
      <div id="sub-wal" class="card-sub">journal_mode / size</div>
    </div>
    <div class="card">
      <div class="card-label">QNAP Cold Vault</div>
      <div id="val-qnap" class="card-value">--</div>
      <div id="sub-qnap" class="card-sub">mount / spool</div>
    </div>
    <div class="card">
      <div class="card-label">Exemplars &amp; Ingested Corpus</div>
      <div id="val-memory" class="card-value">--</div>
      <div id="sub-memory" class="card-sub">v30 ladder layers: --</div>
    </div>
    <div class="card">
      <div class="card-label">Requests &amp; Pulse Telemetry</div>
      <div id="val-requests" class="card-value">--</div>
      <div id="sub-requests" class="card-sub">pulse runs: --</div>
    </div>
  </div>

  <div class="section-title"><span>Local Inference Backends &amp; Model Catalog</span></div>
  <div class="two-col">
    <div class="card">
      <div class="card-label">Local Backends (:18082 llama-server / :11434 Ollama GPU / :1235 Nomic Embed / :18191 OCR)</div>
      <div id="backends-list" class="backend-list"></div>
    </div>
    <div class="card">
      <div class="card-label">OpenAI-Compatible Models (/v1/models)</div>
      <div id="models-list"></div>
    </div>
  </div>

  <div class="section-title">
    <span>Council + Roast Room Runner (POST /v1/brain/council)</span>
    <span id="council-meta" class="mono muted">Ready</span>
  </div>
  <div class="card" style="margin-bottom:14px;">
    <div class="field">
      <label for="council-question">Council Question</label>
      <textarea id="council-question" rows="2" placeholder="Should we lock Client Relay 24/7 pricing today before building any new automation?">Should we lock Client Relay 24/7 pricing today before building any new automation?</textarea>
    </div>
    <div class="field-row">
      <div class="field">
        <label for="council-domain">Domain</label>
        <input id="council-domain" type="text" value="financial_roi" placeholder="financial_roi">
      </div>
      <div class="field">
        <label for="council-options">Options (comma-separated)</label>
        <input id="council-options" type="text" value="Lock pricing and dial prospects, Build more tooling first">
      </div>
    </div>
    <div class="probe-actions">
      <button id="btn-run-council" class="primary" type="button">Run Council + Roast Room</button>
    </div>
    <div id="council-result" style="margin-top:12px;">
      <div class="muted mono" style="font-size:11.5px;">Submit a question to see seat stances (SUPPORT / CHALLENGE / VETO), dissent points, and verdict.</div>
    </div>
  </div>

  <div class="section-title">
    <span>Exemplar Semantic Search (POST /v1/brain/exemplars/search)</span>
    <span id="exemplar-search-meta" class="mono muted">Ready</span>
  </div>
  <div class="card" style="margin-bottom:14px;">
    <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;">
      <input id="exemplar-query" type="text" style="flex:1;min-width:260px;" value="pricing lock vs infra build" placeholder="Search exemplars semantically...">
      <input id="exemplar-domain" type="text" style="width:160px;" placeholder="Optional domain">
      <select id="exemplar-topk">
        <option value="4" selected>Top 4</option>
        <option value="8">Top 8</option>
        <option value="12">Top 12</option>
      </select>
      <button id="btn-search-exemplars" class="primary" type="button">Search Exemplars</button>
    </div>
    <div id="exemplar-search-results" class="search-results">
      <div class="muted mono" style="font-size:11.5px;">Enter a query to search the Exemplar Cortex.</div>
    </div>
  </div>

  <div class="section-title">
    <span>5 Reasoning Levels (L0 - L4)</span>
    <span id="levels-summary" class="mono">5 levels</span>
  </div>
  <div id="levels-grid" class="levels-grid"></div>

  <div class="section-title">
    <span>12 Brain Organs</span>
    <span id="organs-summary" class="mono">12 organs</span>
  </div>
  <div id="organs-grid" class="organs-grid"></div>

  <div class="section-title">
    <span>12 Autonomic Duties</span>
    <span id="duties-summary" class="mono">12 duties</span>
  </div>
  <div class="table-wrap">
    <table>
      <thead>
        <tr>
          <th>Duty ID</th>
          <th>Name</th>
          <th>Organ</th>
          <th>Level</th>
          <th>Cadence</th>
          <th>Last Run</th>
          <th>Description</th>
        </tr>
      </thead>
      <tbody id="duties-tbody"></tbody>
    </table>
  </div>

  <div class="section-title">
    <span>Interactive Quick Probe (/v1/brain/decide &amp; /v1/brain/pulse)</span>
    <span id="probe-meta" class="mono muted">Ready</span>
  </div>
  <div class="probe-box">
    <div>
      <div class="field">
        <label for="probe-question">Decision Question (POST /v1/brain/decide)</label>
        <textarea id="probe-question" rows="3" placeholder="Should we build another dashboard before closing our first Client Relay 24/7 deal?">Should we build another dashboard before closing our first Client Relay 24/7 deal?</textarea>
      </div>
      <div class="field-row">
        <div class="field">
          <label for="probe-domain">Domain</label>
          <input id="probe-domain" type="text" value="financial_roi" placeholder="financial_roi">
        </div>
        <div class="field">
          <label for="probe-level">Reasoning Level</label>
          <select id="probe-level">
            <option value="auto">auto</option>
            <option value="L0">L0 (Reflex)</option>
            <option value="L1">L1 (Fast)</option>
            <option value="L2">L2 (Deliberate)</option>
            <option value="L3">L3 (Deep)</option>
            <option value="L4">L4 (Council)</option>
          </select>
        </div>
      </div>
      <div class="field">
        <label for="probe-options">Options (comma-separated, optional)</label>
        <input id="probe-options" type="text" value="Hold build freeze and dial prospects, Build new dashboard first">
      </div>
      <div class="field">
        <label for="probe-duties">Pulse Duty IDs (comma-separated, blank = all 12 duties)</label>
        <input id="probe-duties" type="text" placeholder="Leave blank for all 12 duties, or e.g. 08_predictive_coding,10_homeostasis_governor">
      </div>
      <div class="probe-actions">
        <button id="btn-run-decide" class="primary" type="button">Run /v1/brain/decide</button>
        <button id="btn-run-pulse" type="button">Run /v1/brain/pulse</button>
        <button id="btn-copy-json" type="button">Copy JSON</button>
        <button id="btn-clear-json" type="button">Clear</button>
      </div>
    </div>
    <div>
      <pre id="probe-output">Click "Run /v1/brain/decide" or "Run /v1/brain/pulse" to inspect live appliance JSON responses.</pre>
    </div>
  </div>
</div>

<script>
(function() {
  const REFRESH_SEC = 15;
  let countdown = REFRESH_SEC;
  let timerId = null;

  function esc(v) {
    return String(v == null ? "" : v)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function authHeaders(extra) {
    const headers = Object.assign({ "Accept": "application/json" }, extra || {});
    const token = (document.getElementById("api-key-input").value || "").trim();
    if (token) {
      headers["Authorization"] = "Bearer " + token;
    }
    return headers;
  }

  function fmtUptime(sec) {
    const s = Math.max(0, Math.floor(Number(sec) || 0));
    const d = Math.floor(s / 86400);
    const h = Math.floor((s % 86400) / 3600);
    const m = Math.floor((s % 3600) / 60);
    const r = s % 60;
    if (d > 0) return d + "d " + h + "h " + m + "m";
    if (h > 0) return h + "h " + m + "m " + r + "s";
    if (m > 0) return m + "m " + r + "s";
    return r + "s";
  }

  function fmtBytes(bytes) {
    const b = Number(bytes) || 0;
    if (b >= 1024 * 1024) return (b / (1024 * 1024)).toFixed(2) + " MB";
    if (b >= 1024) return (b / 1024).toFixed(1) + " KB";
    return b + " B";
  }

  function showError(msg) {
    const el = document.getElementById("error-banner");
    if (!msg) {
      el.style.display = "none";
      el.textContent = "";
      return;
    }
    el.style.display = "block";
    el.textContent = msg;
  }

  function renderHealth(h) {
    const role = h.role || "LOCAL_APPLIANCE";
    const host = h.hostname || "unknown";
    const arch = h.arch || (h.hardware && h.hardware.arch) || "";
    const status = String(h.status || "unknown").toUpperCase();
    const healthy = status === "HEALTHY" && h.ok !== false;

    document.getElementById("badge-role").textContent = "ROLE: " + role;
    document.getElementById("badge-host").textContent = "HOST: " + host + (arch ? " (" + arch + ")" : "");
    document.getElementById("badge-version").textContent = "v" + (h.server_version || "30.1.0");
    const stEl = document.getElementById("badge-status");
    stEl.className = "badge " + (healthy ? "ok" : "warn");
    stEl.innerHTML = '<span class="dot ' + (healthy ? "ok" : "warn") + '"></span>' + esc(status);
    const gpuReady = Boolean(h.effective_gpu_ready || (h.local_backends && h.local_backends.effective_gpu_ready));
    const gpuEl = document.getElementById("badge-gpu");
    gpuEl.className = "badge " + (gpuReady ? "ok" : "warn");
    gpuEl.innerHTML = '<span class="dot ' + (gpuReady ? "ok" : "warn") + '"></span>GPU: ' + (gpuReady ? "READY" : "CPU FALLBACK");
    document.getElementById("uptime-label").textContent = "uptime: " + fmtUptime(h.uptime_sec) + " | boot_warm: " + (h.boot_warm_ms != null ? h.boot_warm_ms + "ms" : "--");

    const cpus = h.cpu_count || (h.hardware && h.hardware.cpu_count) || 1;
    const loads = Array.isArray(h.load_avg) ? h.load_avg : [0, 0, 0];
    document.getElementById("val-cpu").textContent = cpus + " cores";
    document.getElementById("sub-cpu").textContent = "load 1m/5m/15m: " + loads.join(" / ");

    const freeGb = Number(h.disk_free_gb || (h.hardware && h.hardware.disk_free_gb) || 0);
    const totalGb = Number((h.hardware && h.hardware.disk_total_gb) || 0);
    const usedPct = totalGb > 0 ? Math.min(100, Math.max(0, ((totalGb - freeGb) / totalGb) * 100)) : 0;
    document.getElementById("val-disk").textContent = freeGb.toFixed(2) + " GB free";
    document.getElementById("sub-disk").textContent = totalGb > 0
      ? usedPct.toFixed(1) + "% used of " + totalGb.toFixed(1) + " GB"
      : "disk metrics active";
    document.getElementById("bar-disk").style.width = usedPct.toFixed(1) + "%";

    const sql = h.sqlite || {};
    const walOk = Boolean(h.sqlite_wal || sql.wal_ok);
    document.getElementById("val-wal").textContent = walOk ? "WAL OK" : "DEGRADED";
    document.getElementById("val-wal").style.color = walOk ? "#6ee7b7" : "#fcd34d";
    document.getElementById("sub-wal").textContent =
      "mode=" + (sql.journal_mode || "unknown") + " | size=" + fmtBytes(sql.size_bytes || 0);

    const qnap = h.qnap || {};
    const mounted = Boolean(h.qnap_mounted || qnap.mounted);
    document.getElementById("val-qnap").textContent = mounted ? "MOUNTED" : "LOCAL SPOOL";
    document.getElementById("val-qnap").style.color = mounted ? "#6ee7b7" : "#7dd3fc";
    document.getElementById("sub-qnap").textContent = mounted && qnap.free_gb != null
      ? qnap.free_gb + " GB free at " + (qnap.mount_path || "/Volumes/QNAP")
      : "target: " + (qnap.qnap_dir || "local_spool");

    const exemplars = Number(h.exemplar_count != null ? h.exemplar_count : (sql.exemplar_count || 0));
    const corpus = Number(h.ingested_corpus_count != null ? h.ingested_corpus_count : (sql.ingested_corpus_count || 0));
    const layers = Number(h.v30_ladder_layers || (h.cognitive && h.cognitive.v30_ladder_layers) || 90);
    document.getElementById("val-memory").textContent = exemplars + " ex / " + corpus + " docs";
    document.getElementById("sub-memory").textContent = "v30 ladder: " + layers + " layers | models: " + ((h.cognitive && h.cognitive.models_count) || 6);

    const tel = h.telemetry || {};
    const reqs = Number(tel.requests_total || 0);
    const errs = Number(tel.errors_total || 0);
    const pulses = Number(tel.pulse_runs || 0);
    document.getElementById("val-requests").textContent = reqs + " req / " + errs + " err";
    document.getElementById("sub-requests").textContent = "pulses=" + pulses + " | last=" + (tel.last_pulse_at || "never");

    const backends = h.local_backends || {};
    const backendDefs = [
      { key: "ornith_35b_a3b", label: "llama-server (ornith-35b-a3b)", port: 18082 },
      { key: "ollama_gpu", label: "Ollama GPU (/api/tags)", port: 11434 },
      { key: "nomic_embed", label: "Nomic Embed v1.5", port: 1235 },
      { key: "paddle_ocr_vl", label: "PaddleOCR-VL", port: 18191 }
    ];
    const bHtml = backendDefs.map(function(def) {
      const info = backends[def.key] || {};
      const up = Boolean(info.reachable);
      const port = info.port || def.port;
      const lat = info.latency_ms != null ? info.latency_ms + "ms" : "--";
      const detail = up ? ("HTTP " + (info.http_status || 200) + " | " + lat) : (info.error || "offline");
      return '<div class="backend-row">' +
        '<div><div class="mono" style="font-weight:700;">:' + esc(port) + ' ' + esc(def.label) + '</div>' +
        '<div class="mono muted" style="font-size:11px;">' + esc(detail) + '</div></div>' +
        '<span class="badge ' + (up ? "ok" : "warn") + '"><span class="dot ' + (up ? "ok" : "warn") + '"></span>' + (up ? "ONLINE" : "OFFLINE") + '</span>' +
        '</div>';
    }).join("");
    document.getElementById("backends-list").innerHTML = bHtml;
  }

  function renderModels(m) {
    const list = Array.isArray(m.data) ? m.data : [];
    const html = list.map(function(item) {
      return '<div class="model-row">' +
        '<div><div class="mono" style="font-weight:700;color:#f8fafc;">' + esc(item.id) + '</div>' +
        '<div class="muted" style="font-size:11px;">' + esc(item.description || "") + '</div></div>' +
        '<span class="badge accent">' + esc(item.level || "AUTO") + '</span>' +
        '</div>';
    }).join("");
    document.getElementById("models-list").innerHTML = html || '<div class="muted">No models returned.</div>';
  }

  function renderOrgansAndLevels(o) {
    const levels = Array.isArray(o.reasoning_levels) ? o.reasoning_levels : [];
    const byLevel = (o.telemetry && o.telemetry.by_level) || {};
    document.getElementById("levels-summary").textContent = levels.length + " levels";
    document.getElementById("levels-grid").innerHTML = levels.map(function(lv) {
      const id = lv.id || "?";
      const modelId = lv.model_id || lv.model || "";
      const calls = lv.calls != null ? lv.calls : (byLevel[id] || 0);
      const lat = lv.latency_target_ms
        ? ("p50 " + lv.latency_target_ms.p50 + "ms | p99 " + lv.latency_target_ms.p99_max + "ms")
        : "";
      const share = lv.daily_decision_share_pct != null ? (lv.daily_decision_share_pct + "% share") : "";
      const cost = lv.marginal_cost_usd != null ? ("$" + Number(lv.marginal_cost_usd).toFixed(3)) : "";
      return '<div class="level-card">' +
        '<div class="level-head"><span class="badge accent">' + esc(id) + '</span><span class="mono muted">calls: ' + esc(calls) + '</span></div>' +
        '<div style="font-weight:600;margin-bottom:3px;">' + esc(lv.name || id) + '</div>' +
        '<div class="mono muted" style="font-size:11px;">' + esc(modelId) + '</div>' +
        '<div class="mono muted" style="font-size:11px;margin-top:4px;">' + esc([lat, share, cost].filter(Boolean).join(" | ")) + '</div>' +
        '</div>';
    }).join("");

    const organs = Array.isArray(o.organs) ? o.organs : [];
    document.getElementById("organs-summary").textContent = organs.length + " organs";
    document.getElementById("organs-grid").innerHTML = organs.map(function(org, idx) {
      const st = String(org.status || "READY").toUpperCase();
      const ok = st === "READY" || st === "OK" || st === "ACTIVE";
      const eps = Array.isArray(org.endpoints_served) ? org.endpoints_served.join(", ") : "";
      return '<div class="organ-card">' +
        '<div class="organ-head">' +
          '<span class="organ-name">' + esc((org.index != null ? org.index : (idx + 1)) + ". " + (org.id || org.name || "organ")) + '</span>' +
          '<span class="badge ' + (ok ? "ok" : "warn") + '">' + esc(st) + '</span>' +
        '</div>' +
        '<div class="organ-role">' + esc(org.computational_role || org.description || "") + '</div>' +
        '<div class="organ-meta">' +
          '<span>level=' + esc(org.primary_level || "L1") + '</span>' +
          '<span>calls=' + esc(org.calls != null ? org.calls : 0) + '</span>' +
          '<span>err=' + esc(org.errors != null ? org.errors : 0) + '</span>' +
          '<span>p50=' + esc(org.p50_ms != null ? org.p50_ms + "ms" : "0ms") + '</span>' +
        '</div>' +
        (eps ? '<div class="mono muted" style="font-size:10.5px;">' + esc(eps) + '</div>' : '') +
        '</div>';
    }).join("");

    const duties = Array.isArray(o.autonomic_duties) ? o.autonomic_duties : [];
    document.getElementById("duties-summary").textContent = duties.length + " duties";
    document.getElementById("duties-tbody").innerHTML = duties.map(function(d) {
      const lr = d.last_run;
      const lrText = lr
        ? (esc(lr.status || "ok") + " @ " + esc(lr.created_at || lr.ts || ""))
        : '<span class="muted">not run yet</span>';
      return '<tr>' +
        '<td class="mono" style="font-weight:700;white-space:nowrap;">' + esc(d.id) + '</td>' +
        '<td>' + esc(d.name || "") + '</td>' +
        '<td class="mono">' + esc(d.organ || "") + '</td>' +
        '<td><span class="badge accent">' + esc(d.reasoning_level || "L1") + '</span></td>' +
        '<td class="mono" style="white-space:nowrap;">' + esc(d.cadence || (d.interval_sec ? (d.interval_sec + "s") : "")) + '</td>' +
        '<td class="mono" style="white-space:nowrap;">' + lrText + '</td>' +
        '<td class="muted">' + esc(d.description || "") + '</td>' +
        '</tr>';
    }).join("");
  }

  function renderCluster(c) {
    const nodes = Array.isArray(c.nodes) ? c.nodes : [];
    const peerState = c.peer_probe_skipped ? "peer probe skipped" : (c.peer_reachable ? "peer online" : "peer offline");
    document.getElementById("cluster-meta").textContent = "Dual-Node: " + peerState + " | " + (c.latency_ms != null ? c.latency_ms + "ms" : "--");
    document.getElementById("cluster-bar").innerHTML = nodes.map(function(n) {
      const role = n.role || "NODE";
      const isStandby = role === "HOT_STANDBY";
      const up = Boolean(n.reachable);
      const gpu = Boolean(n.effective_gpu_ready);
      const lb = n.local_backends || {};
      const llamaUp = Boolean(lb.ornith_35b_a3b && lb.ornith_35b_a3b.reachable);
      const ollamaUp = Boolean(lb.ollama_gpu && lb.ollama_gpu.reachable);
      const wal = n.sqlite_wal ? "WAL OK" : "WAL --";
      const merkle = n.qnap_merkle_root ? String(n.qnap_merkle_root).slice(0, 14) : "none";
      const host = n.hostname || n.peer_url || "unconfigured";
      return '<div class="cluster-node' + (isStandby ? ' standby' : '') + '">' +
        '<div class="cluster-head">' +
          '<span class="mono" style="font-weight:700;color:#f8fafc;">' + esc(role) + ' | ' + esc(host) + '</span>' +
          '<span class="badge ' + (up ? "ok" : "warn") + '"><span class="dot ' + (up ? "ok" : "warn") + '"></span>' + esc(String(n.status || (up ? "HEALTHY" : "OFFLINE")).toUpperCase()) + '</span>' +
        '</div>' +
        '<div class="cluster-stats">' +
          '<span>GPU=' + (gpu ? "READY" : "OFFLINE") + ' (llama:' + (llamaUp ? "on" : "off") + ', ollama:' + (ollamaUp ? "on" : "off") + ')</span>' +
          '<span>' + esc(wal) + '</span>' +
          '<span>QNAP Merkle=' + esc(merkle) + '</span>' +
          '<span>Exemplars=' + esc(n.exemplar_count != null ? n.exemplar_count : 0) + '</span>' +
          '<span>Corpus=' + esc(n.ingested_corpus_count != null ? n.ingested_corpus_count : 0) + '</span>' +
        '</div>' +
      '</div>';
    }).join("");
  }

  function renderCouncilResult(data) {
    const el = document.getElementById("council-result");
    const seats = Array.isArray(data.seats) ? data.seats : [];
    const dissent = Array.isArray(data.dissent_points) ? data.dissent_points : (Array.isArray(data.dissent) ? data.dissent : []);
    const seatHtml = seats.map(function(s) {
      const st = String(s.stance || "SUPPORT").toUpperCase();
      const cls = st === "VETO" ? "stance-veto" : (st === "CHALLENGE" ? "stance-challenge" : "stance-support");
      return '<div class="seat-card">' +
        '<div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:4px;">' +
          '<span class="mono" style="font-weight:700;">' + esc(s.seat || "Seat") + '</span>' +
          '<span class="badge ' + cls + '">' + esc(st) + '</span>' +
        '</div>' +
        '<div class="muted" style="font-size:11px;margin-bottom:3px;">' + esc(s.role || "") + '</div>' +
        '<div style="font-size:12px;">' + esc(s.rationale || "") + '</div>' +
      '</div>';
    }).join("");
    const dissentHtml = dissent.length
      ? '<ul style="margin:6px 0 0 18px;padding:0;">' + dissent.map(function(d) { return '<li>' + esc(d) + '</li>'; }).join("") + '</ul>'
      : '<div class="muted mono" style="font-size:11px;">No dissent points recorded.</div>';
    el.innerHTML =
      '<div style="padding:10px 12px;background:#09101d;border:1px solid var(--border-strong);border-radius:7px;margin-bottom:10px;">' +
        '<div class="card-label" style="margin-bottom:4px;">Council Verdict (' + esc(data.reasoning_level || "L4") + ')</div>' +
        '<div style="font-size:13px;color:#f8fafc;">' + esc(data.verdict || data.recommendation || "") + '</div>' +
      '</div>' +
      '<div class="card-label">Seat Stances (SUPPORT / CHALLENGE / VETO)</div>' +
      '<div class="seat-grid">' + seatHtml + '</div>' +
      '<div class="card-label" style="margin-top:10px;">Dissent Points</div>' +
      dissentHtml;
  }

  function renderExemplarSearch(data) {
    const el = document.getElementById("exemplar-search-results");
    const hits = Array.isArray(data.results) ? data.results : [];
    if (!hits.length) {
      el.innerHTML = '<div class="muted mono" style="font-size:11.5px;">No matching exemplars found.</div>';
      return;
    }
    el.innerHTML = hits.map(function(hit) {
      const score = hit.score != null ? Number(hit.score).toFixed(3) : (hit.similarity != null ? Number(hit.similarity).toFixed(3) : "--");
      return '<div class="search-hit">' +
        '<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:4px;">' +
          '<span class="mono" style="font-weight:700;color:#f8fafc;">' + esc(hit.exemplar_uid || hit.id || "exemplar") + ' [' + esc(hit.domain || "general") + ']</span>' +
          '<span class="badge accent">' + esc(hit.reasoning_level || "L2") + ' | score=' + esc(score) + '</span>' +
        '</div>' +
        '<div style="font-size:12px;color:#cbd5e1;margin-bottom:4px;"><strong>Situation:</strong> ' + esc(hit.situation || "") + '</div>' +
        '<div style="font-size:12px;color:#e2e8f0;"><strong>Gold:</strong> ' + esc(hit.gold_response || "") + '</div>' +
      '</div>';
    }).join("");
  }

  async function refreshAll() {
    const btn = document.getElementById("btn-refresh");
    btn.disabled = true;
    try {
      const opts = { headers: authHeaders() };
      const responses = await Promise.all([
        fetch("/v1/brain/health", opts),
        fetch("/v1/brain/organs", opts),
        fetch("/v1/models", opts),
        fetch("/v1/brain/cluster", opts)
      ]);
      for (let i = 0; i < responses.length; i++) {
        if (!responses[i].ok) {
          throw new Error("HTTP " + responses[i].status + " from " + responses[i].url);
        }
      }
      const health = await responses[0].json();
      const organs = await responses[1].json();
      const models = await responses[2].json();
      const cluster = await responses[3].json();
      showError("");
      renderHealth(health);
      renderOrgansAndLevels(organs);
      renderModels(models);
      renderCluster(cluster);
      document.getElementById("last-updated").textContent = "Updated: " + new Date().toLocaleTimeString();
      countdown = REFRESH_SEC;
    } catch (err) {
      showError("Telemetry fetch failed: " + (err && err.message ? err.message : String(err)));
    } finally {
      btn.disabled = false;
    }
  }

  async function runProbe(endpoint, payload) {
    const outEl = document.getElementById("probe-output");
    const metaEl = document.getElementById("probe-meta");
    const btnDecide = document.getElementById("btn-run-decide");
    const btnPulse = document.getElementById("btn-run-pulse");
    btnDecide.disabled = true;
    btnPulse.disabled = true;
    metaEl.textContent = "Running POST " + endpoint + "...";
    const t0 = performance.now();
    try {
      const resp = await fetch(endpoint, {
        method: "POST",
        headers: authHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify(payload)
      });
      const text = await resp.text();
      let formatted = text;
      try {
        formatted = JSON.stringify(JSON.parse(text), null, 2);
      } catch (_) {}
      const dt = (performance.now() - t0).toFixed(1);
      const srvLat = resp.headers.get("x-jakebrain-latency-ms") || dt;
      const srvLvl = resp.headers.get("x-jakebrain-level") || "system";
      metaEl.textContent = "POST " + endpoint + " -> HTTP " + resp.status + " | level=" + srvLvl + " | server=" + srvLat + "ms";
      outEl.textContent = formatted;
      refreshAll();
    } catch (err) {
      metaEl.textContent = "Probe failed";
      outEl.textContent = "Error: " + (err && err.message ? err.message : String(err));
    } finally {
      btnDecide.disabled = false;
      btnPulse.disabled = false;
    }
  }

  document.getElementById("btn-refresh").addEventListener("click", refreshAll);

  document.getElementById("btn-run-decide").addEventListener("click", function() {
    const q = (document.getElementById("probe-question").value || "").trim();
    const domain = (document.getElementById("probe-domain").value || "").trim() || null;
    const level = document.getElementById("probe-level").value || "auto";
    const rawOpts = (document.getElementById("probe-options").value || "").trim();
    const options = rawOpts ? rawOpts.split(",").map(function(s) { return s.trim(); }).filter(Boolean) : [];
    runProbe("/v1/brain/decide", {
      question: q || "Status check for JakeBrain v30 appliance.",
      domain: domain,
      level: level,
      options: options
    });
  });

  document.getElementById("btn-run-pulse").addEventListener("click", function() {
    const rawDuties = (document.getElementById("probe-duties").value || "").trim();
    const duties = rawDuties ? rawDuties.split(",").map(function(s) { return s.trim(); }).filter(Boolean) : null;
    runProbe("/v1/brain/pulse", { duties: duties });
  });

  document.getElementById("btn-copy-json").addEventListener("click", function() {
    const text = document.getElementById("probe-output").textContent || "";
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text);
      document.getElementById("probe-meta").textContent = "Copied JSON to clipboard";
    }
  });

  document.getElementById("btn-clear-json").addEventListener("click", function() {
    document.getElementById("probe-output").textContent = "";
    document.getElementById("probe-meta").textContent = "Cleared";
  });

  document.getElementById("btn-run-council").addEventListener("click", async function() {
    const btn = document.getElementById("btn-run-council");
    const meta = document.getElementById("council-meta");
    btn.disabled = true;
    meta.textContent = "Running POST /v1/brain/council...";
    try {
      const q = (document.getElementById("council-question").value || "").trim();
      const domain = (document.getElementById("council-domain").value || "").trim() || null;
      const rawOpts = (document.getElementById("council-options").value || "").trim();
      const options = rawOpts ? rawOpts.split(",").map(function(s) { return s.trim(); }).filter(Boolean) : [];
      const resp = await fetch("/v1/brain/council", {
        method: "POST",
        headers: authHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ question: q || "Status check", domain: domain, options: options })
      });
      const data = await resp.json();
      renderCouncilResult(data);
      meta.textContent = "HTTP " + resp.status + " | " + (data.latency_ms != null ? data.latency_ms + "ms" : "done");
    } catch (err) {
      meta.textContent = "Council failed: " + (err && err.message ? err.message : String(err));
    } finally {
      btn.disabled = false;
    }
  });

  document.getElementById("btn-search-exemplars").addEventListener("click", async function() {
    const btn = document.getElementById("btn-search-exemplars");
    const meta = document.getElementById("exemplar-search-meta");
    btn.disabled = true;
    meta.textContent = "Searching /v1/brain/exemplars/search...";
    try {
      const query = (document.getElementById("exemplar-query").value || "").trim();
      const domain = (document.getElementById("exemplar-domain").value || "").trim() || null;
      const top_k = Number(document.getElementById("exemplar-topk").value || 4);
      const resp = await fetch("/v1/brain/exemplars/search", {
        method: "POST",
        headers: authHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ query: query || "pricing", domain: domain, top_k: top_k })
      });
      const data = await resp.json();
      renderExemplarSearch(data);
      meta.textContent = (data.count != null ? data.count : 0) + " hits | " + (data.latency_ms != null ? data.latency_ms + "ms" : "done");
    } catch (err) {
      meta.textContent = "Search failed: " + (err && err.message ? err.message : String(err));
    } finally {
      btn.disabled = false;
    }
  });

  document.getElementById("qa-run-decision").addEventListener("click", function() {
    document.getElementById("btn-run-decide").click();
  });

  document.getElementById("qa-trigger-pulse").addEventListener("click", function() {
    document.getElementById("probe-duties").value = "";
    document.getElementById("btn-run-pulse").click();
  });

  document.getElementById("qa-async-qnap").addEventListener("click", async function() {
    const pill = document.getElementById("qnap-sync-pill");
    const st = document.getElementById("quick-action-status");
    pill.textContent = "QNAP Sync: triggering...";
    try {
      const resp = await fetch("/v1/brain/qnap-sync", {
        method: "POST",
        headers: authHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ async: true, include_standby: true })
      });
      const data = await resp.json();
      const sid = data.sync_id || "";
      pill.textContent = "QNAP Sync: " + (data.status || "running") + (sid ? " (" + sid + ")" : "");
      st.textContent = "Async QNAP sync accepted in " + (data.latency_ms != null ? data.latency_ms + "ms" : "ok");
      setTimeout(async function() {
        try {
          const sr = await fetch("/v1/brain/qnap-sync/status" + (sid ? ("?sync_id=" + encodeURIComponent(sid)) : ""), { headers: authHeaders() });
          const sdata = await sr.json();
          pill.textContent = "QNAP Sync: " + (sdata.status || "unknown");
          refreshAll();
        } catch (_) {}
      }, 1500);
    } catch (err) {
      pill.textContent = "QNAP Sync: error";
      st.textContent = String(err && err.message ? err.message : err);
    }
  });

  function startAutoRefresh() {
    if (timerId) clearInterval(timerId);
    timerId = setInterval(function() {
      countdown -= 1;
      if (countdown <= 0) {
        countdown = REFRESH_SEC;
        refreshAll();
      }
      document.getElementById("refresh-countdown").textContent = "Auto: " + countdown + "s";
    }, 1000);
  }

  refreshAll();
  startAutoRefresh();
})();
</script>
</body>
</html>
"""


class JakeBrainHTTPServer(ThreadingHTTPServer):
    """ThreadingHTTPServer carrying a reference to JakeBrainRuntime."""

    daemon_threads = True
    allow_reuse_address = True

    def __init__(
        self,
        server_address: Tuple[str, int],
        handler_cls: type[BaseHTTPRequestHandler],
        runtime: JakeBrainRuntime,
        api_key: Optional[str] = None,
    ) -> None:
        self.runtime = runtime
        self.api_key = api_key if api_key is not None else os.environ.get("JAKEBRAIN_API_KEY", "").strip()
        super().__init__(server_address, handler_cls)


class JakeBrainRequestHandler(BaseHTTPRequestHandler):
    """HTTP/1.1 handler for all 11 JakeBrain v30 endpoints."""

    protocol_version = "HTTP/1.1"
    server: JakeBrainHTTPServer

    def log_message(self, format: str, *args: Any) -> None:
        if os.environ.get("JAKEBRAIN_QUIET_LOGS", "").strip() in ("1", "true", "yes"):
            return
        sys.stderr.write(f"[jakebrain-server] {self.address_string()} - {format % args}\n")

    def _send_cors_and_timing_headers(self, latency_ms: float, level: str = "system") -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type, X-API-Key")
        self.send_header(
            "Access-Control-Expose-Headers",
            "x-jakebrain-latency-ms, x-jakebrain-level, x-jakebrain-node",
        )
        self.send_header("x-jakebrain-latency-ms", f"{latency_ms:.2f}")
        self.send_header("x-jakebrain-level", level)
        self.send_header("x-jakebrain-node", self.server.runtime.hostname)

    def _send_json(self, status: int, payload: Dict[str, Any], t0: float, level: str = "system") -> None:
        latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
        encoded = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self._send_cors_and_timing_headers(latency_ms, level=level)
        self.end_headers()
        self.wfile.write(encoded)

    def _send_html(self, status: int, html_body: str, t0: float, level: str = "system") -> None:
        latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
        encoded = html_body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self._send_cors_and_timing_headers(latency_ms, level=level)
        self.end_headers()
        self.wfile.write(encoded)

    def _check_auth(self, t0: float) -> bool:
        expected = self.server.api_key or os.environ.get("JAKEBRAIN_API_KEY", "").strip()
        if not expected:
            return True
        auth_header = (self.headers.get("Authorization") or "").strip()
        api_key_header = (self.headers.get("X-API-Key") or "").strip()
        token = ""
        if auth_header.lower().startswith("bearer "):
            token = auth_header[7:].strip()
        elif api_key_header:
            token = api_key_header
        if not token or not hmac.compare_digest(token, expected):
            self._send_json(
                HTTPStatus.UNAUTHORIZED,
                {"ok": False, "error": {"message": "Unauthorized: valid Bearer token required.", "type": "auth_error"}},
                t0,
                level="L0",
            )
            return False
        return True

    def _read_json_body(self, allow_empty: bool = False) -> Dict[str, Any]:
        raw_len = self.headers.get("Content-Length")
        if raw_len is None:
            if allow_empty:
                return {}
            return {}
        try:
            length = int(raw_len)
        except ValueError as exc:
            raise ValueError("Invalid Content-Length header.") from exc
        if length < 0 or length > MAX_REQUEST_BODY_BYTES:
            raise ValueError(f"Request body too large (max {MAX_REQUEST_BODY_BYTES} bytes).")
        if length == 0:
            return {}
        raw_bytes = self.rfile.read(length)
        if not raw_bytes.strip():
            return {}
        parsed = json.loads(raw_bytes.decode("utf-8"))
        if not isinstance(parsed, dict):
            raise ValueError("JSON body must be an object.")
        return parsed

    def _send_chat_sse(self, completion: Dict[str, Any], t0: float, level: str) -> None:
        latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self._send_cors_and_timing_headers(latency_ms, level=level)
        self.end_headers()

        cid = completion["id"]
        created = completion["created"]
        model = completion["model"]
        content = completion["choices"][0]["message"]["content"]

        # 1. Role delta chunk
        role_chunk = {
            "id": cid,
            "object": "chat.completion.chunk",
            "created": created,
            "model": model,
            "choices": [{"index": 0, "delta": {"role": "assistant"}, "finish_reason": None}],
        }
        self.wfile.write(f"data: {json.dumps(role_chunk, ensure_ascii=False)}\n\n".encode("utf-8"))
        self.wfile.flush()

        # 2. Content delta chunks (word-grouped for realistic SSE streaming)
        words = content.split(" ") if content else [""]
        chunk_size = 8
        for i in range(0, len(words), chunk_size):
            piece = " ".join(words[i : i + chunk_size])
            if i + chunk_size < len(words):
                piece += " "
            delta_chunk = {
                "id": cid,
                "object": "chat.completion.chunk",
                "created": created,
                "model": model,
                "choices": [{"index": 0, "delta": {"content": piece}, "finish_reason": None}],
            }
            self.wfile.write(f"data: {json.dumps(delta_chunk, ensure_ascii=False)}\n\n".encode("utf-8"))
            self.wfile.flush()

        # 3. Final finish chunk carrying usage & jakebrain_meta
        final_chunk = {
            "id": cid,
            "object": "chat.completion.chunk",
            "created": created,
            "model": model,
            "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
            "usage": completion.get("usage"),
            "jakebrain_meta": completion.get("jakebrain_meta"),
        }
        self.wfile.write(f"data: {json.dumps(final_chunk, ensure_ascii=False)}\n\n".encode("utf-8"))
        self.wfile.write(b"data: [DONE]\n\n")
        self.wfile.flush()

    def do_OPTIONS(self) -> None:
        t0 = time.monotonic()
        self.send_response(HTTPStatus.NO_CONTENT)
        self._send_cors_and_timing_headers(round((time.monotonic() - t0) * 1000.0, 2))
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:
        t0 = time.monotonic()
        path = urllib.parse.urlparse(self.path).path.rstrip("/") or "/"
        if not self._check_auth(t0):
            return

        rt = self.server.runtime
        try:
            if path in ("/", "/dashboard"):
                rt.record_request(path, (time.monotonic() - t0) * 1000.0)
                self._send_html(HTTPStatus.OK, DASHBOARD_HTML, t0)
                return

            if path == "/v1/models":
                res = rt.get_models()
                rt.record_request(path, (time.monotonic() - t0) * 1000.0)
                self._send_json(HTTPStatus.OK, res, t0)
                return

            if path == "/v1/brain/health":
                res = rt.get_health()
                rt.record_request(path, (time.monotonic() - t0) * 1000.0)
                self._send_json(HTTPStatus.OK, res, t0)
                return

            if path == "/v1/brain/organs":
                res = rt.get_organs()
                rt.record_request(path, (time.monotonic() - t0) * 1000.0)
                self._send_json(HTTPStatus.OK, res, t0)
                return

            if path == "/v1/brain/cluster":
                res = rt.get_cluster()
                rt.record_request(path, (time.monotonic() - t0) * 1000.0)
                self._send_json(HTTPStatus.OK, res, t0)
                return

            if path == "/v1/brain/qnap-sync/status":
                qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                sync_id = (qs.get("sync_id") or [None])[0]
                res = rt.get_qnap_sync_status(sync_id=sync_id)
                rt.record_request(path, (time.monotonic() - t0) * 1000.0)
                self._send_json(HTTPStatus.OK, res, t0)
                return

            self._send_json(
                HTTPStatus.NOT_FOUND,
                {"ok": False, "error": {"message": f"Unknown GET endpoint: {path}", "type": "not_found"}},
                t0,
            )
        except Exception as exc:
            rt.record_request(path, (time.monotonic() - t0) * 1000.0, error=True)
            self._send_json(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                {"ok": False, "error": {"message": str(exc), "type": type(exc).__name__}},
                t0,
            )

    def do_POST(self) -> None:
        t0 = time.monotonic()
        path = urllib.parse.urlparse(self.path).path.rstrip("/") or "/"
        if not self._check_auth(t0):
            return

        rt = self.server.runtime
        try:
            allow_empty = path in ("/v1/brain/pulse", "/v1/brain/qnap-sync")
            body = self._read_json_body(allow_empty=allow_empty)

            if path == "/v1/chat/completions":
                stream = bool(body.get("stream", False))
                completion, level = rt.run_chat_completions(body)
                rt.record_request(path, (time.monotonic() - t0) * 1000.0, level=level)
                if stream:
                    self._send_chat_sse(completion, t0, level=level)
                else:
                    self._send_json(HTTPStatus.OK, completion, t0, level=level)
                return

            if path == "/v1/embeddings":
                res = rt.run_embeddings(body)
                rt.record_request(path, (time.monotonic() - t0) * 1000.0)
                self._send_json(HTTPStatus.OK, res, t0)
                return

            if path == "/v1/brain/decide":
                res, level = rt.run_decide(body)
                rt.record_request(path, (time.monotonic() - t0) * 1000.0, level=level)
                self._send_json(HTTPStatus.OK, res, t0, level=level)
                return

            if path == "/v1/brain/council":
                res, level = rt.run_council(body)
                rt.record_request(path, (time.monotonic() - t0) * 1000.0, level=level)
                self._send_json(HTTPStatus.OK, res, t0, level=level)
                return

            if path == "/v1/brain/exemplars/search":
                res = rt.run_exemplars_search(body)
                rt.record_request(path, (time.monotonic() - t0) * 1000.0)
                self._send_json(HTTPStatus.OK, res, t0)
                return

            if path == "/v1/brain/exemplars/add":
                res = rt.run_exemplars_add(body)
                rt.record_request(path, (time.monotonic() - t0) * 1000.0)
                self._send_json(HTTPStatus.OK, res, t0)
                return

            if path == "/v1/brain/exemplars/batch":
                res = rt.run_exemplars_batch(body)
                rt.record_request(path, (time.monotonic() - t0) * 1000.0)
                self._send_json(HTTPStatus.OK, res, t0)
                return

            if path == "/v1/brain/ingest":
                res = rt.run_ingest(body)
                rt.record_request(path, (time.monotonic() - t0) * 1000.0)
                self._send_json(HTTPStatus.OK, res, t0)
                return

            if path == "/v1/brain/pulse":
                duties = body.get("duties")
                if duties is not None and not isinstance(duties, list):
                    raise ValueError("Field 'duties' must be a list of duty IDs or null.")
                options = body.get("options") if isinstance(body.get("options"), dict) else {}
                res = rt.run_pulse(duties=duties, options=options)
                rt.record_request(path, (time.monotonic() - t0) * 1000.0)
                self._send_json(HTTPStatus.OK, res, t0)
                return

            if path == "/v1/brain/qnap-sync":
                res = rt.run_qnap_sync(body)
                rt.record_request(path, (time.monotonic() - t0) * 1000.0)
                self._send_json(HTTPStatus.OK, res, t0)
                return

            self._send_json(
                HTTPStatus.NOT_FOUND,
                {"ok": False, "error": {"message": f"Unknown POST endpoint: {path}", "type": "not_found"}},
                t0,
            )
        except (ValueError, json.JSONDecodeError) as exc:
            rt.record_request(path, (time.monotonic() - t0) * 1000.0, error=True)
            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {"ok": False, "error": {"message": str(exc), "type": "invalid_request_error"}},
                t0,
            )
        except Exception as exc:
            rt.record_request(path, (time.monotonic() - t0) * 1000.0, error=True)
            self._send_json(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                {"ok": False, "error": {"message": str(exc), "type": type(exc).__name__}},
                t0,
            )


def create_server(
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    data_dir: Optional[str | Path] = None,
    qnap_dir: Optional[str | Path] = None,
    role: Optional[str] = None,
    pulse_interval: int = DEFAULT_PULSE_INTERVAL,
    enable_background_pulse: bool = True,
    api_key: Optional[str] = None,
) -> JakeBrainHTTPServer:
    runtime = JakeBrainRuntime(
        data_dir=data_dir,
        qnap_dir=qnap_dir,
        role=role,
        pulse_interval=pulse_interval,
        enable_background_pulse=enable_background_pulse,
    )
    httpd = JakeBrainHTTPServer((host, int(port)), JakeBrainRequestHandler, runtime=runtime, api_key=api_key)
    runtime.start_background_pulse()
    return httpd


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="JakeBrain v30 OpenAI-Compatible + Cognitive HTTP Inference Server (:18890)"
    )
    parser.add_argument("--host", default=os.environ.get("JAKEBRAIN_HOST", DEFAULT_HOST))
    parser.add_argument("--port", type=int, default=int(os.environ.get("JAKEBRAIN_PORT", str(DEFAULT_PORT))))
    parser.add_argument("--pulse-interval", type=int, default=DEFAULT_PULSE_INTERVAL)
    parser.add_argument("--no-background-pulse", action="store_true", help="Disable background autonomic pulse thread")
    parser.add_argument("--data-dir", default=None, help="Override JAKEBRAIN_DATA_DIR")
    parser.add_argument("--qnap-dir", default=None, help="Override JAKEBRAIN_QNAP_DIR")
    parser.add_argument("--role", default=None, help="Override node role (PRIMARY|HOT_STANDBY|LOCAL_APPLIANCE)")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    httpd = create_server(
        host=args.host,
        port=args.port,
        data_dir=args.data_dir,
        qnap_dir=args.qnap_dir,
        role=args.role,
        pulse_interval=args.pulse_interval,
        enable_background_pulse=not args.no_background_pulse,
    )
    bound_host, bound_port = httpd.server_address[:2]

    def _handle_sig(_signum: int, _frame: Any) -> None:
        threading.Thread(target=httpd.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, _handle_sig)
    signal.signal(signal.SIGINT, _handle_sig)

    sys.stderr.write(
        f"[jakebrain-server] v{SERVER_VERSION} listening on http://{bound_host}:{bound_port} "
        f"(role={httpd.runtime.role}, data_dir={httpd.runtime.data_dir}, "
        f"bg_pulse={'on' if not args.no_background_pulse else 'off'})\n"
    )
    sys.stderr.flush()
    try:
        httpd.serve_forever(poll_interval=0.5)
    finally:
        httpd.runtime.stop_background_pulse()
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
