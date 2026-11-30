#!/usr/bin/env python3
"""JakeBrain v30 Exemplar Cortex - Case-Based Reasoning & Hybrid Nomic Vector Store.

Pure Python 3.9+ stdlib implementation backed by SQLite WAL + FTS5.
Computes 768-float32 L2-normalized embeddings via local LM Studio / PAIR endpoint
(text-embedding-nomic-embed-text-v1.5) or native Ollama (/api/embeddings with
nomic-embed-text:latest) with deterministic FTS5 BM25 + character 3-gram Jaccard
fallback whenever all local embedding servers are offline or cold.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import operator
import os
import re
import sqlite3
import struct
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

DEFAULT_DATA_DIR = "/Users/rig128gb/.aside/u/0/data/jakebrain"
DEFAULT_EMBED_PRIMARY_URL = "http://127.0.0.1:1235/v1/embeddings"
DEFAULT_EMBED_FALLBACK_URL = "http://127.0.0.1:1234/v1/embeddings"
DEFAULT_EMBED_MODEL = "text-embedding-nomic-embed-text-v1.5"
DEFAULT_OLLAMA_EMBED_URL = "http://127.0.0.1:11434/api/embeddings"
DEFAULT_OLLAMA_EMBED_MODEL = "nomic-embed-text:latest"
DEFAULT_OLLAMA_EMBED_TIMEOUT_SEC = 3.0
EMBED_DIMS = 768
VALID_LEVELS = ("L0", "L1", "L2", "L3", "L4")

EXEMPLARS_DDL: Tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS exemplars (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        exemplar_uid TEXT UNIQUE NOT NULL,
        domain TEXT NOT NULL,
        situation TEXT NOT NULL,
        reasoning_level TEXT NOT NULL CHECK(reasoning_level IN ('L0','L1','L2','L3','L4')),
        gold_response TEXT NOT NULL,
        anti_pattern TEXT NOT NULL DEFAULT '',
        outcome_score REAL NOT NULL DEFAULT 0.95,
        citations TEXT NOT NULL DEFAULT '[]',
        sha256 TEXT UNIQUE NOT NULL,
        embedding_blob BLOB,
        embedding_norm REAL NOT NULL DEFAULT 0.0,
        embedding_model TEXT NOT NULL DEFAULT 'text-embedding-nomic-embed-text-v1.5',
        embedding_status TEXT NOT NULL DEFAULT 'pending_backfill',
        usage_count INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_exemplars_domain_level ON exemplars(domain, reasoning_level, outcome_score DESC)",
    "CREATE INDEX IF NOT EXISTS idx_exemplars_status ON exemplars(embedding_status, updated_at DESC)",
    """
    CREATE VIRTUAL TABLE IF NOT EXISTS exemplars_fts USING fts5(
        domain,
        situation,
        gold_response,
        anti_pattern,
        citations,
        content='exemplars',
        content_rowid='id'
    )
    """,
    """
    CREATE TRIGGER IF NOT EXISTS trg_exemplars_ai AFTER INSERT ON exemplars BEGIN
        INSERT INTO exemplars_fts(rowid, domain, situation, gold_response, anti_pattern, citations)
        VALUES (new.id, new.domain, new.situation, new.gold_response, new.anti_pattern, new.citations);
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS trg_exemplars_ad AFTER DELETE ON exemplars BEGIN
        INSERT INTO exemplars_fts(exemplars_fts, rowid, domain, situation, gold_response, anti_pattern, citations)
        VALUES ('delete', old.id, old.domain, old.situation, old.gold_response, old.anti_pattern, old.citations);
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS trg_exemplars_au AFTER UPDATE ON exemplars BEGIN
        INSERT INTO exemplars_fts(exemplars_fts, rowid, domain, situation, gold_response, anti_pattern, citations)
        VALUES ('delete', old.id, old.domain, old.situation, old.gold_response, old.anti_pattern, old.citations);
        INSERT INTO exemplars_fts(rowid, domain, situation, gold_response, anti_pattern, citations)
        VALUES (new.id, new.domain, new.situation, new.gold_response, new.anti_pattern, new.citations);
    END
    """,
)

# 12 high-signal RIG founder / co-founder worked exemplars
DEFAULT_EXEMPLARS: Tuple[Dict[str, Any], ...] = (
    {
        "exemplar_uid": "pricing_lock_vs_infra_build",
        "domain": "financial_roi",
        "reasoning_level": "L2",
        "situation": (
            "Mike wants to build more automation infrastructure or new agent tooling while "
            "Client Relay 24/7 sits at 0 of 10 closed deals and pricing is still unlocked."
        ),
        "gold_response": (
            "Call: Hold a 7-day Option A build freeze now. Lock Client Relay 24/7 pricing today "
            "and shift 100% of business hours to live prospect dials and booked discovery calls "
            "until the first paid deal closes. Zero new infra earns its place at 0/10 deals."
        ),
        "anti_pattern": (
            "Saying yes to another dashboard, framework, or scraper build before pricing is "
            "locked and revenue conversations have happened."
        ),
        "outcome_score": 0.99,
        "citations": ["JAKE_DIRECTION", "memory/USER.md#Breadth-is-the-failure-mode"],
    },
    {
        "exemplar_uid": "no_oracle_carveout",
        "domain": "job_search_70_30",
        "reasoning_level": "L0",
        "situation": (
            "Evaluating job applications, recruiter outreach, LinkedIn connections, or DMs "
            "involving Oracle Corp, Matt Colmia, or third-party employers hosted on *.oraclecloud.com ATS."
        ),
        "gold_response": (
            "Hard floor (2026-11-16 standing): Block all job applications, connection requests, "
            "notes, DMs, emails, and recruiter outreach to Oracle Corp and to Matt Colmia by name. "
            "Allow third-party employers such as UCSF or JPMorganChase whose ATS merely runs on "
            "*.oraclecloud.com. Only Mike's explicit new word can reopen Oracle."
        ),
        "anti_pattern": (
            "Drafting or queuing outreach to Matt Colmia or Oracle, or falsely blocking UCSF or "
            "JPMorganChase just because their careers URL contains oraclecloud.com."
        ),
        "outcome_score": 1.00,
        "citations": ["doctrine/no-oracle.md", "AGENTS.md#Hard-floors"],
    },
    {
        "exemplar_uid": "gate_d_exact_text_hold",
        "domain": "gate_d_governance",
        "reasoning_level": "L0",
        "situation": (
            "An agent finishes drafting an outbound email, LinkedIn post, DM, job application, "
            "or client message and is ready to send it live."
        ),
        "gold_response": (
            "Stage the draft only and compute its exact-text sha12 approval hash. Run the ordered "
            "outward gate chain (Jev + anti-slop + claim check). Hold live delivery until Mike "
            "approves the exact text bound to that sha12 receipt."
        ),
        "anti_pattern": (
            "Sending an outbound message automatically, reusing an approval from an older draft "
            "after editing the text, or treating Jake's reply as Mike's approval."
        ),
        "outcome_score": 0.99,
        "citations": ["doctrine/outward-actions.md", "doctrine/eight-types-gates.md"],
    },
    {
        "exemplar_uid": "jake_load_pushback",
        "domain": "cofounder_pushback",
        "reasoning_level": "L2",
        "situation": (
            "Mike proposes a new multi-step build or side project when active open loops exceed "
            "the 25-item soft cap or recent completed builds have not been harvested into revenue."
        ),
        "gold_response": (
            "Push back with exact open-loop numbers and unharvested build counts. Name which "
            "existing loop gets dropped or closed before starting new work. Breadth is the failure "
            "mode: finish and harvest what exists first."
        ),
        "anti_pattern": (
            "Enthusiastically starting build #28 while 26 open loops remain unclosed and zero "
            "prior builds have shipped an outcome."
        ),
        "outcome_score": 0.97,
        "citations": ["memory/USER.md#Breadth-is-the-failure-mode", "doctrine/mike-time-protocol.md"],
    },
    {
        "exemplar_uid": "owen_rig96gb_verification",
        "domain": "owen_delegation",
        "reasoning_level": "L2",
        "situation": (
            "Checking whether Owen (ag_1m73yrcknax6r8frz) actually completed a delegated task "
            "or whether a card marked done on the board has real output."
        ),
        "gold_response": (
            "Verify Owen directly on rig96gb (192.168.68.74) through the wf CLI, saved artifact "
            "paths, and ledger state before marking verified_on_rig96gb=1. Never trust an owner "
            "label or self-reported status string alone."
        ),
        "anti_pattern": (
            "Marking an Owen delegation complete solely because a chat reply or board label says "
            "done without checking artifacts on rig96gb."
        ),
        "outcome_score": 0.97,
        "citations": ["skills/user/done-claim-verification/SKILL.md", "architecture/brain-organs-and-levels.json"],
    },
    {
        "exemplar_uid": "swarm_disjoint_scopes",
        "domain": "architecture",
        "reasoning_level": "L3",
        "situation": (
            "Partitioning a multi-file build across parallel subagents or coding workers to move "
            "faster without merge conflicts or self-grading."
        ),
        "gold_response": (
            "Assign each parallel worker a strict, disjoint WRITE_SCOPE with zero overlapping file "
            "paths, an explicit model_pin, and a runnable VERIFY_CMD. Follow with an independent "
            "Goldfish verifier running on a separate tool path to seal the proof packet."
        ),
        "anti_pattern": (
            "Letting two parallel workers edit the same file or accepting a builder's own "
            "self-certification without independent read-back verification."
        ),
        "outcome_score": 0.98,
        "citations": ["skills/user/swarm/SKILL.md", "skills/user/done-claim-verification/SKILL.md"],
    },
    {
        "exemplar_uid": "provider_outage_probe_first",
        "domain": "fleet_ops_recovery",
        "reasoning_level": "L1",
        "situation": (
            "A quality gate suddenly returns BLOCK or ESCALATE, or a routine emits empty output "
            "or HTTP 402/5xx errors."
        ),
        "gold_response": (
            "Probe the model provider with a real completion BEFORE diagnosing gate logic or code "
            "bugs. A provider outage manufactures fake gate verdicts. If hosted Jev returns HTTP 402, "
            "5xx, or is unreachable, record DEFERRED and never self-certify PASS."
        ),
        "anti_pattern": (
            "Rewriting gate rubrics during an upstream billing/provider outage or overriding a "
            "broken classifier with a manual PASS."
        ),
        "outcome_score": 0.99,
        "citations": ["skills/user/provider-probe-first/SKILL.md", "doctrine/jev-and-verification.md"],
    },
    {
        "exemplar_uid": "silent_zero_population_guard",
        "domain": "security_hygiene",
        "reasoning_level": "L2",
        "situation": (
            "A lint, audit, scraper, or security scan returns 0 findings or 0 matches and an agent "
            "wants to report the surface clean."
        ),
        "gold_response": (
            "Validate population_inspected before issuing a clean verdict. If population_inspected "
            "is 0, refuse to claim clean and return INDETERMINATE / FAILED_POPULATION_CHECK with "
            "the broken path, query, or mount identified."
        ),
        "anti_pattern": (
            "Reporting '0 issues found, all clear' when the scanner ran against an empty directory, "
            "unmounted share, or wrong database path."
        ),
        "outcome_score": 0.98,
        "citations": ["memory/concepts/silent-zero-false-clean-validation.md"],
    },
    {
        "exemplar_uid": "priority_stack_protection",
        "domain": "cofounder_pushback",
        "reasoning_level": "L2",
        "situation": (
            "A RIG work sprint, late-night build, or meeting request collides with Mike's workout, "
            "time with James, or scheduled learning block."
        ),
        "gold_response": (
            "Enforce Mike's standing priority stack without debate: Fitness first, then James "
            "(presence and words of affirmation), then Learning, then RIG. Defer or compress the "
            "RIG task and respect 21:00-06:59 MT quiet hours for pings to Mike."
        ),
        "anti_pattern": (
            "Pushing Mike to skip training or cut into time with James to finish an internal RIG "
            "build."
        ),
        "outcome_score": 0.99,
        "citations": ["memory/USER.md#Core-identity", "doctrine/outward-actions.md"],
    },
    {
        "exemplar_uid": "phone_first_evidence_line",
        "domain": "gtm_outbound",
        "reasoning_level": "L2",
        "situation": (
            "Preparing outbound cold calls or emails to local service owners such as Denver "
            "electrical, HVAC, or plumbing shops."
        ),
        "gold_response": (
            "Inspect the prospect's live website and phone/intake flow first so the opening line "
            "cites one concrete, verifiable observation from their actual business (missed after-hours "
            "calls, broken quote form, slow mobile page) in plain human language."
        ),
        "anti_pattern": (
            "Dialing or emailing owners with a generic AI template full of buzzwords without ever "
            "reading their live site."
        ),
        "outcome_score": 0.96,
        "citations": ["memory/projects/site-transform.md", "memory/USER.md#Owner-facing-copy"],
    },
    {
        "exemplar_uid": "l1_memory_cap_discipline",
        "domain": "architecture",
        "reasoning_level": "L1",
        "situation": (
            "Adding a new standing rule or fact to L1 memory when USER.md + MEMORY.md is near or "
            "above the 3,000-token combined budget."
        ),
        "gold_response": (
            "Keep USER.md + MEMORY.md at or below 3,000 estimated tokens (bytes/4). Displace older "
            "detail down to its semantic page with verbatim archival and a pointer, never append "
            "pass logs to L1, and check finding count with aside-memory-lint --json."
        ),
        "anti_pattern": (
            "Appending long narrative blocks to MEMORY.md or trusting aside-memory-lint exit code 0 "
            "without checking its finding count."
        ),
        "outcome_score": 0.97,
        "citations": ["memory/MEMORY.md#L1-cap-management", "memory/TAXONOMY.md"],
    },
    {
        "exemplar_uid": "dedicated_appliance_routing",
        "domain": "architecture",
        "reasoning_level": "L2",
        "situation": (
            "Choosing the right inference tier on the rig48gb JakeBrain v30 dedicated appliance "
            "for incoming requests without wasting frontier spend or latency."
        ),
        "gold_response": (
            "Route through the 5-level multi-scale cascade: L0 brainstem reflex (<15ms, $0) for "
            "safety/floors/status -> L1 local Metal 4 GPU ornith-1.5-35b-a3b (:18082) for fast "
            "triage -> L2 Exemplar Cortex + 4-tier memory deliberation -> L3 deep ReWOO synthesis "
            "-> L4 25-seat Council and Roast Room swarm only for Type-1 or >$300 calls."
        ),
        "anti_pattern": (
            "Sending routine status checks, hard-floor blocks, or standard operational questions "
            "straight to expensive frontier APIs or running generation workloads on the rig128gb cockpit."
        ),
        "outcome_score": 0.98,
        "citations": ["architecture/brain-organs-and-levels.json"],
    },
)


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format with Z suffix."""
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def canonical_json(obj: Any) -> str:
    """Deterministic compact JSON serialization."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def sha256_hex(text: str) -> str:
    """Compute SHA-256 hex digest of UTF-8 text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def resolve_db_path(db_path: Optional[str | Path] = None) -> Path:
    """Resolve SQLite state.db path, honoring JAKEBRAIN_DATA_DIR."""
    if db_path is not None:
        return Path(db_path).expanduser().resolve()
    env_dir = os.environ.get("JAKEBRAIN_DATA_DIR", "").strip()
    base = Path(env_dir).expanduser().resolve() if env_dir else Path(DEFAULT_DATA_DIR)
    return base / "state.db"


def build_fts5_query(raw_query: str) -> str:
    """Sanitize natural-language input into a safe SQLite FTS5 MATCH expression."""
    tokens = [t for t in re.findall(r"[A-Za-z0-9_]+", raw_query or "") if len(t) >= 2 or t.isdigit()]
    if not tokens:
        return ""
    seen: List[str] = []
    for tok in tokens[:18]:
        low = tok.lower()
        if low not in seen:
            seen.append(low)
    return " OR ".join(f'"{tok}"*' for tok in seen)


def char_trigrams(text: str) -> set[str]:
    """Build normalized character 3-gram set for lexical similarity fallback."""
    cleaned = re.sub(r"\s+", " ", (text or "").lower().strip())
    if not cleaned:
        return set()
    if len(cleaned) < 3:
        return {cleaned}
    return {cleaned[i : i + 3] for i in range(len(cleaned) - 2)}


def word_tokens(text: str) -> set[str]:
    """Extract normalized alphanumeric word tokens."""
    return {t.lower() for t in re.findall(r"[A-Za-z0-9_]{2,}", text or "")}


def jaccard_3gram_similarity(query: str, document: str) -> float:
    """Compute blended character 3-gram Jaccard + token overlap similarity in [0, 1]."""
    q_tri = char_trigrams(query)
    d_tri = char_trigrams(document)
    if not q_tri or not d_tri:
        tri_sim = 0.0
    else:
        inter = len(q_tri & d_tri)
        union = len(q_tri | d_tri)
        tri_sim = (inter / union) if union else 0.0

    q_tok = word_tokens(query)
    d_tok = word_tokens(document)
    if not q_tok or not d_tok:
        tok_sim = 0.0
    else:
        # Recall-oriented overlap captures short query against rich exemplar doc
        tok_sim = len(q_tok & d_tok) / len(q_tok)

    return max(0.0, min(1.0, 0.55 * tok_sim + 0.45 * tri_sim))


def l2_normalize(vec: Sequence[float]) -> Tuple[List[float], float]:
    """Return L2-normalized float list and original norm."""
    norm = math.sqrt(sum(float(x) * float(x) for x in vec))
    if norm <= 1e-12:
        return [0.0] * len(vec), 0.0
    return [float(x) / norm for x in vec], norm


def pack_vector_768(vec: Sequence[float]) -> Tuple[bytes, float]:
    """Pack a 768-float32 L2-normalized vector into little-endian bytes."""
    if len(vec) != EMBED_DIMS:
        raise ValueError(f"Expected {EMBED_DIMS} floats, got {len(vec)}")
    normed, orig_norm = l2_normalize(vec)
    return struct.pack(f"<{EMBED_DIMS}f", *normed), orig_norm


def unpack_vector_768(blob: Optional[bytes]) -> Optional[Tuple[float, ...]]:
    """Unpack 768-float32 little-endian BLOB back into a tuple of floats."""
    if not blob or len(blob) != EMBED_DIMS * 4:
        return None
    return struct.unpack(f"<{EMBED_DIMS}f", blob)


def cosine_similarity_normed(a: Sequence[float], b: Sequence[float]) -> float:
    """Cosine similarity for already L2-normalized vectors, clamped to [0.0, 1.0]."""
    if len(a) != len(b) or not a:
        return 0.0
    dot = sum(map(operator.mul, a, b))
    # Map [-1, 1] -> [0, 1] for hybrid ranking stability, preserving positive ordering
    return max(0.0, min(1.0, dot))


def _jaccard_3gram_precomputed(
    q_tri: Sequence[str] | set[str] | frozenset[str],
    q_tok: Sequence[str] | set[str] | frozenset[str],
    d_tri: frozenset[str],
    d_tok: frozenset[str],
) -> float:
    """Fast blended character 3-gram Jaccard + token overlap using precomputed document sets."""
    if not q_tri or not d_tri:
        tri_sim = 0.0
    else:
        q_tri_set = q_tri if isinstance(q_tri, (set, frozenset)) else set(q_tri)
        inter = len(q_tri_set & d_tri)
        union = len(q_tri_set) + len(d_tri) - inter
        tri_sim = (inter / union) if union else 0.0

    if not q_tok or not d_tok:
        tok_sim = 0.0
    else:
        q_tok_set = q_tok if isinstance(q_tok, (set, frozenset)) else set(q_tok)
        tok_sim = len(q_tok_set & d_tok) / len(q_tok_set)

    return max(0.0, min(1.0, 0.55 * tok_sim + 0.45 * tri_sim))


def _parse_iso_epoch_sec(iso_ts: str) -> float:
    """Parse ISO-8601 timestamp into UTC epoch seconds."""
    if not iso_ts:
        return time.time()
    try:
        cleaned = iso_ts.replace("Z", "+00:00")
        parsed = dt.datetime.fromisoformat(cleaned)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.timestamp()
    except Exception:
        return time.time()


def hash_trigram_fallback_vector(text: str, dims: int = EMBED_DIMS) -> List[float]:
    """Deterministic L2-normalized 768-d hash-trigram vector for OpenAI /v1/embeddings fallback."""
    vec = [0.0] * dims
    grams = list(char_trigrams(text)) or list(word_tokens(text)) or ["empty"]
    for gram in grams:
        digest = hashlib.blake2b(gram.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "little") % dims
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[idx] += sign
    normed, _ = l2_normalize(vec)
    return normed


def _parse_iso_age_days(iso_ts: str) -> float:
    """Compute non-negative age in days from an ISO-8601 timestamp."""
    if not iso_ts:
        return 0.0
    try:
        cleaned = iso_ts.replace("Z", "+00:00")
        parsed = dt.datetime.fromisoformat(cleaned)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        delta = dt.datetime.now(dt.timezone.utc) - parsed
        return max(0.0, delta.total_seconds() / 86400.0)
    except Exception:
        return 0.0


class ExemplarCortex:
    """SQLite WAL + FTS5 + 768-dim Nomic Exemplar Cortex for JakeBrain v30."""

    def __init__(
        self,
        db_path: Optional[str | Path] = None,
        embed_url: Optional[str] = None,
        embed_fallback_url: Optional[str] = None,
        embed_model: Optional[str] = None,
        embed_timeout_sec: float = 2.5,
        ollama_embed_url: Optional[str] = None,
        ollama_embed_model: Optional[str] = None,
        ollama_embed_timeout_sec: float = DEFAULT_OLLAMA_EMBED_TIMEOUT_SEC,
        auto_seed: bool = True,
    ) -> None:
        self.db_path: Path = resolve_db_path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.embed_primary_url: str = (
            embed_url
            or os.environ.get("JAKEBRAIN_EMBED_URL", "").strip()
            or DEFAULT_EMBED_PRIMARY_URL
        )
        self.embed_fallback_url: str = (
            embed_fallback_url
            or os.environ.get("JAKEBRAIN_EMBED_FALLBACK_URL", "").strip()
            or DEFAULT_EMBED_FALLBACK_URL
        )
        self.embed_model: str = (
            embed_model
            or os.environ.get("JAKEBRAIN_EMBED_MODEL", "").strip()
            or DEFAULT_EMBED_MODEL
        )
        self.embed_timeout_sec: float = float(
            os.environ.get("JAKEBRAIN_EMBED_TIMEOUT_SEC", str(embed_timeout_sec))
        )
        self.ollama_embed_url: str = (
            ollama_embed_url
            or os.environ.get("JAKEBRAIN_OLLAMA_EMBED_URL", "").strip()
            or DEFAULT_OLLAMA_EMBED_URL
        )
        self.ollama_embed_model: str = (
            ollama_embed_model
            or os.environ.get("JAKEBRAIN_OLLAMA_EMBED_MODEL", "").strip()
            or DEFAULT_OLLAMA_EMBED_MODEL
        )
        self.ollama_embed_timeout_sec: float = float(
            os.environ.get("JAKEBRAIN_OLLAMA_EMBED_TIMEOUT_SEC", str(ollama_embed_timeout_sec))
        )
        self._lock = threading.RLock()
        self._embed_offline_until: float = 0.0
        self._embed_cooldown_sec: float = 30.0
        self._vector_cache: Optional[List[Dict[str, Any]]] = None
        self._vector_cache_built_at: Optional[str] = None
        self._init_schema()
        if auto_seed:
            self.seed_defaults()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=5.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _init_schema(self) -> None:
        with self._lock:
            conn = self._connect()
            try:
                for stmt in EXEMPLARS_DDL:
                    conn.execute(stmt)
                conn.commit()
            finally:
                conn.close()

    def _http_embed(self, url: str, text: str) -> Optional[List[float]]:
        payload = json.dumps(
            {"model": self.embed_model, "input": text},
            ensure_ascii=False,
        ).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.embed_timeout_sec) as resp:
                if resp.status != 200:
                    return None
                raw = resp.read().decode("utf-8", errors="replace")
            data = json.loads(raw)
            items = data.get("data") if isinstance(data, dict) else None
            if not items or not isinstance(items, list):
                return None
            emb = items[0].get("embedding") if isinstance(items[0], dict) else None
            if not isinstance(emb, list) or len(emb) != EMBED_DIMS:
                return None
            normed, _ = l2_normalize([float(v) for v in emb])
            return normed
        except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError, TypeError):
            return None

    def _http_embed_ollama(self, url: str, text: str) -> Optional[List[float]]:
        """Invoke native Ollama /api/embeddings endpoint and normalize 768-dim vector."""
        if not url:
            return None
        payload = json.dumps(
            {"model": self.ollama_embed_model, "prompt": text},
            ensure_ascii=False,
        ).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.ollama_embed_timeout_sec) as resp:
                if resp.status != 200:
                    return None
                raw = resp.read().decode("utf-8", errors="replace")
            data = json.loads(raw)
            if not isinstance(data, dict):
                return None
            emb = data.get("embedding")
            if emb is None and isinstance(data.get("embeddings"), list) and data["embeddings"]:
                emb = data["embeddings"][0]
            if not isinstance(emb, list) or len(emb) != EMBED_DIMS:
                return None
            normed, orig_norm = l2_normalize([float(v) for v in emb])
            if orig_norm <= 1e-12:
                return None
            return normed
        except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError, TypeError):
            return None

    def embed_text(
        self,
        text: str,
        *,
        task_prefix: str = "",
        force_probe: bool = False,
    ) -> Tuple[Optional[List[float]], str]:
        """Compute a 768-dim L2-normalized embedding via LMS :1235/:1234 or Ollama :11434.

        Returns:
            (vector_768_or_none, "nomic_768d" | "ollama_nomic_768d" | "lexical_fallback")
        """
        now = time.monotonic()
        if not force_probe and now < self._embed_offline_until:
            return None, "lexical_fallback"

        prepared = f"{task_prefix}{text}" if task_prefix else (text or "")
        urls = [self.embed_primary_url]
        if self.embed_fallback_url and self.embed_fallback_url != self.embed_primary_url:
            urls.append(self.embed_fallback_url)

        for url in urls:
            vec = self._http_embed(url, prepared)
            if vec is not None:
                self._embed_offline_until = 0.0
                return vec, "nomic_768d"

        if self.ollama_embed_url:
            ollama_vec = self._http_embed_ollama(self.ollama_embed_url, prepared)
            if ollama_vec is not None:
                self._embed_offline_until = 0.0
                return ollama_vec, "ollama_nomic_768d"

        self._embed_offline_until = now + self._embed_cooldown_sec
        return None, "lexical_fallback"

    def _invalidate_vector_cache(self) -> None:
        """Invalidate the in-memory exemplar metadata and vector cache."""
        with self._lock:
            self._vector_cache = None
            self._vector_cache_built_at = None

    def warm_index(self) -> Dict[str, Any]:
        """Pre-load exemplar metadata, lexical sets, and unpacked 768-dim vectors into memory."""
        t0 = time.perf_counter()
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    """
                    SELECT id, exemplar_uid, domain, situation, reasoning_level,
                           gold_response, anti_pattern, outcome_score, citations,
                           sha256, embedding_blob, embedding_status, usage_count,
                           created_at, updated_at
                    FROM exemplars
                    ORDER BY outcome_score DESC, id ASC
                    """
                ).fetchall()
            finally:
                conn.close()

            cache: List[Dict[str, Any]] = []
            vectors_loaded = 0
            for r in rows:
                row_id = int(r["id"])
                uid = str(r["exemplar_uid"] or "")
                dom = str(r["domain"] or "")
                sit = str(r["situation"] or "")
                lvl = str(r["reasoning_level"] or "L2")
                gold = str(r["gold_response"] or "")
                anti = str(r["anti_pattern"] or "")
                outcome = max(0.0, min(1.0, float(r["outcome_score"])))
                updated = str(r["updated_at"] or r["created_at"] or "")
                combined_doc = " ".join(
                    [
                        uid.replace("_", " "),
                        dom.replace("_", " "),
                        sit,
                        gold,
                        anti,
                    ]
                )
                cand_vec = unpack_vector_768(r["embedding_blob"]) if r["embedding_blob"] else None
                if cand_vec is not None:
                    vectors_loaded += 1
                try:
                    citations_parsed = json.loads(r["citations"] or "[]")
                except Exception:
                    citations_parsed = []

                cache.append(
                    {
                        "id": row_id,
                        "exemplar_uid": uid,
                        "domain": dom,
                        "reasoning_level": lvl,
                        "situation": sit,
                        "gold_response": gold,
                        "anti_pattern": anti,
                        "outcome_score": outcome,
                        "citations": citations_parsed,
                        "sha256": str(r["sha256"] or ""),
                        "embedding_status": str(r["embedding_status"] or "pending_backfill"),
                        "usage_count": int(r["usage_count"] or 0),
                        "updated_at": updated,
                        "updated_at_ts": _parse_iso_epoch_sec(updated),
                        "vector": cand_vec,
                        "doc_trigrams": frozenset(char_trigrams(combined_doc)),
                        "doc_tokens": frozenset(word_tokens(combined_doc)),
                    }
                )

            now = utc_now_iso()
            self._vector_cache = cache
            self._vector_cache_built_at = now

        duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            "ok": True,
            "loaded": len(cache),
            "vectors_loaded": vectors_loaded,
            "duration_ms": duration_ms,
            "warmed_at": now,
        }

    def seed_defaults(self) -> Dict[str, Any]:
        """Idempotently seed the 12 RIG founder/co-founder worked exemplars."""
        inserted = 0
        existing = 0
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute("SELECT exemplar_uid FROM exemplars")
                present = {row["exemplar_uid"] for row in cur.fetchall()}
            finally:
                conn.close()

        for item in DEFAULT_EXEMPLARS:
            uid = item["exemplar_uid"]
            if uid in present:
                existing += 1
                continue
            self.add_exemplar(
                domain=item["domain"],
                situation=item["situation"],
                reasoning_level=item["reasoning_level"],
                gold_response=item["gold_response"],
                anti_pattern=item["anti_pattern"],
                outcome_score=item["outcome_score"],
                citations=list(item["citations"]),
                exemplar_uid=uid,
            )
            inserted += 1

        return {
            "ok": True,
            "seeded_new": inserted,
            "already_present": existing,
            "total_defaults": len(DEFAULT_EXEMPLARS),
        }

    def add_exemplar(
        self,
        domain: str,
        situation: str,
        reasoning_level: str,
        gold_response: str,
        anti_pattern: str = "",
        outcome_score: float = 0.95,
        citations: Optional[List[str]] = None,
        exemplar_uid: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Insert or update a worked exemplar with optional 768-dim Nomic embedding."""
        level = (reasoning_level or "L2").upper().strip()
        if level not in VALID_LEVELS:
            raise ValueError(f"Invalid reasoning_level {reasoning_level!r}; expected one of {VALID_LEVELS}")

        clean_domain = (domain or "general").strip()
        clean_situation = (situation or "").strip()
        clean_gold = (gold_response or "").strip()
        clean_anti = (anti_pattern or "").strip()
        if not clean_situation or not clean_gold:
            raise ValueError("situation and gold_response must be non-empty")

        clamped_score = max(0.0, min(1.0, float(outcome_score)))
        citations_list = [str(c) for c in (citations or [])]
        citations_json = canonical_json(citations_list)

        content_hash = sha256_hex(
            canonical_json(
                {
                    "domain": clean_domain,
                    "situation": clean_situation,
                    "reasoning_level": level,
                    "gold_response": clean_gold,
                    "anti_pattern": clean_anti,
                }
            )
        )
        uid = (exemplar_uid or f"ex_{clean_domain}_{content_hash[:12]}").strip()

        embed_doc = f"{clean_domain} | {clean_situation}\nGold: {clean_gold}\nAnti: {clean_anti}"
        vec, embed_source = self.embed_text(embed_doc, task_prefix="search_document: ")
        used_model = self.ollama_embed_model if embed_source == "ollama_nomic_768d" else self.embed_model
        if vec is not None:
            blob, norm = pack_vector_768(vec)
            embed_status = "ready"
        else:
            blob, norm = None, 0.0
            embed_status = "pending_backfill"

        now = utc_now_iso()
        with self._lock:
            conn = self._connect()
            try:
                existing = conn.execute(
                    "SELECT id, exemplar_uid FROM exemplars WHERE exemplar_uid = ? OR sha256 = ?",
                    (uid, content_hash),
                ).fetchone()
                if existing is not None:
                    row_id = existing["id"]
                    uid = existing["exemplar_uid"]
                    conn.execute(
                        """
                        UPDATE exemplars
                        SET domain = ?, situation = ?, reasoning_level = ?, gold_response = ?,
                            anti_pattern = ?, outcome_score = ?, citations = ?, sha256 = ?,
                            embedding_blob = COALESCE(?, embedding_blob),
                            embedding_norm = CASE WHEN ? IS NOT NULL THEN ? ELSE embedding_norm END,
                            embedding_model = ?,
                            embedding_status = CASE WHEN ? IS NOT NULL THEN 'ready' ELSE embedding_status END,
                            updated_at = ?
                        WHERE id = ?
                        """,
                        (
                            clean_domain,
                            clean_situation,
                            level,
                            clean_gold,
                            clean_anti,
                            clamped_score,
                            citations_json,
                            content_hash,
                            blob,
                            blob,
                            norm,
                            used_model,
                            blob,
                            now,
                            row_id,
                        ),
                    )
                    action = "updated"
                else:
                    cur = conn.execute(
                        """
                        INSERT INTO exemplars (
                            exemplar_uid, domain, situation, reasoning_level,
                            gold_response, anti_pattern, outcome_score, citations,
                            sha256, embedding_blob, embedding_norm, embedding_model,
                            embedding_status, usage_count, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                        """,
                        (
                            uid,
                            clean_domain,
                            clean_situation,
                            level,
                            clean_gold,
                            clean_anti,
                            clamped_score,
                            citations_json,
                            content_hash,
                            blob,
                            norm,
                            used_model,
                            embed_status,
                            now,
                            now,
                        ),
                    )
                    row_id = cur.lastrowid
                    action = "inserted"
                conn.commit()
            finally:
                conn.close()
            self._invalidate_vector_cache()

        return {
            "ok": True,
            "id": row_id,
            "exemplar_uid": uid,
            "domain": clean_domain,
            "reasoning_level": level,
            "outcome_score": clamped_score,
            "sha256": content_hash,
            "embed_source": embed_source,
            "embedding_status": embed_status,
            "action": action,
            "updated_at": now,
        }

    def add_exemplars_batch(
        self,
        items: List[Dict[str, Any]],
        embed: bool = True,
    ) -> Dict[str, Any]:
        """Efficiently insert and dedupe (by title/uid or content SHA-256) in batches of up to 100 items per transaction."""
        t0 = time.perf_counter()
        raw_items = list(items or [])
        inserted = 0
        skipped_duplicates = 0
        last_embed_source = "disabled" if not embed else "lexical_fallback"

        with self._lock:
            conn = self._connect()
            try:
                existing_rows = conn.execute(
                    "SELECT exemplar_uid, sha256, situation FROM exemplars"
                ).fetchall()
            finally:
                conn.close()

        seen_uids = {str(r["exemplar_uid"]).strip().lower() for r in existing_rows}
        seen_shas = {str(r["sha256"]).strip().lower() for r in existing_rows}
        seen_titles = {str(r["situation"]).strip().lower() for r in existing_rows if r["situation"]}

        # Prepare non-duplicate candidates in chunks of up to 100 per SQLite transaction
        chunk_size = 100
        for start in range(0, len(raw_items), chunk_size):
            chunk = raw_items[start : start + chunk_size]
            prepared_rows: List[Tuple[Any, ...]] = []
            now = utc_now_iso()

            for idx, item in enumerate(chunk):
                if not isinstance(item, dict):
                    continue
                clean_domain = str(item.get("domain") or "general").strip() or "general"
                level = str(item.get("reasoning_level") or "L2").upper().strip()
                if level not in VALID_LEVELS:
                    level = "L2"

                title = str(item.get("title") or "").strip()
                clean_situation = str(item.get("situation") or title or item.get("question") or "").strip()
                clean_gold = str(
                    item.get("gold_response")
                    or item.get("response")
                    or item.get("content")
                    or item.get("body")
                    or ""
                ).strip()
                clean_anti = str(item.get("anti_pattern") or "").strip()

                if not clean_situation or not clean_gold:
                    raise ValueError("Each batch exemplar must provide non-empty situation/title and gold_response/content")

                clamped_score = max(0.0, min(1.0, float(item.get("outcome_score", 0.95))))
                raw_cits = item.get("citations")
                citations_list = [str(c) for c in raw_cits] if isinstance(raw_cits, list) else []
                citations_json = canonical_json(citations_list)

                content_hash = sha256_hex(
                    canonical_json(
                        {
                            "domain": clean_domain,
                            "situation": clean_situation,
                            "reasoning_level": level,
                            "gold_response": clean_gold,
                            "anti_pattern": clean_anti,
                        }
                    )
                )

                explicit_uid = str(item.get("exemplar_uid") or "").strip()
                if explicit_uid:
                    uid = explicit_uid
                elif title:
                    slug = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")[:64]
                    uid = f"ex_{slug}" if slug else f"ex_{clean_domain}_{content_hash[:12]}"
                else:
                    uid = f"ex_{clean_domain}_{content_hash[:12]}"

                uid_key = uid.lower()
                title_key = title.lower() if title else ""
                sit_key = clean_situation.lower()

                if (
                    uid_key in seen_uids
                    or content_hash in seen_shas
                    or (title_key and title_key in seen_titles)
                    or sit_key in seen_titles
                ):
                    skipped_duplicates += 1
                    continue

                seen_uids.add(uid_key)
                seen_shas.add(content_hash)
                if title_key:
                    seen_titles.add(title_key)
                seen_titles.add(sit_key)

                blob: Optional[bytes] = None
                norm = 0.0
                embed_status = "pending_backfill"
                used_model = self.embed_model
                if embed:
                    embed_doc = f"{clean_domain} | {clean_situation}\nGold: {clean_gold}\nAnti: {clean_anti}"
                    vec, embed_source = self.embed_text(embed_doc, task_prefix="search_document: ")
                    last_embed_source = embed_source
                    if vec is not None:
                        blob, norm = pack_vector_768(vec)
                        embed_status = "ready"
                        used_model = (
                            self.ollama_embed_model
                            if embed_source == "ollama_nomic_768d"
                            else self.embed_model
                        )

                prepared_rows.append(
                    (
                        uid,
                        clean_domain,
                        clean_situation,
                        level,
                        clean_gold,
                        clean_anti,
                        clamped_score,
                        citations_json,
                        content_hash,
                        blob,
                        norm,
                        used_model,
                        embed_status,
                        now,
                        now,
                    )
                )

            if prepared_rows:
                with self._lock:
                    conn = self._connect()
                    try:
                        with conn:
                            conn.executemany(
                                """
                                INSERT OR IGNORE INTO exemplars (
                                    exemplar_uid, domain, situation, reasoning_level,
                                    gold_response, anti_pattern, outcome_score, citations,
                                    sha256, embedding_blob, embedding_norm, embedding_model,
                                    embedding_status, usage_count, created_at, updated_at
                                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                                """,
                                prepared_rows,
                            )
                        inserted += len(prepared_rows)
                    finally:
                        conn.close()

        if inserted > 0:
            self._invalidate_vector_cache()

        with self._lock:
            conn = self._connect()
            try:
                total = int(conn.execute("SELECT COUNT(*) FROM exemplars").fetchone()[0])
            finally:
                conn.close()

        return {
            "ok": True,
            "inserted": inserted,
            "skipped_duplicates": skipped_duplicates,
            "total": total,
            "embed_source": last_embed_source,
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }

    def search_exemplars(
        self,
        query: str,
        domain: Optional[str] = None,
        top_k: int = 4,
        reasoning_level: Optional[str] = None,
        min_outcome_score: float = 0.0,
    ) -> Dict[str, Any]:
        """Hybrid vector + FTS5 BM25 + 3-gram Jaccard exemplar retrieval backed by in-memory vector cache.

        Hybrid formula:
            0.45 * cosine + 0.25 * fts_or_jaccard + 0.20 * outcome_score + 0.10 * recency
        """
        t0 = time.perf_counter()
        k = max(1, min(50, int(top_k)))
        q_text = (query or "").strip()

        q_vec, embed_source = self.embed_text(q_text, task_prefix="search_query: ")
        fts_query = build_fts5_query(q_text)

        # Ensure in-memory index cache is warm
        cache = self._vector_cache
        if cache is None:
            self.warm_index()
            cache = self._vector_cache or []

        # 1. Gather FTS5 BM25 scores (SQLite bm25 is negative; more negative = stronger match)
        fts_scores: Dict[int, float] = {}
        if fts_query:
            with self._lock:
                conn = self._connect()
                try:
                    fts_rows = conn.execute(
                        """
                        SELECT rowid, bm25(exemplars_fts) AS rank_val
                        FROM exemplars_fts
                        WHERE exemplars_fts MATCH ?
                        LIMIT 100
                        """,
                        (fts_query,),
                    ).fetchall()
                    if fts_rows:
                        neg_vals = [-float(r["rank_val"]) for r in fts_rows]
                        max_v = max(max(neg_vals), 1e-6)
                        min_v = min(neg_vals)
                        span = max(max_v - min_v, 1e-6)
                        for r in fts_rows:
                            val = -float(r["rank_val"])
                            norm_bm25 = 0.35 + 0.65 * ((val - min_v) / span) if len(fts_rows) > 1 else 1.0
                            fts_scores[int(r["rowid"])] = max(0.0, min(1.0, norm_bm25))
                except sqlite3.OperationalError:
                    fts_scores = {}
                finally:
                    conn.close()

        # 2. Score filtered cached entries in memory (<50ms even with 1,000+ exemplars)
        dom_filter = domain.strip() if domain else None
        lvl_filter = reasoning_level.upper().strip() if reasoning_level else None
        min_score = float(min_outcome_score)
        q_tri = char_trigrams(q_text) if q_text else set()
        q_tok = word_tokens(q_text) if q_text else set()
        now_ts = time.time()

        candidate_count = 0
        scored: List[Dict[str, Any]] = []
        for entry in cache:
            if entry["outcome_score"] < min_score:
                continue
            if dom_filter and entry["domain"] != dom_filter:
                continue
            if lvl_filter and entry["reasoning_level"] != lvl_filter:
                continue
            candidate_count += 1

            row_id = entry["id"]
            jaccard = (
                _jaccard_3gram_precomputed(q_tri, q_tok, entry["doc_trigrams"], entry["doc_tokens"])
                if q_text
                else 0.0
            )
            bm25_norm = fts_scores.get(row_id, 0.0)
            fts_or_jaccard = (0.60 * bm25_norm + 0.40 * jaccard) if bm25_norm > 0.0 else jaccard

            cosine = 0.0
            cand_vec = entry["vector"]
            if q_vec is not None and cand_vec is not None:
                cosine = cosine_similarity_normed(q_vec, cand_vec)

            outcome = entry["outcome_score"]
            age_days = max(0.0, (now_ts - entry["updated_at_ts"]) / 86400.0)
            recency = math.exp(-age_days / 90.0)

            hybrid = (
                0.45 * cosine
                + 0.25 * fts_or_jaccard
                + 0.20 * outcome
                + 0.10 * recency
            )

            scored.append(
                {
                    "id": row_id,
                    "exemplar_uid": entry["exemplar_uid"],
                    "domain": entry["domain"],
                    "reasoning_level": entry["reasoning_level"],
                    "situation": entry["situation"],
                    "gold_response": entry["gold_response"],
                    "anti_pattern": entry["anti_pattern"],
                    "outcome_score": round(outcome, 4),
                    "citations": entry["citations"],
                    "sha256": entry["sha256"],
                    "embedding_status": entry["embedding_status"],
                    "usage_count": entry["usage_count"],
                    "updated_at": entry["updated_at"],
                    "score": round(hybrid, 5),
                    "score_breakdown": {
                        "cosine": round(cosine, 5),
                        "fts_bm25": round(bm25_norm, 5),
                        "trigram_jaccard": round(jaccard, 5),
                        "fts_or_jaccard": round(fts_or_jaccard, 5),
                        "outcome_score": round(outcome, 5),
                        "recency": round(recency, 5),
                    },
                }
            )

        scored.sort(key=lambda item: (item["score"], item["score_breakdown"]["fts_or_jaccard"], item["outcome_score"]), reverse=True)
        top_results = scored[:k]
        duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        return {
            "ok": True,
            "query": q_text,
            "domain": domain,
            "reasoning_level": reasoning_level,
            "top_k": k,
            "embed_source": embed_source,
            "candidate_count": candidate_count,
            "cache_hit": True,
            "duration_ms": duration_ms,
            "results": top_results,
        }

    def backfill_embeddings(self, limit: int = 50) -> Dict[str, Any]:
        """Backfill 768-dim Nomic embeddings for pending_backfill exemplars."""
        t0 = time.perf_counter()
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    """
                    SELECT id, exemplar_uid, domain, situation, gold_response, anti_pattern
                    FROM exemplars
                    WHERE embedding_blob IS NULL OR embedding_status != 'ready'
                    ORDER BY updated_at DESC
                    LIMIT ?
                    """,
                    (int(limit),),
                ).fetchall()
            finally:
                conn.close()

        backfilled = 0
        failed = 0
        embed_source = "lexical_fallback"
        for idx, r in enumerate(rows):
            doc = f"{r['domain']} | {r['situation']}\nGold: {r['gold_response']}\nAnti: {r['anti_pattern']}"
            vec, embed_source = self.embed_text(
                doc,
                task_prefix="search_document: ",
                force_probe=(idx == 0),
            )
            if vec is None:
                failed += len(rows) - idx
                break
            blob, norm = pack_vector_768(vec)
            used_model = self.ollama_embed_model if embed_source == "ollama_nomic_768d" else self.embed_model
            now = utc_now_iso()
            with self._lock:
                conn = self._connect()
                try:
                    conn.execute(
                        """
                        UPDATE exemplars
                        SET embedding_blob = ?, embedding_norm = ?, embedding_model = ?,
                            embedding_status = 'ready', updated_at = ?
                        WHERE id = ?
                        """,
                        (blob, norm, used_model, now, r["id"]),
                    )
                    conn.commit()
                finally:
                    conn.close()
            backfilled += 1

        if backfilled > 0:
            self._invalidate_vector_cache()

        return {
            "ok": True,
            "attempted": len(rows),
            "backfilled": backfilled,
            "pending_remaining": failed,
            "embed_source": embed_source,
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }

    def get_stats(self) -> Dict[str, Any]:
        """Return population and embedding health statistics for Exemplar Cortex."""
        with self._lock:
            conn = self._connect()
            try:
                total = int(conn.execute("SELECT COUNT(*) FROM exemplars").fetchone()[0])
                ready = int(
                    conn.execute(
                        "SELECT COUNT(*) FROM exemplars WHERE embedding_status = 'ready' AND embedding_blob IS NOT NULL"
                    ).fetchone()[0]
                )
                pending = total - ready
                domains = {
                    str(r["domain"]): int(r["cnt"])
                    for r in conn.execute("SELECT domain, COUNT(*) AS cnt FROM exemplars GROUP BY domain").fetchall()
                }
            finally:
                conn.close()

        return {
            "db_path": str(self.db_path),
            "total_exemplars": total,
            "embedded_ready": ready,
            "pending_backfill": pending,
            "embedding_model": self.embed_model,
            "ollama_embed_model": self.ollama_embed_model,
            "embedding_dims": EMBED_DIMS,
            "primary_embed_url": self.embed_primary_url,
            "fallback_embed_url": self.embed_fallback_url,
            "ollama_embed_url": self.ollama_embed_url,
            "vector_cache_warm": self._vector_cache is not None,
            "vector_cache_size": len(self._vector_cache) if self._vector_cache is not None else 0,
            "domains": domains,
        }

    def list_exemplars(self, domain: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """List stored exemplars without raw binary blobs."""
        with self._lock:
            conn = self._connect()
            try:
                if domain:
                    rows = conn.execute(
                        """
                        SELECT id, exemplar_uid, domain, reasoning_level, situation,
                               gold_response, anti_pattern, outcome_score, citations,
                               sha256, embedding_status, usage_count, created_at, updated_at
                        FROM exemplars
                        WHERE domain = ?
                        ORDER BY outcome_score DESC, id ASC
                        LIMIT ?
                        """,
                        (domain.strip(), int(limit)),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        """
                        SELECT id, exemplar_uid, domain, reasoning_level, situation,
                               gold_response, anti_pattern, outcome_score, citations,
                               sha256, embedding_status, usage_count, created_at, updated_at
                        FROM exemplars
                        ORDER BY outcome_score DESC, id ASC
                        LIMIT ?
                        """,
                        (int(limit),),
                    ).fetchall()
            finally:
                conn.close()

        out: List[Dict[str, Any]] = []
        for r in rows:
            try:
                cits = json.loads(r["citations"] or "[]")
            except Exception:
                cits = []
            out.append(
                {
                    "id": int(r["id"]),
                    "exemplar_uid": r["exemplar_uid"],
                    "domain": r["domain"],
                    "reasoning_level": r["reasoning_level"],
                    "situation": r["situation"],
                    "gold_response": r["gold_response"],
                    "anti_pattern": r["anti_pattern"],
                    "outcome_score": float(r["outcome_score"]),
                    "citations": cits,
                    "sha256": r["sha256"],
                    "embedding_status": r["embedding_status"],
                    "usage_count": int(r["usage_count"] or 0),
                    "created_at": r["created_at"],
                    "updated_at": r["updated_at"],
                }
            )
        return out
