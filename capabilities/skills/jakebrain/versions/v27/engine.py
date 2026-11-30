#!/usr/bin/env python3
"""JakeBrain v27: Continuous Self-Learning, RLM Trajectory Mining & Skill Evolution.

Implements layers v27.L01 through v27.L10 using Python 3.9+ standard library only.
Provides deterministic postmortem trace parsing, RIG failure taxonomy tagging,
Bayesian Beta-Binomial heuristic scoring with recency decay, Stage-1 top-K
heuristic injection, repeatable win crystallization (>=3 verified runs, quality
>=0.85), strictly STAGED unified skill diff generation (never auto-mutating live
skills), mike-time-protocol 14d/28d outcome-or-death pruning, deduplicated and
secret-redacted Jake (rig128gb) <-> Owen (rig96gb) Hivemind sync packets,
jake-pai-mcp RLM bridge payload formatting, and dated weekly Kaizen
retrospective compilation.
"""
from __future__ import annotations

import datetime as dt
import difflib
import hashlib
import json
import math
import re
import time
from collections import Counter, defaultdict
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Set, Tuple

VERSION = "v27"
TITLE = "Continuous Self-Learning, RLM Trajectory Mining & Skill Evolution"

# ---------------------------------------------------------------------------
# Canonical Domain Constants
# ---------------------------------------------------------------------------

CANONICAL_FAILURE_MODES: Tuple[str, ...] = (
    "context_rot",
    "reality_gap",
    "ungrounded_claim",
    "unpinned_model",
    "scope_collision",
    "provider_outage_misdiagnosis",
)

FAILURE_MODE_DOCTRINE: Dict[str, str] = {
    "context_rot": "memory-freshness + MEMORY-SYSTEM.md (re-read current page, enforce L1 token cap)",
    "reality_gap": "done-claim-verification (inspect real file/runtime output before assuming state)",
    "ungrounded_claim": "code-and-context.md + silent-zero-false-clean-validation (bind every claim to path/output/sha256)",
    "unpinned_model": "subagent-model-pinning (pin explicit model_pin + fallback chain on every spawn)",
    "scope_collision": "swarm + single-writer lock (assign disjoint write scopes and backup before shared writes)",
    "provider_outage_misdiagnosis": "provider-probe-first (probe provider completion first; map 402/429/5xx/unreachable to DEFERRED)",
    "unclassified": "manual-postmortem-review (insufficient taxonomy signal)",
}

SEVERITY_WEIGHTS: Dict[str, float] = {
    "critical": 1.5,
    "high": 1.25,
    "medium": 1.0,
    "low": 0.75,
}

STOPWORDS: Set[str] = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "by", "can",
    "did", "do", "does", "for", "from", "had", "has", "have", "in", "into",
    "is", "it", "its", "of", "on", "or", "our", "out", "over", "should",
    "that", "the", "their", "them", "then", "there", "these", "they", "this",
    "to", "under", "up", "use", "using", "was", "we", "were", "what", "when",
    "where", "which", "while", "who", "will", "with", "without", "you", "your",
}

BANNED_SLOP_WORDS: Tuple[str, ...] = (
    "unlock",
    "empower",
    "synergy",
    "leverage",
    "disrupt",
    "hustle",
    "utilize",
    "iterate",
    "optimize",
)

SECRET_REDACTION_PATTERNS: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    ("wfx_token", re.compile(r"\bwfx_[A-Za-z0-9_\-]{12,}\b")),
    ("openai_sk", re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}\b")),
    ("github_pat", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{16,}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}\b")),
    ("google_aiza", re.compile(r"\bAIza[0-9A-Za-z_\-]{20,}\b")),
    ("pem_private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----")),
    ("bearer_jwt", re.compile(r"\bBearer\s+[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\b")),
)

REQUIRED_RLM_MCP_TOOLS: Tuple[str, ...] = (
    "rlm_run_start",
    "rlm_analyze",
    "rlm_improve",
    "rlm_refine_record",
)


# ---------------------------------------------------------------------------
# Deterministic Helpers
# ---------------------------------------------------------------------------


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _parse_iso_utc(raw: Optional[str], fallback: Optional[dt.datetime] = None) -> dt.datetime:
    if raw is None or str(raw).strip() == "":
        if fallback is not None:
            return fallback
        return dt.datetime(2026, 11, 19, 12, 0, 0, tzinfo=dt.timezone.utc)
    text = str(raw).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        text = text + "T00:00:00+00:00"
    parsed = dt.datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.astimezone(dt.timezone.utc)


def _iso_utc(ts: dt.datetime) -> str:
    return ts.astimezone(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _stem_token(tok: str) -> str:
    if len(tok) <= 4:
        return tok
    for suffix in ("ings", "ment", "tion", "ing", "ied", "ies", "ed", "es", "ly", "er", "s"):
        if tok.endswith(suffix) and len(tok) - len(suffix) >= 3:
            if suffix == "ies":
                return tok[:-3] + "y"
            if suffix == "ied":
                return tok[:-3] + "y"
            return tok[: -len(suffix)]
    return tok


def _tokenize(text: str) -> Set[str]:
    raw_tokens = re.findall(r"[a-z0-9_]+", text.lower())
    out: Set[str] = set()
    for tok in raw_tokens:
        if len(tok) < 2 or tok in STOPWORDS:
            continue
        out.add(tok)
        stemmed = _stem_token(tok)
        if len(stemmed) >= 2 and stemmed not in STOPWORDS:
            out.add(stemmed)
    return out


def _jaccard(a: Set[str], b: Set[str]) -> float:
    if not a and not b:
        return 0.0
    union = a | b
    if not union:
        return 0.0
    return len(a & b) / float(len(union))


def _redact_secrets(text: str) -> Tuple[str, List[str]]:
    redacted = text
    hits: List[str] = []
    for label, pattern in SECRET_REDACTION_PATTERNS:
        if pattern.search(redacted):
            hits.append(label)
            redacted = pattern.sub(f"[REDACTED:{label}]", redacted)
    return redacted, hits


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "unnamed-skill"


def _check_slop_free(text: str) -> List[str]:
    violations: List[str] = []
    lower = text.lower()
    for w in BANNED_SLOP_WORDS:
        if re.search(rf"\b{re.escape(w)}(?:s|ed|es|ing|d)?\b", lower):
            violations.append(f"banned_word:{w}")
    if "\u2014" in text:
        violations.append("em_dash_found")
    # Basic emoji range check
    if re.search(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", text):
        violations.append("emoji_found")
    return violations


# ---------------------------------------------------------------------------
# L01: postmortem_trace_parser
# ---------------------------------------------------------------------------

_CORRECTION_RE = re.compile(
    r"(?:\b(?:no[,!.]|wrong|actually[, ]|don't|do not|never do|stop doing|instead of|that's not|correction:|you missed|override:)\b)",
    re.IGNORECASE,
)
_TOOL_ERROR_RE = re.compile(
    r"(?:\b(?:error|exception|traceback|econnrefused|timed out|timeout|permissionerror|filenotfounderror|keyerror|valueerror|runtimeerror|command failed|tool_error)\b|exit[_\s]+(?:code|status)\s*[:=]?\s*[1-9]\d*|http\s*(?:status\s*)?[45]\d\d)",
    re.IGNORECASE,
)
_TEST_FAILURE_RE = re.compile(
    r"(?:\b(?:assertionerror|test_failure|tests?\s+failed|fail:\s*test_|failed\s+\(\d+\)|pytest.*failed)\b|\b[1-9]\d*\s+failed\b)",
    re.IGNORECASE,
)
_LATENCY_MS_RE = re.compile(r"(?:duration_ms|latency_ms|elapsed_ms|latency|took)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(ms|s|sec|seconds)?\b", re.IGNORECASE)
_ISO_TS_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?)\b")
_HTTP_STATUS_RE = re.compile(r"\b(?:http\s*(?:status\s*)?|status_code\s*[:=]\s*)([45]\d\d)\b", re.IGNORECASE)
_EXIT_CODE_RE = re.compile(r"\bexit[_\s]+(?:code|status)\s*[:=]?\s*(-?\d+)\b", re.IGNORECASE)


def postmortem_trace_parser(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    raw_log = payload.get("raw_log")
    entries = payload.get("entries")
    if raw_log is None and entries is None:
        raise ValueError("payload must include 'raw_log' (str) or 'entries' (list)")
    if raw_log is not None and not isinstance(raw_log, str):
        raise ValueError("raw_log must be a string")
    if entries is not None and not isinstance(entries, list):
        raise ValueError("entries must be a list")

    latency_threshold_ms = float(payload.get("latency_threshold_ms", 5000.0))
    if latency_threshold_ms <= 0:
        raise ValueError("latency_threshold_ms must be > 0")

    session_id = str(payload.get("session_id") or "session-unknown").strip() or "session-unknown"

    normalized_records: List[Tuple[int, Dict[str, Any], str]] = []
    if raw_log is not None:
        for idx, line in enumerate(raw_log.splitlines(), start=1):
            stripped = line.strip()
            if not stripped:
                continue
            parsed_obj: Dict[str, Any] = {}
            if stripped.startswith("{") and stripped.endswith("}"):
                try:
                    loaded = json.loads(stripped)
                    if isinstance(loaded, dict):
                        parsed_obj = loaded
                except json.JSONDecodeError:
                    parsed_obj = {}
            normalized_records.append((idx, parsed_obj, stripped))

    if entries is not None:
        base_idx = len(normalized_records)
        for offset, item in enumerate(entries, start=1):
            if isinstance(item, dict):
                raw_text = str(
                    item.get("message")
                    or item.get("text")
                    or item.get("summary")
                    or item.get("error")
                    or _canonical_json(item)
                )
                normalized_records.append((base_idx + offset, item, raw_text))
            elif isinstance(item, str) and item.strip():
                normalized_records.append((base_idx + offset, {}, item.strip()))

    if not normalized_records:
        raise ValueError("no non-empty log lines or entries supplied")

    events: List[Dict[str, Any]] = []
    counts: Counter[str] = Counter()

    for source_idx, obj, raw_text in normalized_records:
        role = str(obj.get("role", "")).lower()
        explicit_type = str(obj.get("event_type") or obj.get("type") or "").lower()
        status = str(obj.get("status", "")).lower()

        ts = obj.get("timestamp")
        if not ts:
            m_ts = _ISO_TS_RE.search(raw_text)
            ts = m_ts.group(1) if m_ts else "2026-11-19T00:00:00Z"

        # Extract numeric telemetry
        duration_ms: Optional[float] = None
        for key in ("duration_ms", "latency_ms", "elapsed_ms"):
            if key in obj and obj[key] is not None:
                try:
                    duration_ms = float(obj[key])
                    break
                except (TypeError, ValueError):
                    pass
        if duration_ms is None:
            m_lat = _LATENCY_MS_RE.search(raw_text)
            if m_lat:
                val = float(m_lat.group(1))
                unit = (m_lat.group(2) or "ms").lower()
                duration_ms = val * 1000.0 if unit in ("s", "sec", "seconds") else val

        http_status: Optional[int] = None
        if isinstance(obj.get("http_status"), int):
            http_status = obj["http_status"]
        else:
            m_http = _HTTP_STATUS_RE.search(raw_text)
            if m_http:
                http_status = int(m_http.group(1))

        exit_code: Optional[int] = None
        if isinstance(obj.get("exit_code"), int):
            exit_code = obj["exit_code"]
        else:
            m_exit = _EXIT_CODE_RE.search(raw_text)
            if m_exit:
                exit_code = int(m_exit.group(1))

        matched_types: List[Tuple[str, str]] = []

        # 1. User correction
        stripped_ts_text = _ISO_TS_RE.sub("", raw_text, count=1).lstrip(" []-:")
        is_user_line = (
            role == "user"
            or raw_text.lower().startswith(("user:", "[user]", "mike:"))
            or stripped_ts_text.lower().startswith(("user:", "[user]", "mike:"))
        )
        if (
            explicit_type == "user_correction"
            or obj.get("is_correction") is True
            or (is_user_line and _CORRECTION_RE.search(raw_text))
            or raw_text.lower().startswith("correction:")
            or stripped_ts_text.lower().startswith("correction:")
        ):
            matched_types.append(("user_correction", "high"))

        # 2. Test failure
        test_failed_struct = (
            explicit_type == "test_failure"
            or str(obj.get("test_status", "")).lower() in ("fail", "failed", "error")
            or (
                isinstance(obj.get("tests_failed"), int)
                and obj["tests_failed"] > 0
            )
            or (
                isinstance(obj.get("passed"), int)
                and isinstance(obj.get("total"), int)
                and obj["passed"] < obj["total"]
            )
        )
        if test_failed_struct or _TEST_FAILURE_RE.search(raw_text):
            matched_types.append(("test_failure", "high"))

        # 3. Tool error
        tool_error_struct = (
            explicit_type == "tool_error"
            or status in ("error", "failed", "timeout")
            or (exit_code is not None and exit_code != 0)
            or (http_status is not None and http_status >= 400)
        )
        if (tool_error_struct or _TOOL_ERROR_RE.search(raw_text)) and not is_user_line:
            sev = "critical" if (http_status in (402, 500, 502, 503, 504) or "traceback" in raw_text.lower()) else "high"
            matched_types.append(("tool_error", sev))

        # 4. Latency spike
        if explicit_type == "latency_spike" or (duration_ms is not None and duration_ms > latency_threshold_ms):
            sev = "high" if (duration_ms or 0.0) >= latency_threshold_ms * 2.0 else "medium"
            matched_types.append(("latency_spike", sev))

        for etype, sev in matched_types:
            counts[etype] += 1
            excerpt = raw_text[:280]
            meta: Dict[str, Any] = {}
            if duration_ms is not None:
                meta["duration_ms"] = round(duration_ms, 3)
            if http_status is not None:
                meta["http_status"] = http_status
            if exit_code is not None:
                meta["exit_code"] = exit_code
            if obj.get("tool"):
                meta["tool"] = str(obj["tool"])
            if obj.get("worker"):
                meta["worker"] = str(obj["worker"])
            if obj.get("model"):
                meta["model"] = str(obj["model"])

            ev_seed = f"{session_id}|{source_idx}|{etype}|{excerpt}"
            events.append(
                {
                    "event_id": f"ev-{_sha256_text(ev_seed)[:12]}",
                    "event_type": etype,
                    "severity": str(obj.get("severity") or sev).lower(),
                    "timestamp": str(ts),
                    "source_index": source_idx,
                    "summary": str(obj.get("summary") or excerpt),
                    "raw_excerpt": excerpt,
                    "metadata": meta,
                }
            )

    full_counts = {
        "user_correction": counts.get("user_correction", 0),
        "tool_error": counts.get("tool_error", 0),
        "test_failure": counts.get("test_failure", 0),
        "latency_spike": counts.get("latency_spike", 0),
    }

    trace_digest = _sha256_text(
        _canonical_json(
            {
                "session_id": session_id,
                "lines": len(normalized_records),
                "event_ids": [e["event_id"] for e in events],
            }
        )
    )

    result = {
        "session_id": session_id,
        "total_records_scanned": len(normalized_records),
        "latency_threshold_ms": latency_threshold_ms,
        "events_extracted": len(events),
        "event_counts_by_type": full_counts,
        "events": events,
        "trace_sha256": trace_digest,
    }
    invariants = [
        "non_empty_input_validated",
        "latency_threshold_positive",
        "events_normalized_schema",
        "trace_digest_sha256",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L02: root_cause_taxonomy_tagger
# ---------------------------------------------------------------------------

_TAXONOMY_PATTERNS: Dict[str, List[Tuple[re.Pattern[str], float, str]]] = {
    "provider_outage_misdiagnosis": [
        (re.compile(r"\b(?:http\s*(?:status\s*)?(?:402|429|500|502|503|504)|payment required|rate limit|bad gateway|service unavailable|gateway timeout)\b", re.I), 3.0, "http_outage_code"),
        (re.compile(r"\b(?:provider\s+(?:outage|down|unreachable|error)|classifier\s+(?:down|unreachable)|jev\s+(?:down|unreachable|402|503)|econnrefused|upstream\s+timeout)\b", re.I), 2.8, "provider_unreachable_signal"),
        (re.compile(r"\b(?:fake\s+gate\s+verdict|misdiagnos|probe\s+provider|deferred)\b", re.I), 1.8, "provider_probe_signal"),
    ],
    "context_rot": [
        (re.compile(r"\b(?:context\s+rot|stale\s+(?:memory|l1|snapshot|doc|context)|compaction\s+drift|forgot\s+(?:rule|constraint|standing)|outdated\s+(?:page|memory|rule)|token\s+bloat|missed\s+standing\s+rule)\b", re.I), 2.6, "context_rot_signal"),
        (re.compile(r"\b(?:older\s+instruction|superseded\s+rule|stale\s+cache\s+of\s+memory|already\s+told\s+you)\b", re.I), 2.0, "memory_drift_signal"),
    ],
    "reality_gap": [
        (re.compile(r"\b(?:filenotfounderror|no such file|module\s+not\s+found|import\s+error|schema\s+mismatch|interface\s+mismatch|keyerror|attributeerror|assumed\s+(?:file|state|exists)|does\s+not\s+exist|reality\s+gap|wrong\s+path|stale\s+build)\b", re.I), 2.4, "reality_gap_signal"),
        (re.compile(r"\b(?:actual\s+output\s+differ|expected\s+.+\s+got\s+|assertionerror)\b", re.I), 1.6, "observed_vs_assumed_signal"),
    ],
    "ungrounded_claim": [
        (re.compile(r"\b(?:ungrounded|without\s+(?:evidence|receipt|output|verification)|claimed\s+done|reported\s+fixed|silent[\-\s]zero|population_inspected\s*==\s*0|false\s+clean|self[\-\s]certif|fabricated\s+(?:number|metric)|no\s+proof\s+packet)\b", re.I), 2.8, "ungrounded_claim_signal"),
        (re.compile(r"\b(?:said\s+it\s+passed|never\s+ran\s+the\s+test|didn't\s+verify)\b", re.I), 2.2, "unverified_done_signal"),
    ],
    "unpinned_model": [
        (re.compile(r"\b(?:unpinned\s+model|missing\s+model_pin|no\s+model_pin|prompt[\-\s]level\s+model|model\s+downgrade|fallback\s+chain\s+missing|wrong\s+model\s+spawned|default\s+model\s+used)\b", re.I), 3.0, "unpinned_model_signal"),
    ],
    "scope_collision": [
        (re.compile(r"\b(?:scope\s+collision|overlapping\s+write\s+scope|clobbered|concurrent\s+edit|write\s+conflict|merge\s+conflict|race\s+condition|missing\s+single[\-\s]writer|touched\s+outside\s+write_scope|overwrite\s+conflict)\b", re.I), 2.9, "scope_collision_signal"),
    ],
}


def root_cause_taxonomy_tagger(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    events = payload.get("events")
    if not isinstance(events, list):
        raise ValueError("payload must contain 'events' as a list")

    tagged_events: List[Dict[str, Any]] = []
    histogram: Counter[str] = Counter()
    unclassified_ids: List[str] = []

    for idx, ev in enumerate(events):
        if not isinstance(ev, dict):
            raise ValueError(f"event at index {idx} must be a dict")
        ev_id = str(ev.get("event_id") or f"ev-idx-{idx + 1}")
        text_parts = [
            str(ev.get("summary") or ""),
            str(ev.get("raw_excerpt") or ""),
            str(ev.get("message") or ""),
            str(ev.get("event_type") or ""),
        ]
        meta = ev.get("metadata") if isinstance(ev.get("metadata"), dict) else {}
        combined = " ".join(p for p in text_parts if p).strip()

        scores: Dict[str, float] = {}
        matched_signals: Dict[str, List[str]] = defaultdict(list)

        # Metadata boost for HTTP outage codes
        http_status = meta.get("http_status")
        if isinstance(http_status, int) and http_status in (402, 429, 500, 502, 503, 504):
            scores["provider_outage_misdiagnosis"] = scores.get("provider_outage_misdiagnosis", 0.0) + 3.5
            matched_signals["provider_outage_misdiagnosis"].append(f"metadata_http_{http_status}")

        for mode, rules in _TAXONOMY_PATTERNS.items():
            for regex, weight, sig_name in rules:
                if regex.search(combined):
                    scores[mode] = scores.get(mode, 0.0) + weight
                    matched_signals[mode].append(sig_name)

        if not scores:
            primary_mode = "unclassified"
            secondary_modes: List[str] = []
            confidence = 0.0
            signals: List[str] = []
            unclassified_ids.append(ev_id)
        else:
            # Provider outage diagnostic priority (provider-probe-first)
            ranked = sorted(
                scores.items(),
                key=lambda kv: (
                    1 if kv[0] == "provider_outage_misdiagnosis" and kv[1] >= 2.8 else 0,
                    kv[1],
                    kv[0],
                ),
                reverse=True,
            )
            primary_mode, top_score = ranked[0]
            secondary_modes = [m for m, sc in ranked[1:] if sc >= 1.5]
            total_score = sum(scores.values())
            confidence = round(min(0.99, (top_score / max(total_score, 1.0)) * (1.0 - math.exp(-top_score / 2.2))), 4)
            signals = matched_signals[primary_mode]

        histogram[primary_mode] += 1
        tagged_events.append(
            {
                "event_id": ev_id,
                "event_type": str(ev.get("event_type") or "unknown"),
                "severity": str(ev.get("severity") or "medium").lower(),
                "primary_mode": primary_mode,
                "secondary_modes": secondary_modes,
                "confidence": confidence,
                "matched_signals": signals,
                "doctrine_remedy": FAILURE_MODE_DOCTRINE[primary_mode],
                "summary": str(ev.get("summary") or combined[:200]),
            }
        )

    canonical_hist = {mode: histogram.get(mode, 0) for mode in CANONICAL_FAILURE_MODES}
    canonical_hist["unclassified"] = histogram.get("unclassified", 0)

    non_unclassified = [(m, c) for m, c in canonical_hist.items() if m != "unclassified" and c > 0]
    if non_unclassified:
        dominant = sorted(non_unclassified, key=lambda kv: (-kv[1], kv[0]))[0][0]
    else:
        dominant = "none" if not tagged_events else "unclassified"

    result = {
        "total_events_tagged": len(tagged_events),
        "dominant_root_cause": dominant,
        "mode_histogram": canonical_hist,
        "unclassified_count": len(unclassified_ids),
        "unclassified_event_ids": unclassified_ids,
        "tagged_events": tagged_events,
    }
    invariants = [
        "only_canonical_taxonomy_or_unclassified",
        "provider_outage_priority_checked",
        "every_event_tagged",
        "histogram_sum_matches_events",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L03: bayesian_heuristic_scorer
# ---------------------------------------------------------------------------


def _score_single_heuristic(
    item: Dict[str, Any],
    ref_dt: dt.datetime,
    half_life_days: float,
    min_decay_floor: float,
) -> Dict[str, Any]:
    hid = str(item.get("id") or "").strip()
    rule_text = str(item.get("rule") or item.get("text") or "").strip()
    if not hid or not rule_text:
        raise ValueError("each heuristic requires non-empty 'id' and 'rule' (or 'text')")

    successes = item.get("successes", item.get("wins", 0))
    failures = item.get("failures", item.get("losses", 0))
    if not isinstance(successes, (int, float)) or isinstance(successes, bool) or successes < 0:
        raise ValueError(f"heuristic {hid}: successes must be >= 0")
    if not isinstance(failures, (int, float)) or isinstance(failures, bool) or failures < 0:
        raise ValueError(f"heuristic {hid}: failures must be >= 0")

    prior_alpha = float(item.get("prior_alpha", 1.0))
    prior_beta = float(item.get("prior_beta", 1.0))
    if prior_alpha <= 0 or prior_beta <= 0:
        raise ValueError(f"heuristic {hid}: prior_alpha and prior_beta must be > 0")

    alpha_post = prior_alpha + float(successes)
    beta_post = prior_beta + float(failures)
    total_post = alpha_post + beta_post

    posterior_mean = alpha_post / total_post
    posterior_var = (alpha_post * beta_post) / ((total_post ** 2) * (total_post + 1.0))
    posterior_std = math.sqrt(max(0.0, posterior_var))
    conservative_lcb = max(0.0, posterior_mean - 1.645 * posterior_std)

    last_verified_raw = item.get("last_verified_at") or item.get("updated_at")
    verified_dt = _parse_iso_utc(last_verified_raw, fallback=ref_dt)
    age_days = max(0.0, (ref_dt - verified_dt).total_seconds() / 86400.0)

    raw_decay = math.exp(-math.log(2.0) * age_days / half_life_days)
    recency_decay = max(min_decay_floor, min(1.0, raw_decay))

    effective_confidence = min(1.0, max(0.0, posterior_mean * recency_decay))
    if effective_confidence >= 0.75:
        band = "HIGH"
    elif effective_confidence >= 0.45:
        band = "MEDIUM"
    elif effective_confidence >= 0.25:
        band = "LOW"
    else:
        band = "STALE_OR_WEAK"

    severity = str(item.get("severity") or "medium").lower()
    if severity not in SEVERITY_WEIGHTS:
        severity = "medium"

    tags = item.get("tags") if isinstance(item.get("tags"), list) else []
    clean_tags = [str(t).strip().lower() for t in tags if str(t).strip()]

    return {
        "id": hid,
        "rule": rule_text,
        "domain": str(item.get("domain") or "general"),
        "root_cause_mode": str(item.get("root_cause_mode") or "unclassified"),
        "severity": severity,
        "tags": clean_tags,
        "successes": int(successes),
        "failures": int(failures),
        "observations": int(successes) + int(failures),
        "alpha_post": round(alpha_post, 4),
        "beta_post": round(beta_post, 4),
        "posterior_mean": round(posterior_mean, 6),
        "posterior_std": round(posterior_std, 6),
        "conservative_lcb": round(conservative_lcb, 6),
        "last_verified_at": _iso_utc(verified_dt),
        "age_days": round(age_days, 3),
        "recency_decay": round(recency_decay, 6),
        "effective_confidence": round(effective_confidence, 6),
        "confidence_band": band,
    }


def bayesian_heuristic_scorer(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    heuristics = payload.get("heuristics")
    if not isinstance(heuristics, list) or len(heuristics) == 0:
        raise ValueError("payload must contain non-empty 'heuristics' list")

    half_life_days = float(payload.get("half_life_days", 30.0))
    if half_life_days <= 0:
        raise ValueError("half_life_days must be > 0")

    min_decay_floor = float(payload.get("min_decay_floor", 0.15))
    if not (0.0 <= min_decay_floor <= 1.0):
        raise ValueError("min_decay_floor must be in [0.0, 1.0]")

    ref_dt = _parse_iso_utc(payload.get("reference_time"))

    scored: List[Dict[str, Any]] = []
    for item in heuristics:
        if not isinstance(item, dict):
            raise ValueError("each entry in 'heuristics' must be a dict")
        scored.append(_score_single_heuristic(item, ref_dt, half_life_days, min_decay_floor))

    scored.sort(key=lambda r: (-r["effective_confidence"], -r["conservative_lcb"], r["id"]))
    band_counts = Counter(r["confidence_band"] for r in scored)
    mean_eff = round(sum(r["effective_confidence"] for r in scored) / float(len(scored)), 6)

    result = {
        "reference_time": _iso_utc(ref_dt),
        "half_life_days": half_life_days,
        "min_decay_floor": min_decay_floor,
        "total_scored": len(scored),
        "mean_effective_confidence": mean_eff,
        "band_counts": {
            "HIGH": band_counts.get("HIGH", 0),
            "MEDIUM": band_counts.get("MEDIUM", 0),
            "LOW": band_counts.get("LOW", 0),
            "STALE_OR_WEAK": band_counts.get("STALE_OR_WEAK", 0),
        },
        "scored_heuristics": scored,
    }
    invariants = [
        "posterior_bounded_unit_interval",
        "recency_decay_bounded",
        "effective_confidence_monotonic_in_age",
        "priors_and_counts_valid",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L04: stage1_heuristic_injector
# ---------------------------------------------------------------------------


def stage1_heuristic_injector(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    task_query = str(payload.get("task_query") or "").strip()
    if not task_query:
        raise ValueError("payload requires non-empty 'task_query'")

    top_k = int(payload.get("top_k", 5))
    if top_k <= 0:
        raise ValueError("top_k must be >= 1")

    min_score = float(payload.get("min_score", 0.05))
    if min_score < 0:
        raise ValueError("min_score must be >= 0")

    raw_list = payload.get("scored_heuristics")
    if raw_list is None:
        raw_list = payload.get("heuristics")
    if not isinstance(raw_list, list) or len(raw_list) == 0:
        raise ValueError("payload requires non-empty 'scored_heuristics' or 'heuristics' list")

    severity_weights = dict(SEVERITY_WEIGHTS)
    if isinstance(payload.get("severity_weights"), dict):
        for k, v in payload["severity_weights"].items():
            severity_weights[str(k).lower()] = float(v)

    task_tags_raw = payload.get("task_tags") if isinstance(payload.get("task_tags"), list) else []
    task_tags = {str(t).strip().lower() for t in task_tags_raw if str(t).strip()}

    query_tokens = _tokenize(task_query + " " + " ".join(sorted(task_tags)))
    if not query_tokens:
        raise ValueError("task_query yielded zero indexable tokens")

    ref_dt = _parse_iso_utc(payload.get("reference_time"))
    ranked_candidates: List[Dict[str, Any]] = []

    for entry in raw_list:
        if not isinstance(entry, dict):
            raise ValueError("each heuristic entry must be a dict")
        if "effective_confidence" not in entry:
            entry = _score_single_heuristic(entry, ref_dt, 30.0, 0.15)

        hid = str(entry["id"])
        rule_text = str(entry.get("rule") or entry.get("text") or "")
        h_tags = {str(t).strip().lower() for t in (entry.get("tags") or []) if str(t).strip()}
        h_mode = str(entry.get("root_cause_mode") or "").strip().lower()
        h_domain = str(entry.get("domain") or "").strip().lower()

        doc_text = " ".join([rule_text, h_domain, h_mode, " ".join(sorted(h_tags))])
        doc_tokens = _tokenize(doc_text)

        shared = query_tokens & doc_tokens
        query_coverage = len(shared) / float(len(query_tokens))
        jaccard_sim = _jaccard(query_tokens, doc_tokens)
        base_overlap = 0.65 * query_coverage + 0.35 * jaccard_sim

        tag_hits = task_tags & (h_tags | ({h_mode} if h_mode else set()))
        tag_bonus = 0.15 if tag_hits else 0.0
        lexical_score = min(1.0, base_overlap + tag_bonus) if (shared or tag_hits) else 0.0

        confidence = float(entry.get("effective_confidence", entry.get("posterior_mean", 0.5)))
        severity = str(entry.get("severity") or "medium").lower()
        sev_weight = severity_weights.get(severity, 1.0)

        rank_score = round(lexical_score * confidence * sev_weight, 6)
        if rank_score >= min_score:
            ranked_candidates.append(
                {
                    "id": hid,
                    "rule": rule_text,
                    "severity": severity,
                    "severity_weight": sev_weight,
                    "effective_confidence": round(confidence, 6),
                    "lexical_overlap": round(lexical_score, 6),
                    "matched_tokens": sorted(shared),
                    "matched_tags": sorted(tag_hits),
                    "rank_score": rank_score,
                }
            )

    ranked_candidates.sort(key=lambda r: (-r["rank_score"], -r["effective_confidence"], r["id"]))
    selected = ranked_candidates[:top_k]

    block_lines = [f"[STAGE-1 HEURISTICS | query={task_query[:80]} | selected={len(selected)}]"]
    for idx, item in enumerate(selected, start=1):
        block_lines.append(
            f"{idx}. ({item['id']} | sev={item['severity']} | conf={item['effective_confidence']:.2f} | score={item['rank_score']:.3f}) {item['rule']}"
        )
    injection_block = "\n".join(block_lines)

    result = {
        "task_query": task_query,
        "top_k": top_k,
        "min_score": min_score,
        "candidates_evaluated": len(raw_list),
        "candidates_above_threshold": len(ranked_candidates),
        "selected_count": len(selected),
        "selected_heuristics": selected,
        "injection_block": injection_block,
    }
    invariants = [
        "top_k_bound_enforced",
        "sorted_descending_deterministic",
        "zero_overlap_excluded_when_min_score_positive",
        "injection_block_bounded",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L05: win_pattern_crystallizer
# ---------------------------------------------------------------------------


def _normalize_step(step: str) -> str:
    return re.sub(r"\s+", " ", step.strip().lower())


def win_pattern_crystallizer(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    episodes = payload.get("episodes")
    if not isinstance(episodes, list) or len(episodes) == 0:
        raise ValueError("payload must contain non-empty 'episodes' list")

    min_verified_runs = int(payload.get("min_verified_runs", 3))
    min_quality = float(payload.get("min_quality", 0.85))
    if min_verified_runs < 3:
        raise ValueError("min_verified_runs cannot be lowered below doctrine floor 3")
    if not (0.85 <= min_quality <= 1.0):
        raise ValueError("min_quality must be in [0.85, 1.0] per doctrine floor")

    grouped: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    canonical_steps_map: Dict[str, List[str]] = {}
    pattern_meta_map: Dict[str, Dict[str, str]] = {}

    for idx, ep in enumerate(episodes):
        if not isinstance(ep, dict):
            raise ValueError(f"episode at index {idx} must be a dict")
        ep_id = str(ep.get("episode_id") or f"ep-{idx + 1}")
        steps_raw = ep.get("steps") or ep.get("workflow_steps")
        if not isinstance(steps_raw, list) or len(steps_raw) < 2:
            raise ValueError(f"episode {ep_id} must include multi-step 'steps' list (len >= 2)")
        clean_steps = [str(s).strip() for s in steps_raw if str(s).strip()]
        if len(clean_steps) < 2:
            raise ValueError(f"episode {ep_id} has fewer than 2 non-empty steps")

        norm_tuple = tuple(_normalize_step(s) for s in clean_steps)
        pattern_key = str(ep.get("pattern_key") or "").strip()
        sig = pattern_key if pattern_key else " -> ".join(norm_tuple)

        quality = float(ep.get("quality_score", 0.0))
        if not (0.0 <= quality <= 1.0):
            raise ValueError(f"episode {ep_id}: quality_score must be in [0.0, 1.0]")

        grouped[sig].append(
            {
                "episode_id": ep_id,
                "verified": ep.get("verified") is True,
                "quality_score": quality,
                "receipt_sha256": str(ep.get("receipt_sha256") or ""),
                "timestamp": str(ep.get("timestamp") or ""),
            }
        )
        if sig not in canonical_steps_map:
            canonical_steps_map[sig] = clean_steps
            pattern_meta_map[sig] = {
                "domain": str(ep.get("domain") or "engineering"),
                "proposed_skill_name": str(ep.get("proposed_skill_name") or _slugify(sig[:48])),
                "target_skill_path": str(
                    ep.get("target_skill_path")
                    or f"skills/user/{_slugify(sig[:40])}/SKILL.md"
                ),
            }

    skill_candidates: List[Dict[str, Any]] = []
    rejected_patterns: List[Dict[str, Any]] = []

    for sig in sorted(grouped.keys()):
        runs = grouped[sig]
        verified_runs = [r for r in runs if r["verified"]]
        qualifying = [r for r in verified_runs if r["quality_score"] >= min_quality]
        unverified_count = len(runs) - len(verified_runs)

        reasons: List[str] = []
        if unverified_count > 0 and len(verified_runs) < min_verified_runs:
            reasons.append("unverified_runs_excluded")
        if len(qualifying) < min_verified_runs:
            reasons.append(f"insufficient_verified_qualifying_runs:{len(qualifying)}<{min_verified_runs}")

        mean_qual_verified = (
            sum(r["quality_score"] for r in verified_runs) / float(len(verified_runs))
            if verified_runs
            else 0.0
        )
        if verified_runs and mean_qual_verified < min_quality:
            reasons.append(f"mean_verified_quality_below_floor:{mean_qual_verified:.3f}<{min_quality}")

        if len(qualifying) >= min_verified_runs:
            mean_qual = sum(r["quality_score"] for r in qualifying) / float(len(qualifying))
            min_obs = min(r["quality_score"] for r in qualifying)
            cand_id = f"cand-{_sha256_text(sig)[:12]}"
            meta = pattern_meta_map[sig]
            skill_candidates.append(
                {
                    "candidate_id": cand_id,
                    "pattern_signature": sig,
                    "proposed_skill_name": meta["proposed_skill_name"],
                    "target_skill_path": meta["target_skill_path"],
                    "domain": meta["domain"],
                    "canonical_steps": canonical_steps_map[sig],
                    "verified_run_count": len(qualifying),
                    "total_run_count": len(runs),
                    "unverified_excluded_count": unverified_count,
                    "mean_quality": round(mean_qual, 4),
                    "min_observed_quality": round(min_obs, 4),
                    "supporting_episode_ids": [r["episode_id"] for r in qualifying],
                    "crystallization_status": "ELIGIBLE_FOR_STAGING",
                }
            )
        else:
            rejected_patterns.append(
                {
                    "pattern_signature": sig,
                    "total_run_count": len(runs),
                    "verified_run_count": len(verified_runs),
                    "qualifying_run_count": len(qualifying),
                    "reasons": reasons or ["did_not_meet_threshold"],
                }
            )

    skill_candidates.sort(key=lambda c: (-c["verified_run_count"], -c["mean_quality"], c["candidate_id"]))

    result = {
        "episodes_scanned": len(episodes),
        "distinct_patterns_found": len(grouped),
        "min_verified_runs": min_verified_runs,
        "min_quality": min_quality,
        "crystallized_count": len(skill_candidates),
        "rejected_count": len(rejected_patterns),
        "skill_candidates": skill_candidates,
        "rejected_patterns": rejected_patterns,
    }
    invariants = [
        "min_runs_threshold_enforced",
        "min_quality_threshold_enforced",
        "unverified_episodes_never_crystallized",
        "candidate_ids_deterministic",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L06: staged_skill_diff_generator
# ---------------------------------------------------------------------------


def staged_skill_diff_generator(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    candidates = payload.get("skill_candidates")
    if candidates is None:
        candidates = payload.get("proposals")
    if not isinstance(candidates, list) or len(candidates) == 0:
        raise ValueError("payload must contain non-empty 'skill_candidates' or 'proposals' list")

    requested_auto_apply = bool(payload.get("auto_apply", False))
    requested_status = str(payload.get("requested_status") or "STAGED").upper()

    staged_diffs: List[Dict[str, Any]] = []
    safety_overrides = 0

    for idx, cand in enumerate(candidates):
        if not isinstance(cand, dict):
            raise ValueError(f"proposal at index {idx} must be a dict")

        target_path = str(cand.get("target_skill_path") or f"skills/user/staged-skill-{idx + 1}/SKILL.md").strip()
        skill_name = str(cand.get("proposed_skill_name") or cand.get("name") or _slugify(target_path))
        current_content = cand.get("current_content")
        proposed_content = cand.get("proposed_content")

        if current_content is None:
            current_content = f"# {skill_name}\n\n## Procedure\n- Baseline workflow (pending crystallized steps).\n"
        else:
            current_content = str(current_content)

        if proposed_content is None:
            steps = cand.get("canonical_steps") or cand.get("steps") or []
            if not isinstance(steps, list) or not steps:
                raise ValueError(f"proposal {skill_name} requires 'proposed_content' or non-empty 'canonical_steps'")
            ep_ids = ", ".join(str(x) for x in (cand.get("supporting_episode_ids") or []))
            mean_q = cand.get("mean_quality", 0.90)
            runs = cand.get("verified_run_count", 3)
            step_lines = "\n".join(f"{i}. {s}" for i, s in enumerate(steps, start=1))
            proposed_content = (
                f"# {skill_name}\n\n"
                f"## Procedure\n"
                f"{step_lines}\n\n"
                f"## Provenance\n"
                f"- Verified runs: {runs} (mean quality: {mean_q})\n"
                f"- Episodes: {ep_ids or 'unspecified'}\n"
                f"- Promotion status: STAGED (requires Gate-D exact-diff approval)\n"
            )
        else:
            proposed_content = str(proposed_content)

        if current_content == proposed_content:
            raise ValueError(f"proposal {skill_name} produces an empty no-op diff")

        curr_lines = current_content.splitlines(keepends=True)
        prop_lines = proposed_content.splitlines(keepends=True)
        diff_lines = list(
            difflib.unified_diff(
                curr_lines,
                prop_lines,
                fromfile=f"a/{target_path}",
                tofile=f"b/{target_path}",
                n=3,
            )
        )
        unified_diff_text = "".join(diff_lines)
        lines_added = sum(1 for ln in diff_lines if ln.startswith("+") and not ln.startswith("+++"))
        lines_removed = sum(1 for ln in diff_lines if ln.startswith("-") and not ln.startswith("---"))

        cand_auto = bool(cand.get("auto_apply", False))
        cand_req_status = str(cand.get("requested_status") or requested_status).upper()
        override_triggered = requested_auto_apply or cand_auto or (cand_req_status != "STAGED")
        if override_triggered:
            safety_overrides += 1

        base_sha = _sha256_text(current_content)
        prop_sha = _sha256_text(proposed_content)
        diff_sha = _sha256_text(unified_diff_text)

        staged_diffs.append(
            {
                "proposal_id": f"diff-{diff_sha[:12]}",
                "candidate_id": str(cand.get("candidate_id") or f"cand-{idx + 1}"),
                "skill_name": skill_name,
                "target_skill_path": target_path,
                "status": "STAGED",
                "live_skill_mutated": False,
                "gate_d_required": True,
                "promotion_gate": "JEV_PLUS_MIKE_EXACT_DIFF_APPROVAL",
                "safety_override_triggered": override_triggered,
                "base_sha256": base_sha,
                "proposed_sha256": prop_sha,
                "diff_sha256": diff_sha,
                "lines_added": lines_added,
                "lines_removed": lines_removed,
                "unified_diff": unified_diff_text,
            }
        )

    result = {
        "total_proposals": len(staged_diffs),
        "all_status_staged": all(d["status"] == "STAGED" for d in staged_diffs),
        "live_skill_mutated": False,
        "safety_overrides_enforced": safety_overrides,
        "staged_diffs": staged_diffs,
    }
    invariants = [
        "all_proposals_strictly_staged",
        "live_skill_mutated_always_false",
        "gate_d_required_always_true",
        "unified_diff_non_empty_and_hashed",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L07: outcome_or_death_pruner
# ---------------------------------------------------------------------------


def outcome_or_death_pruner(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    items = payload.get("items")
    if not isinstance(items, list) or len(items) == 0:
        raise ValueError("payload must contain non-empty 'items' list")

    pause_days = int(payload.get("pause_days", 14))
    prune_days = int(payload.get("prune_days", 28))
    if pause_days != 14 or prune_days != 28:
        raise ValueError("mike-time-protocol mandates pause_days=14 and prune_days=28")

    ref_dt = _parse_iso_utc(payload.get("reference_time"))

    decisions: List[Dict[str, Any]] = []
    buckets: Dict[str, List[str]] = {
        "KEEP_ACTIVE": [],
        "PAUSE_CANDIDATE": [],
        "PRUNE_CANDIDATE": [],
        "HOLD_PROTECTED_REVIEW": [],
    }

    for idx, item in enumerate(items):
        if not isinstance(item, dict):
            raise ValueError(f"item at index {idx} must be a dict")
        item_id = str(item.get("id") or f"item-{idx + 1}").strip()
        name = str(item.get("name") or item_id).strip()
        item_type = str(item.get("item_type") or "routine").strip()
        protected = bool(item.get("protected_floor", False))

        if "days_since_last_outcome" in item and item["days_since_last_outcome"] is not None:
            days_zero = float(item["days_since_last_outcome"])
            if days_zero < 0:
                raise ValueError(f"item {item_id}: days_since_last_outcome must be >= 0")
            anchor_iso = _iso_utc(ref_dt - dt.timedelta(days=days_zero))
        else:
            last_out = item.get("last_outcome_at")
            created_at = item.get("created_at")
            anchor_raw = last_out if last_out else created_at
            if not anchor_raw:
                raise ValueError(f"item {item_id}: requires 'days_since_last_outcome', 'last_outcome_at', or 'created_at'")
            anchor_dt = _parse_iso_utc(anchor_raw)
            days_zero = max(0.0, (ref_dt - anchor_dt).total_seconds() / 86400.0)
            anchor_iso = _iso_utc(anchor_dt)

        if days_zero >= float(prune_days):
            action = "HOLD_PROTECTED_REVIEW" if protected else "PRUNE_CANDIDATE"
            reason = f"{days_zero:.1f} days zero outcome (>= {prune_days}d 4-week threshold)"
            req_approval = True
        elif days_zero >= float(pause_days):
            action = "PAUSE_CANDIDATE"
            reason = f"{days_zero:.1f} days zero outcome (>= {pause_days}d 2-week threshold)"
            req_approval = True
        else:
            action = "KEEP_ACTIVE"
            reason = f"{days_zero:.1f} days since last verified outcome (< {pause_days}d)"
            req_approval = False

        buckets[action].append(item_id)
        decisions.append(
            {
                "id": item_id,
                "name": name,
                "item_type": item_type,
                "last_outcome_anchor": anchor_iso,
                "days_zero_outcome": round(days_zero, 2),
                "protected_floor": protected,
                "action": action,
                "requires_approval": req_approval,
                "reason": reason,
            }
        )

    decisions.sort(key=lambda d: (-d["days_zero_outcome"], d["id"]))

    result = {
        "reference_time": _iso_utc(ref_dt),
        "policy": "mike-time-protocol (14d pause / 28d prune)",
        "pause_days": pause_days,
        "prune_days": prune_days,
        "auto_deleted": False,
        "total_items_evaluated": len(decisions),
        "counts": {k: len(v) for k, v in buckets.items()},
        "pause_candidates": buckets["PAUSE_CANDIDATE"],
        "prune_candidates": buckets["PRUNE_CANDIDATE"],
        "protected_holds": buckets["HOLD_PROTECTED_REVIEW"],
        "active_items": buckets["KEEP_ACTIVE"],
        "decisions": decisions,
    }
    invariants = [
        "pause_threshold_14d_enforced",
        "prune_threshold_28d_enforced",
        "no_auto_deletion_executed",
        "all_items_classified",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L08: hivemind_lesson_sync
# ---------------------------------------------------------------------------


def _lesson_fingerprint(rule_text: str) -> str:
    tokens = sorted(_tokenize(rule_text))
    return _sha256_text(" ".join(tokens))[:16]


def _prepare_lesson_for_sync(item: Dict[str, Any], host: str) -> Tuple[Dict[str, Any], int]:
    hid = str(item.get("id") or "").strip()
    rule_raw = str(item.get("rule") or item.get("text") or "").strip()
    if not hid or not rule_raw:
        raise ValueError(f"lesson on {host} requires non-empty 'id' and 'rule'")
    clean_rule, hits = _redact_secrets(rule_raw)
    ts = _iso_utc(_parse_iso_utc(item.get("last_verified_at") or item.get("updated_at")))
    return (
        {
            "id": hid,
            "rule": clean_rule,
            "origin_host": str(item.get("origin_host") or host),
            "domain": str(item.get("domain") or "general"),
            "severity": str(item.get("severity") or "medium").lower(),
            "successes": int(item.get("successes", item.get("wins", 0))),
            "failures": int(item.get("failures", item.get("losses", 0))),
            "effective_confidence": float(item.get("effective_confidence", item.get("posterior_mean", 0.5))),
            "last_verified_at": ts,
            "fingerprint": _lesson_fingerprint(clean_rule),
            "tokens": _tokenize(clean_rule),
        },
        len(hits),
    )


def hivemind_lesson_sync(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    jake_raw = payload.get("jake_heuristics")
    owen_raw = payload.get("owen_heuristics")
    if not isinstance(jake_raw, list) or not isinstance(owen_raw, list):
        raise ValueError("payload requires 'jake_heuristics' (list) and 'owen_heuristics' (list)")

    jake_host = str(payload.get("jake_host") or "rig128gb").strip()
    owen_host = str(payload.get("owen_host") or "rig96gb").strip()
    if not jake_host or not owen_host or jake_host == owen_host:
        raise ValueError("jake_host and owen_host must be distinct non-empty hostnames")

    sim_threshold = float(payload.get("similarity_threshold", 0.80))
    if not (0.5 <= sim_threshold <= 1.0):
        raise ValueError("similarity_threshold must be in [0.5, 1.0]")

    sync_ts = _iso_utc(_parse_iso_utc(payload.get("sync_timestamp")))

    redactions_count = 0
    jake_clean: List[Dict[str, Any]] = []
    for item in jake_raw:
        rec, red = _prepare_lesson_for_sync(item, jake_host)
        redactions_count += red
        jake_clean.append(rec)

    owen_clean: List[Dict[str, Any]] = []
    for item in owen_raw:
        rec, red = _prepare_lesson_for_sync(item, owen_host)
        redactions_count += red
        owen_clean.append(rec)

    # Deduplicate within each host first
    def _dedup_host(records: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], int]:
        kept: List[Dict[str, Any]] = []
        dups = 0
        for rec in sorted(records, key=lambda r: (r["id"], r["fingerprint"])):
            matched = None
            for existing in kept:
                if existing["fingerprint"] == rec["fingerprint"] or _jaccard(existing["tokens"], rec["tokens"]) >= sim_threshold:
                    matched = existing
                    break
            if matched is None:
                kept.append(rec)
            else:
                dups += 1
                if (rec["last_verified_at"], rec["successes"]) > (matched["last_verified_at"], matched["successes"]):
                    matched.update(rec)
        return kept, dups

    jake_dedup, jake_internal_dups = _dedup_host(jake_clean)
    owen_dedup, owen_internal_dups = _dedup_host(owen_clean)

    jake_to_owen: List[Dict[str, Any]] = []
    owen_to_jake: List[Dict[str, Any]] = []
    cross_host_dedup = 0
    conflicts_resolved: List[Dict[str, Any]] = []

    matched_owen_indices: Set[int] = set()

    def _strip_tokens(rec: Dict[str, Any]) -> Dict[str, Any]:
        return {k: v for k, v in rec.items() if k != "tokens"}

    for j_rec in jake_dedup:
        match_idx: Optional[int] = None
        match_type = ""
        for oi, o_rec in enumerate(owen_dedup):
            if oi in matched_owen_indices:
                continue
            if j_rec["fingerprint"] == o_rec["fingerprint"]:
                match_idx = oi
                match_type = "exact_fingerprint"
                break
            if _jaccard(j_rec["tokens"], o_rec["tokens"]) >= sim_threshold:
                match_idx = oi
                match_type = "near_duplicate_jaccard"
                break

        if match_idx is None:
            jake_to_owen.append({**_strip_tokens(j_rec), "sync_action": "INSERT"})
        else:
            matched_owen_indices.add(match_idx)
            o_rec = owen_dedup[match_idx]
            cross_host_dedup += 1
            j_key = (j_rec["last_verified_at"], j_rec["successes"] + j_rec["failures"], j_rec["effective_confidence"])
            o_key = (o_rec["last_verified_at"], o_rec["successes"] + o_rec["failures"], o_rec["effective_confidence"])
            if j_key > o_key:
                jake_to_owen.append({**_strip_tokens(j_rec), "sync_action": "UPDATE_NEWER_EVIDENCE"})
                conflicts_resolved.append(
                    {"jake_id": j_rec["id"], "owen_id": o_rec["id"], "match_type": match_type, "winner": jake_host}
                )
            elif o_key > j_key:
                owen_to_jake.append({**_strip_tokens(o_rec), "sync_action": "UPDATE_NEWER_EVIDENCE"})
                conflicts_resolved.append(
                    {"jake_id": j_rec["id"], "owen_id": o_rec["id"], "match_type": match_type, "winner": owen_host}
                )
            else:
                conflicts_resolved.append(
                    {"jake_id": j_rec["id"], "owen_id": o_rec["id"], "match_type": match_type, "winner": "IN_SYNC"}
                )

    for oi, o_rec in enumerate(owen_dedup):
        if oi not in matched_owen_indices:
            owen_to_jake.append({**_strip_tokens(o_rec), "sync_action": "INSERT"})

    j2o_packet = {
        "source_host": jake_host,
        "target_host": owen_host,
        "sync_timestamp": sync_ts,
        "lesson_count": len(jake_to_owen),
        "lessons": jake_to_owen,
    }
    j2o_packet["packet_sha256"] = _sha256_text(_canonical_json(j2o_packet))

    o2j_packet = {
        "source_host": owen_host,
        "target_host": jake_host,
        "sync_timestamp": sync_ts,
        "lesson_count": len(owen_to_jake),
        "lessons": owen_to_jake,
    }
    o2j_packet["packet_sha256"] = _sha256_text(_canonical_json(o2j_packet))

    result = {
        "jake_host": jake_host,
        "owen_host": owen_host,
        "similarity_threshold": sim_threshold,
        "sync_timestamp": sync_ts,
        "input_counts": {"jake": len(jake_raw), "owen": len(owen_raw)},
        "dedup_stats": {
            "jake_internal_duplicates_removed": jake_internal_dups,
            "owen_internal_duplicates_removed": owen_internal_dups,
            "cross_host_duplicates_reconciled": cross_host_dedup,
            "total_duplicates_eliminated": jake_internal_dups + owen_internal_dups + cross_host_dedup,
        },
        "secret_redactions_applied": redactions_count,
        "conflicts_resolved": conflicts_resolved,
        "jake_to_owen_packet": j2o_packet,
        "owen_to_jake_packet": o2j_packet,
    }
    invariants = [
        "bidirectional_packets_deduplicated",
        "hosts_distinct_rig128gb_rig96gb",
        "secret_redaction_before_sync",
        "packet_digests_sha256",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L09: rlm_mcp_bridge_formatter
# ---------------------------------------------------------------------------


def rlm_mcp_bridge_formatter(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    task_desc = str(payload.get("task_description") or payload.get("task") or "").strip()
    if not task_desc:
        raise ValueError("payload requires non-empty 'task_description' (or 'task')")

    agent_id = str(payload.get("agent_id") or "jake-rig128gb").strip()
    ts = _iso_utc(_parse_iso_utc(payload.get("timestamp")))
    run_id = str(payload.get("run_id") or f"rlm-{_sha256_text(agent_id + '|' + task_desc + '|' + ts)[:12]}")

    events = payload.get("events") if isinstance(payload.get("events"), list) else []
    tagged_events = payload.get("tagged_events") if isinstance(payload.get("tagged_events"), list) else []
    mode_histogram = payload.get("mode_histogram") if isinstance(payload.get("mode_histogram"), dict) else {}
    dominant_rc = str(payload.get("dominant_root_cause") or "none")
    skill_candidates = payload.get("skill_candidates") if isinstance(payload.get("skill_candidates"), list) else []
    staged_diffs = payload.get("staged_diffs") if isinstance(payload.get("staged_diffs"), list) else []
    scored_heuristics = payload.get("scored_heuristics") if isinstance(payload.get("scored_heuristics"), list) else []

    outcome = str(payload.get("outcome") or "success").lower()
    if outcome not in ("success", "partial", "failure"):
        raise ValueError("outcome must be one of 'success', 'partial', 'failure'")

    quality_score = float(payload.get("quality_score", 0.90))
    if not (0.0 <= quality_score <= 1.0):
        raise ValueError("quality_score must be in [0.0, 1.0]")

    context_digest = _sha256_text(_canonical_json({"task": task_desc, "agent": agent_id, "events_n": len(events)}))

    call_start = {
        "server": "jake-pai-mcp",
        "tool": "rlm_run_start",
        "args": {
            "run_id": run_id,
            "agent_id": agent_id,
            "task": task_desc,
            "started_at": ts,
            "context_digest": context_digest,
        },
    }

    call_analyze = {
        "server": "jake-pai-mcp",
        "tool": "rlm_analyze",
        "args": {
            "run_id": run_id,
            "events_count": len(events),
            "tagged_events_count": len(tagged_events),
            "dominant_root_cause": dominant_rc,
            "root_cause_histogram": mode_histogram,
            "trajectory_summary": [
                {
                    "event_id": str(te.get("event_id") or ""),
                    "primary_mode": str(te.get("primary_mode") or "unclassified"),
                    "severity": str(te.get("severity") or "medium"),
                }
                for te in tagged_events[:25]
            ],
        },
    }

    improvement_candidates = [
        {
            "candidate_id": str(c.get("candidate_id") or ""),
            "skill_name": str(c.get("proposed_skill_name") or c.get("skill_name") or ""),
            "verified_run_count": int(c.get("verified_run_count", 0)),
            "mean_quality": float(c.get("mean_quality", 0.0)),
        }
        for c in skill_candidates
    ]
    staged_diff_refs = [
        {
            "proposal_id": str(d.get("proposal_id") or ""),
            "target_skill_path": str(d.get("target_skill_path") or ""),
            "diff_sha256": str(d.get("diff_sha256") or ""),
            "status": "STAGED",
        }
        for d in staged_diffs
    ]

    call_improve = {
        "server": "jake-pai-mcp",
        "tool": "rlm_improve",
        "args": {
            "run_id": run_id,
            "improvement_candidates": improvement_candidates,
            "staged_diffs": staged_diff_refs,
            "gate_d_status": "STAGED",
            "auto_apply": False,
        },
    }

    refine_args_core = {
        "run_id": run_id,
        "outcome": outcome,
        "quality_score": round(quality_score, 4),
        "heuristics_updated_ids": [str(h.get("id") or "") for h in scored_heuristics if h.get("id")],
        "staged_proposals_count": len(staged_diff_refs),
        "recorded_at": ts,
    }
    refine_args_core["payload_sha256"] = _sha256_text(_canonical_json(refine_args_core))

    call_refine = {
        "server": "jake-pai-mcp",
        "tool": "rlm_refine_record",
        "args": refine_args_core,
    }

    mcp_calls = [call_start, call_analyze, call_improve, call_refine]
    # Strict JSON round-trip check
    serialized = _canonical_json(mcp_calls)
    bundle_sha256 = _sha256_text(serialized)

    result = {
        "run_id": run_id,
        "mcp_server": "jake-pai-mcp",
        "dry_run_formatted_only": True,
        "tools_formatted": [c["tool"] for c in mcp_calls],
        "mcp_calls": mcp_calls,
        "calls_by_tool": {c["tool"]: c for c in mcp_calls},
        "bundle_sha256": bundle_sha256,
    }
    invariants = [
        "all_four_rlm_tools_formatted",
        "json_serializable_strict",
        "auto_apply_false_in_improve",
        "bundle_digest_sha256",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# L10: kaizen_retro_compiler
# ---------------------------------------------------------------------------


def kaizen_retro_compiler(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    week_ending = str(payload.get("week_ending") or "2026-11-19").strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", week_ending):
        raise ValueError("week_ending must be an absolute ISO date YYYY-MM-DD")

    skill_candidates = payload.get("skill_candidates") if isinstance(payload.get("skill_candidates"), list) else []
    staged_diffs = payload.get("staged_diffs") if isinstance(payload.get("staged_diffs"), list) else []
    tagged_events = payload.get("tagged_events") if isinstance(payload.get("tagged_events"), list) else []
    mode_histogram = payload.get("mode_histogram") if isinstance(payload.get("mode_histogram"), dict) else {}
    pruner_report = payload.get("pruner_report") if isinstance(payload.get("pruner_report"), dict) else {}
    sync_summary = payload.get("sync_summary") if isinstance(payload.get("sync_summary"), dict) else {}
    rlm_bundle = payload.get("rlm_bundle") if isinstance(payload.get("rlm_bundle"), dict) else {}
    prior_metrics = payload.get("prior_week_metrics") if isinstance(payload.get("prior_week_metrics"), dict) else {}

    # Top wins from crystallized patterns or explicit wins
    top_wins: List[Dict[str, Any]] = []
    for c in sorted(skill_candidates, key=lambda x: (-int(x.get("verified_run_count", 0)), -float(x.get("mean_quality", 0.0)), str(x.get("candidate_id", "")))):
        top_wins.append(
            {
                "id": str(c.get("candidate_id") or ""),
                "name": str(c.get("proposed_skill_name") or c.get("pattern_signature", "")[:60]),
                "verified_runs": int(c.get("verified_run_count", 0)),
                "mean_quality": round(float(c.get("mean_quality", 0.0)), 4),
            }
        )

    # Top Graveyard dead-ends from recurring root-cause modes + 28d prune candidates
    graveyard: List[Dict[str, Any]] = []
    for mode, count in sorted(mode_histogram.items(), key=lambda kv: (-int(kv[1]), kv[0])):
        if mode == "unclassified" or int(count) <= 0:
            continue
        graveyard.append(
            {
                "source": "failure_taxonomy",
                "dead_end": mode,
                "occurrences": int(count),
                "remedy": FAILURE_MODE_DOCTRINE.get(mode, "review postmortem"),
            }
        )

    pruner_decisions = pruner_report.get("decisions") if isinstance(pruner_report.get("decisions"), list) else []
    for dec in pruner_decisions:
        if dec.get("action") == "PRUNE_CANDIDATE":
            graveyard.append(
                {
                    "source": "outcome_or_death_28d",
                    "dead_end": f"{dec.get('id')} ({dec.get('name')})",
                    "occurrences": 1,
                    "days_zero_outcome": dec.get("days_zero_outcome"),
                    "remedy": "Retire after Mike approval (28+ days zero outcome)",
                }
            )

    # Staged skill candidates summary
    auto_mutated_count = sum(1 for d in staged_diffs if d.get("live_skill_mutated") is True or d.get("status") != "STAGED")
    staged_summary = [
        {
            "proposal_id": str(d.get("proposal_id") or ""),
            "skill_name": str(d.get("skill_name") or ""),
            "target_skill_path": str(d.get("target_skill_path") or ""),
            "status": str(d.get("status") or "STAGED"),
            "diff_sha256": str(d.get("diff_sha256") or ""),
            "lines_added": int(d.get("lines_added", 0)),
            "lines_removed": int(d.get("lines_removed", 0)),
        }
        for d in staged_diffs
    ]

    # Velocity metrics
    total_wins = len(top_wins)
    total_failures = len(tagged_events)
    denom = max(1, total_wins + total_failures)
    failure_rate_current = round(total_failures / float(denom), 4)
    prior_failure_rate = float(prior_metrics.get("failure_rate", failure_rate_current))
    failure_rate_delta = round(failure_rate_current - prior_failure_rate, 4)

    mean_win_quality = (
        round(sum(w["mean_quality"] for w in top_wins) / float(total_wins), 4)
        if total_wins > 0
        else 0.0
    )
    prior_quality = float(prior_metrics.get("mean_quality", mean_win_quality))
    mean_quality_delta = round(mean_win_quality - prior_quality, 4)

    total_pruned_evaluated = int(pruner_report.get("total_items_evaluated", 0))
    active_count = len(pruner_report.get("active_items", [])) if isinstance(pruner_report.get("active_items"), list) else 0
    hygiene_ratio = round(active_count / float(total_pruned_evaluated), 4) if total_pruned_evaluated > 0 else 1.0

    # Composite velocity score in [0.0, 100.0]
    raw_velocity = (
        40.0 * mean_win_quality
        + 25.0 * (1.0 - failure_rate_current)
        + 20.0 * hygiene_ratio
        + 15.0 * min(1.0, len(staged_summary) / 2.0)
        - 15.0 * max(0.0, failure_rate_delta)
        + 10.0 * max(0.0, -failure_rate_delta)
    )
    velocity_score = round(max(0.0, min(100.0, raw_velocity)), 2)

    if failure_rate_delta < -0.03 or mean_quality_delta > 0.02 or velocity_score >= 70.0:
        velocity_trend = "ACCELERATING"
    elif failure_rate_delta > 0.05 or velocity_score < 45.0:
        velocity_trend = "REGRESSING"
    else:
        velocity_trend = "STEADY"

    velocity_metrics = {
        "verified_wins_count": total_wins,
        "failures_mined_count": total_failures,
        "staged_skill_proposals_count": len(staged_summary),
        "auto_mutated_skills_count": auto_mutated_count,
        "mean_win_quality": mean_win_quality,
        "mean_quality_delta": mean_quality_delta,
        "failure_rate_current": failure_rate_current,
        "failure_rate_delta": failure_rate_delta,
        "prune_hygiene_ratio": hygiene_ratio,
        "velocity_score": velocity_score,
        "velocity_trend": velocity_trend,
    }

    # Build clean, slop-free Markdown retrospective
    md_lines = [
        f"# Weekly Kaizen Retrospective ({week_ending})",
        "",
        "## Summary Metrics",
        f"- Velocity score: {velocity_score}/100 ({velocity_trend})",
        f"- Verified win patterns crystallized: {total_wins} (mean quality: {mean_win_quality:.2f})",
        f"- Failures mined: {total_failures} (failure rate delta vs prior week: {failure_rate_delta:+.2f})",
        f"- Staged skill upgrades awaiting Gate-D approval: {len(staged_summary)} (auto-mutated: {auto_mutated_count})",
        "",
        "## Top Wins",
    ]
    if top_wins:
        for w in top_wins[:5]:
            md_lines.append(
                f"- `{w['id']}` {w['name']}: {w['verified_runs']} verified runs, mean quality {w['mean_quality']:.2f}"
            )
    else:
        md_lines.append("- None crystallized this week.")

    md_lines.extend(["", "## Top Graveyard Dead-Ends"])
    if graveyard:
        for g in graveyard[:5]:
            md_lines.append(
                f"- [{g['source']}] {g['dead_end']} (count={g['occurrences']}): {g['remedy']}"
            )
    else:
        md_lines.append("- No recurring dead-ends logged this week.")

    md_lines.extend(["", "## Staged Skill Candidates (Gate-D Held)"])
    if staged_summary:
        for s in staged_summary:
            md_lines.append(
                f"- `{s['proposal_id']}` `{s['target_skill_path']}` [status={s['status']}, +{s['lines_added']}/-{s['lines_removed']}, sha={s['diff_sha256'][:12]}]"
            )
    else:
        md_lines.append("- No staged skill diffs pending.")

    j2o_n = sync_summary.get("jake_to_owen_packet", {}).get("lesson_count", 0)
    o2j_n = sync_summary.get("owen_to_jake_packet", {}).get("lesson_count", 0)
    rlm_sha = str(rlm_bundle.get("bundle_sha256") or "none")[:12]
    md_lines.extend(
        [
            "",
            "## Hivemind Sync & RLM Bridge",
            f"- Jake -> Owen lessons queued: {j2o_n} | Owen -> Jake lessons queued: {o2j_n}",
            f"- RLM MCP bridge bundle digest: `{rlm_sha}` (formatted dry-run)",
        ]
    )

    markdown_report = "\n".join(md_lines)
    slop_violations = _check_slop_free(markdown_report)
    if slop_violations:
        raise ValueError(f"compiled retrospective failed anti-slop guard: {slop_violations}")
    if auto_mutated_count != 0:
        raise ValueError("auto-mutated skill detected; live skills must never auto-mutate")

    retro_core = {
        "week_ending": week_ending,
        "top_wins": top_wins,
        "top_graveyard_dead_ends": graveyard,
        "staged_skill_candidates": staged_summary,
        "improvement_velocity": velocity_metrics,
        "markdown_report": markdown_report,
    }
    retro_sha256 = _sha256_text(_canonical_json(retro_core))

    result = {
        **retro_core,
        "slop_violations": slop_violations,
        "retro_sha256": retro_sha256,
    }
    invariants = [
        "absolute_date_present",
        "zero_auto_mutated_skills",
        "velocity_metrics_finite_and_bounded",
        "markdown_slop_free",
        "retro_digest_sha256",
    ]
    return result, invariants


# ---------------------------------------------------------------------------
# Uniform Engine Contract & Pipeline Runner
# ---------------------------------------------------------------------------

LAYER_SPECS: List[Dict[str, Any]] = [
    {
        "id": "v27.L01",
        "layer_num": 1,
        "name": "postmortem_trace_parser",
        "summary": "Extracts structured events (user corrections, tool errors, test failures, latency spikes) from raw session logs/transcripts.",
        "handler": postmortem_trace_parser,
    },
    {
        "id": "v27.L02",
        "layer_num": 2,
        "name": "root_cause_taxonomy_tagger",
        "summary": "Maps failures to RIG coding-agent failure modes (context rot, reality gap, ungrounded claim, unpinned model, scope collision, provider outage misdiagnosis).",
        "handler": root_cause_taxonomy_tagger,
    },
    {
        "id": "v27.L03",
        "layer_num": 3,
        "name": "bayesian_heuristic_scorer",
        "summary": "Computes Bayesian Beta-Binomial confidence score and recency decay for rules in learned-heuristics.json.",
        "handler": bayesian_heuristic_scorer,
    },
    {
        "id": "v27.L04",
        "layer_num": 4,
        "name": "stage1_heuristic_injector",
        "summary": "Ranks and selects top-K relevant heuristics for a given task query using token overlap + confidence score + severity weight.",
        "handler": stage1_heuristic_injector,
    },
    {
        "id": "v27.L05",
        "layer_num": 5,
        "name": "win_pattern_crystallizer",
        "summary": "Scans episodic traces to detect repeatable multi-step wins (>=3 verified runs with quality >=0.85) eligible for procedural skill extraction.",
        "handler": win_pattern_crystallizer,
    },
    {
        "id": "v27.L06",
        "layer_num": 6,
        "name": "staged_skill_diff_generator",
        "summary": "Generates unified diff proposals for procedural upgrades strictly marked status: 'STAGED' (Gate-D / promotion gate required; never auto-mutates live skills).",
        "handler": staged_skill_diff_generator,
    },
    {
        "id": "v27.L07",
        "layer_num": 7,
        "name": "outcome_or_death_pruner",
        "summary": "Enforces mike-time-protocol (14 days zero outcome -> PAUSE_CANDIDATE, 28 days zero outcome -> PRUNE_CANDIDATE).",
        "handler": outcome_or_death_pruner,
    },
    {
        "id": "v27.L08",
        "layer_num": 8,
        "name": "hivemind_lesson_sync",
        "summary": "Prepares deduplicated cross-agent heuristic sync packets between Jake (rig128gb) and Owen (rig96gb).",
        "handler": hivemind_lesson_sync,
    },
    {
        "id": "v27.L09",
        "layer_num": 9,
        "name": "rlm_mcp_bridge_formatter",
        "summary": "Formats run trajectories and improvement candidates cleanly for jake-pai-mcp rlm_run_start/rlm_analyze/rlm_improve/rlm_refine_record.",
        "handler": rlm_mcp_bridge_formatter,
    },
    {
        "id": "v27.L10",
        "layer_num": 10,
        "name": "kaizen_retro_compiler",
        "summary": "Compiles a dated weekly Kaizen retrospective with top wins, top Graveyard dead-ends, staged skill candidates, and improvement velocity metrics.",
        "handler": kaizen_retro_compiler,
    },
]

_LAYER_BY_NUM: Dict[int, Dict[str, Any]] = {spec["layer_num"]: spec for spec in LAYER_SPECS}


def run_layer(layer_num: int, payload: dict, state: Any = None) -> Dict[str, Any]:
    """Execute a single v27 layer (1..10) under the uniform JakeBrain engine contract."""
    t0 = time.perf_counter()
    if not isinstance(layer_num, int) or isinstance(layer_num, bool) or layer_num not in _LAYER_BY_NUM:
        return {
            "ok": False,
            "version": VERSION,
            "layer": f"{VERSION}.L{int(layer_num):02d}" if isinstance(layer_num, int) and not isinstance(layer_num, bool) else f"{VERSION}.L??",
            "name": "unknown",
            "result": {"error": f"invalid layer_num: {layer_num!r}; expected integer 1..10"},
            "invariants_checked": [],
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }

    spec = _LAYER_BY_NUM[layer_num]
    if not isinstance(payload, dict):
        return {
            "ok": False,
            "version": VERSION,
            "layer": spec["id"],
            "name": spec["name"],
            "result": {"error": f"payload must be a dict, got {type(payload).__name__}"},
            "invariants_checked": [],
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }

    try:
        handler: Callable[[Dict[str, Any], Any], Tuple[Dict[str, Any], List[str]]] = spec["handler"]
        result, invariants = handler(payload, state)
        return {
            "ok": True,
            "version": VERSION,
            "layer": spec["id"],
            "name": spec["name"],
            "result": result,
            "invariants_checked": invariants,
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }
    except Exception as exc:
        return {
            "ok": False,
            "version": VERSION,
            "layer": spec["id"],
            "name": spec["name"],
            "result": {"error": str(exc)},
            "invariants_checked": [],
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }


def _default_pipeline_context() -> Dict[str, Any]:
    ref_time = "2026-11-19T12:00:00Z"
    raw_log = "\n".join(
        [
            "2026-11-18T10:01:00Z [tool:jev] HTTP 503 Service Unavailable from hosted Jev classifier; provider unreachable",
            "2026-11-18T10:02:10Z user: No, stop treating HTTP 503 as a code defect; probe the provider first and return DEFERRED.",
            "2026-11-18T10:05:44Z [tool:bash] pytest versions/v27/test_v27.py FAILED: 1 failed (AssertionError: FileNotFoundError missing manifest)",
            "2026-11-18T10:09:12Z [tool:spawn] worker launched with unpinned model and missing model_pin fallback chain; duration_ms=9240",
            "2026-11-18T10:15:00Z [tool:swarm] scope collision detected: overlapping write scope clobbered shared manifest.json",
        ]
    )
    heuristics = [
        {
            "id": "h-probe-first",
            "rule": "Probe model and Jev provider with a real completion before diagnosing any gate or routine failure; map HTTP 402/503 to DEFERRED.",
            "domain": "governance",
            "root_cause_mode": "provider_outage_misdiagnosis",
            "severity": "critical",
            "tags": ["jev", "provider", "outage", "503", "deferred"],
            "successes": 18,
            "failures": 1,
            "last_verified_at": "2026-11-18T12:00:00Z",
        },
        {
            "id": "h-pin-models",
            "rule": "Pin explicit model_pin and fallback chain on every subagent spawn; prompt-level model notes are ignored.",
            "domain": "orchestration",
            "root_cause_mode": "unpinned_model",
            "severity": "high",
            "tags": ["swarm", "subagent", "model_pin", "fallback"],
            "successes": 14,
            "failures": 2,
            "last_verified_at": "2026-11-16T12:00:00Z",
        },
        {
            "id": "h-disjoint-scopes",
            "rule": "Assign strictly disjoint write scopes before launching parallel swarm workers to prevent scope collisions.",
            "domain": "orchestration",
            "root_cause_mode": "scope_collision",
            "severity": "high",
            "tags": ["swarm", "write_scope", "collision"],
            "successes": 11,
            "failures": 1,
            "last_verified_at": "2026-11-10T12:00:00Z",
        },
        {
            "id": "h-stale-rule",
            "rule": "Legacy browser scroll workaround for deprecated v12 dashboard layout.",
            "domain": "ui",
            "root_cause_mode": "reality_gap",
            "severity": "low",
            "tags": ["legacy", "scroll"],
            "successes": 2,
            "failures": 5,
            "last_verified_at": "2026-07-01T12:00:00Z",
        },
    ]
    episodes = [
        {
            "episode_id": "ep-001",
            "pattern_key": "probe_provider_then_defer",
            "proposed_skill_name": "provider-probe-defer-flow",
            "target_skill_path": "skills/user/provider-probe-first/SKILL.md",
            "domain": "governance",
            "steps": [
                "Inspect HTTP status and transport error from provider call",
                "Run lightweight provider completion probe before touching code",
                "Emit DEFERRED receipt with timestamp when provider is degraded",
            ],
            "verified": True,
            "quality_score": 0.94,
            "receipt_sha256": _sha256_text("ep-001"),
        },
        {
            "episode_id": "ep-002",
            "pattern_key": "probe_provider_then_defer",
            "proposed_skill_name": "provider-probe-defer-flow",
            "target_skill_path": "skills/user/provider-probe-first/SKILL.md",
            "domain": "governance",
            "steps": [
                "Inspect HTTP status and transport error from provider call",
                "Run lightweight provider completion probe before touching code",
                "Emit DEFERRED receipt with timestamp when provider is degraded",
            ],
            "verified": True,
            "quality_score": 0.91,
            "receipt_sha256": _sha256_text("ep-002"),
        },
        {
            "episode_id": "ep-003",
            "pattern_key": "probe_provider_then_defer",
            "proposed_skill_name": "provider-probe-defer-flow",
            "target_skill_path": "skills/user/provider-probe-first/SKILL.md",
            "domain": "governance",
            "steps": [
                "Inspect HTTP status and transport error from provider call",
                "Run lightweight provider completion probe before touching code",
                "Emit DEFERRED receipt with timestamp when provider is degraded",
            ],
            "verified": True,
            "quality_score": 0.89,
            "receipt_sha256": _sha256_text("ep-003"),
        },
        {
            "episode_id": "ep-004",
            "pattern_key": "unverified_draft_shortcut",
            "steps": ["Draft response quickly", "Skip verification check"],
            "verified": False,
            "quality_score": 0.95,
        },
    ]
    pruner_items = [
        {
            "id": "routine-morning-brief",
            "name": "Morning Brief Compiler",
            "item_type": "routine",
            "last_outcome_at": "2026-11-18T07:00:00Z",
        },
        {
            "id": "routine-midweek-digest",
            "name": "Midweek Digest Bot",
            "item_type": "routine",
            "last_outcome_at": "2026-11-01T12:00:00Z",
        },
        {
            "id": "skill-legacy-scraper",
            "name": "Legacy Directory Scraper",
            "item_type": "skill",
            "last_outcome_at": "2026-10-10T12:00:00Z",
        },
    ]
    owen_heuristics = [
        {
            "id": "owen-h-probe-dup",
            "rule": "Probe model and Jev provider with a real completion before diagnosing any gate or routine failure; map HTTP 402/503 to DEFERRED.",
            "domain": "governance",
            "severity": "critical",
            "successes": 6,
            "failures": 0,
            "last_verified_at": "2026-11-15T12:00:00Z",
        },
        {
            "id": "owen-h-local-queue",
            "rule": "Keep rig96gb background jobs inside the 21:00-06:00 MT window so daytime responsiveness stays clean.",
            "domain": "fleet",
            "severity": "high",
            "successes": 12,
            "failures": 0,
            "last_verified_at": "2026-11-18T18:00:00Z",
        },
    ]
    return {
        "reference_time": ref_time,
        "week_ending": "2026-11-19",
        "session_id": "sess-v27-pipeline",
        "raw_log": raw_log,
        "heuristics": heuristics,
        "task_query": "Diagnose HTTP 503 Jev provider failure during parallel swarm spawn",
        "task_tags": ["jev", "swarm", "503"],
        "top_k": 3,
        "episodes": episodes,
        "pruner_items": pruner_items,
        "owen_heuristics": owen_heuristics,
        "prior_week_metrics": {"failure_rate": 0.85, "mean_quality": 0.87},
    }


def _default_pipeline_payloads(state: Any = None) -> Dict[int, Dict[str, Any]]:
    """Standalone per-layer fixture payloads for `ladder_runner.py --version v27 --layer N`."""
    ctx = _default_pipeline_context()
    l1 = run_layer(1, {"session_id": ctx["session_id"], "raw_log": ctx["raw_log"]}, state=state)["result"]
    l2 = run_layer(2, {"events": l1["events"]}, state=state)["result"]
    l3 = run_layer(3, {"heuristics": ctx["heuristics"], "reference_time": ctx["reference_time"]}, state=state)["result"]
    l5 = run_layer(5, {"episodes": ctx["episodes"]}, state=state)["result"]
    l6 = run_layer(6, {"skill_candidates": l5["skill_candidates"]}, state=state)["result"]
    l7 = run_layer(7, {"items": ctx["pruner_items"], "reference_time": ctx["reference_time"]}, state=state)["result"]
    l8 = run_layer(
        8,
        {
            "jake_heuristics": l3["scored_heuristics"],
            "owen_heuristics": ctx["owen_heuristics"],
            "sync_timestamp": ctx["reference_time"],
        },
        state=state,
    )["result"]
    l9_payload = {
        "task_description": ctx["task_query"],
        "agent_id": "jake-rig128gb",
        "timestamp": ctx["reference_time"],
        "events": l1["events"],
        "tagged_events": l2["tagged_events"],
        "mode_histogram": l2["mode_histogram"],
        "dominant_root_cause": l2["dominant_root_cause"],
        "scored_heuristics": l3["scored_heuristics"],
        "skill_candidates": l5["skill_candidates"],
        "staged_diffs": l6["staged_diffs"],
        "outcome": "success",
        "quality_score": 0.91,
    }
    l9 = run_layer(9, l9_payload, state=state)["result"]
    return {
        1: {"session_id": ctx["session_id"], "raw_log": ctx["raw_log"]},
        2: {"events": l1["events"]},
        3: {"heuristics": ctx["heuristics"], "reference_time": ctx["reference_time"]},
        4: {
            "task_query": ctx["task_query"],
            "task_tags": ctx["task_tags"],
            "scored_heuristics": l3["scored_heuristics"],
            "top_k": ctx["top_k"],
        },
        5: {"episodes": ctx["episodes"]},
        6: {"skill_candidates": l5["skill_candidates"]},
        7: {"items": ctx["pruner_items"], "reference_time": ctx["reference_time"]},
        8: {
            "jake_heuristics": l3["scored_heuristics"],
            "owen_heuristics": ctx["owen_heuristics"],
            "sync_timestamp": ctx["reference_time"],
        },
        9: l9_payload,
        10: {
            "week_ending": ctx["week_ending"],
            "skill_candidates": l5["skill_candidates"],
            "staged_diffs": l6["staged_diffs"],
            "tagged_events": l2["tagged_events"],
            "mode_histogram": l2["mode_histogram"],
            "pruner_report": l7,
            "sync_summary": l8,
            "rlm_bundle": l9,
            "prior_week_metrics": ctx["prior_week_metrics"],
        },
    }


def run_all_layers(payload: Optional[Dict[str, Any]] = None, state: Any = None) -> Dict[str, Any]:
    """Run v27.L01 through v27.L10 sequentially, passing context forward through the full self-learning loop."""
    ctx = _default_pipeline_context()
    if isinstance(payload, dict):
        for k, v in payload.items():
            ctx[k] = v

    results: List[Dict[str, Any]] = []

    # L01: Postmortem trace parser
    p1 = ctx.get("l01") if isinstance(ctx.get("l01"), dict) else {
        "session_id": ctx["session_id"],
        "raw_log": ctx.get("raw_log"),
        "entries": ctx.get("entries"),
        "latency_threshold_ms": ctx.get("latency_threshold_ms", 5000.0),
    }
    r1 = run_layer(1, p1, state=state)
    results.append(r1)
    events = r1["result"].get("events", []) if r1["ok"] else []

    # L02: Root-cause taxonomy tagger
    p2 = ctx.get("l02") if isinstance(ctx.get("l02"), dict) else {"events": events}
    r2 = run_layer(2, p2, state=state)
    results.append(r2)
    tagged_events = r2["result"].get("tagged_events", []) if r2["ok"] else []
    mode_hist = r2["result"].get("mode_histogram", {}) if r2["ok"] else {}
    dominant_rc = r2["result"].get("dominant_root_cause", "none") if r2["ok"] else "none"

    # L03: Bayesian heuristic scorer
    p3 = ctx.get("l03") if isinstance(ctx.get("l03"), dict) else {
        "heuristics": ctx["heuristics"],
        "reference_time": ctx["reference_time"],
    }
    r3 = run_layer(3, p3, state=state)
    results.append(r3)
    scored_heuristics = r3["result"].get("scored_heuristics", []) if r3["ok"] else []

    # L04: Stage-1 heuristic injector
    p4 = ctx.get("l04") if isinstance(ctx.get("l04"), dict) else {
        "task_query": ctx["task_query"],
        "task_tags": ctx.get("task_tags", []),
        "scored_heuristics": scored_heuristics,
        "top_k": ctx.get("top_k", 3),
    }
    r4 = run_layer(4, p4, state=state)
    results.append(r4)

    # L05: Win pattern crystallizer
    p5 = ctx.get("l05") if isinstance(ctx.get("l05"), dict) else {"episodes": ctx["episodes"]}
    r5 = run_layer(5, p5, state=state)
    results.append(r5)
    skill_candidates = r5["result"].get("skill_candidates", []) if r5["ok"] else []

    # L06: Staged skill diff generator
    p6 = ctx.get("l06") if isinstance(ctx.get("l06"), dict) else {"skill_candidates": skill_candidates}
    r6 = run_layer(6, p6, state=state)
    results.append(r6)
    staged_diffs = r6["result"].get("staged_diffs", []) if r6["ok"] else []

    # L07: Outcome-or-death pruner
    p7 = ctx.get("l07") if isinstance(ctx.get("l07"), dict) else {
        "items": ctx["pruner_items"],
        "reference_time": ctx["reference_time"],
    }
    r7 = run_layer(7, p7, state=state)
    results.append(r7)
    pruner_report = r7["result"] if r7["ok"] else {}

    # L08: Hivemind lesson sync
    p8 = ctx.get("l08") if isinstance(ctx.get("l08"), dict) else {
        "jake_heuristics": scored_heuristics,
        "owen_heuristics": ctx["owen_heuristics"],
        "sync_timestamp": ctx["reference_time"],
    }
    r8 = run_layer(8, p8, state=state)
    results.append(r8)
    sync_summary = r8["result"] if r8["ok"] else {}

    # L09: RLM MCP bridge formatter
    p9 = ctx.get("l09") if isinstance(ctx.get("l09"), dict) else {
        "task_description": ctx["task_query"],
        "agent_id": "jake-rig128gb",
        "timestamp": ctx["reference_time"],
        "events": events,
        "tagged_events": tagged_events,
        "mode_histogram": mode_hist,
        "dominant_root_cause": dominant_rc,
        "scored_heuristics": scored_heuristics,
        "skill_candidates": skill_candidates,
        "staged_diffs": staged_diffs,
        "outcome": "success",
        "quality_score": 0.91,
    }
    r9 = run_layer(9, p9, state=state)
    results.append(r9)
    rlm_bundle = r9["result"] if r9["ok"] else {}

    # L10: Kaizen retro compiler
    p10 = ctx.get("l10") if isinstance(ctx.get("l10"), dict) else {
        "week_ending": ctx["week_ending"],
        "skill_candidates": skill_candidates,
        "staged_diffs": staged_diffs,
        "tagged_events": tagged_events,
        "mode_histogram": mode_hist,
        "pruner_report": pruner_report,
        "sync_summary": sync_summary,
        "rlm_bundle": rlm_bundle,
        "prior_week_metrics": ctx.get("prior_week_metrics", {}),
    }
    r10 = run_layer(10, p10, state=state)
    results.append(r10)

    layers_passed = sum(1 for r in results if r.get("ok") is True)
    return {
        "ok": layers_passed == 10,
        "version": VERSION,
        "title": TITLE,
        "layers_passed": layers_passed,
        "layers_total": 10,
        "results": results,
    }


def self_test(state: Any = None) -> Dict[str, Any]:
    """Exercise all 10 layers including positive behavior and negative/edge-case invariants."""
    t_start = time.perf_counter()
    checks: List[Dict[str, Any]] = []

    # L01: extracts all 4 event types + rejects empty input
    t0 = time.perf_counter()
    c1_pos = run_layer(
        1,
        {
            "session_id": "st-l01",
            "raw_log": (
                "2026-11-18T10:00:00Z user: No, wrong target directory.\n"
                "2026-11-18T10:00:05Z [tool:bash] HTTP 503 Service Unavailable exit_code=1\n"
                "2026-11-18T10:00:10Z [tool:pytest] 2 failed AssertionError in test_auth\n"
                "2026-11-18T10:00:20Z [tool:fetch] completed duration_ms=7500\n"
            ),
            "latency_threshold_ms": 5000.0,
        },
        state=state,
    )
    c1_neg = run_layer(1, {"raw_log": "   \n  "}, state=state)
    c1_counts = c1_pos["result"].get("event_counts_by_type", {}) if c1_pos["ok"] else {}
    c1_ok = (
        c1_pos["ok"]
        and c1_counts.get("user_correction", 0) >= 1
        and c1_counts.get("tool_error", 0) >= 1
        and c1_counts.get("test_failure", 0) >= 1
        and c1_counts.get("latency_spike", 0) >= 1
        and not c1_neg["ok"]
    )
    checks.append(
        {
            "layer": "v27.L01",
            "name": "postmortem_trace_parser",
            "ok": c1_ok,
            "invariants_checked": c1_pos.get("invariants_checked", []) + ["empty_log_rejected"],
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
            "detail": "Parses user corrections, tool errors, test failures, latency spikes; rejects empty log",
        }
    )

    # L02: tags all 6 RIG failure modes + unclassified transparency
    t0 = time.perf_counter()
    c2_pos = run_layer(
        2,
        {
            "events": [
                {"event_id": "e1", "summary": "Stale memory context rot after compaction drift"},
                {"event_id": "e2", "summary": "FileNotFoundError schema mismatch reality gap"},
                {"event_id": "e3", "summary": "Reported fixed with ungrounded claim and silent-zero false clean"},
                {"event_id": "e4", "summary": "Subagent launched with unpinned model and missing model_pin"},
                {"event_id": "e5", "summary": "Swarm scope collision clobbered shared file"},
                {"event_id": "e6", "summary": "HTTP 503 provider unreachable misdiagnosed as code defect", "metadata": {"http_status": 503}},
                {"event_id": "e7", "summary": "Neutral status note with zero failure keywords"},
            ]
        },
        state=state,
    )
    c2_hist = c2_pos["result"].get("mode_histogram", {}) if c2_pos["ok"] else {}
    c2_ok = (
        c2_pos["ok"]
        and all(c2_hist.get(m, 0) == 1 for m in CANONICAL_FAILURE_MODES)
        and c2_hist.get("unclassified", 0) == 1
    )
    checks.append(
        {
            "layer": "v27.L02",
            "name": "root_cause_taxonomy_tagger",
            "ok": c2_ok,
            "invariants_checked": c2_pos.get("invariants_checked", []) + ["all_6_canonical_modes_verified"],
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
            "detail": "Tags all 6 canonical RIG failure modes with provider-outage priority and honest unclassified fallback",
        }
    )

    # L03: Beta-Binomial math + recency decay monotonicity + negative count rejection
    t0 = time.perf_counter()
    c3_pos = run_layer(
        3,
        {
            "reference_time": "2026-11-19T12:00:00Z",
            "half_life_days": 30.0,
            "heuristics": [
                {"id": "fresh", "rule": "Fresh strong rule", "successes": 9, "failures": 1, "last_verified_at": "2026-11-19T12:00:00Z"},
                {"id": "aged", "rule": "Aged identical rule", "successes": 9, "failures": 1, "last_verified_at": "2026-10-20T12:00:00Z"},
            ],
        },
        state=state,
    )
    c3_neg = run_layer(
        3,
        {"heuristics": [{"id": "bad", "rule": "Negative count", "successes": -1, "failures": 0}]},
        state=state,
    )
    by_id = {h["id"]: h for h in c3_pos["result"].get("scored_heuristics", [])} if c3_pos["ok"] else {}
    c3_ok = (
        c3_pos["ok"]
        and abs(by_id["fresh"]["posterior_mean"] - (10.0 / 12.0)) < 1e-5
        and abs(by_id["aged"]["recency_decay"] - 0.5) < 0.01
        and by_id["fresh"]["effective_confidence"] > by_id["aged"]["effective_confidence"]
        and not c3_neg["ok"]
    )
    checks.append(
        {
            "layer": "v27.L03",
            "name": "bayesian_heuristic_scorer",
            "ok": c3_ok,
            "invariants_checked": c3_pos.get("invariants_checked", []) + ["negative_counts_rejected"],
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
            "detail": "Computes exact Beta-Binomial posterior mean and 30d half-life recency decay; rejects negative counts",
        }
    )

    # L04: Stage-1 top-K ranking favors overlapping + high-confidence + high-severity
    t0 = time.perf_counter()
    c4_pos = run_layer(
        4,
        {
            "task_query": "provider outage HTTP 503 probe first",
            "task_tags": ["provider", "503"],
            "top_k": 2,
            "scored_heuristics": [
                {"id": "h1", "rule": "Probe provider on HTTP 503 outage before code edits", "effective_confidence": 0.90, "severity": "critical", "tags": ["provider", "503"]},
                {"id": "h2", "rule": "Probe provider on HTTP 503 outage before code edits", "effective_confidence": 0.40, "severity": "low", "tags": ["provider"]},
                {"id": "h3", "rule": "Check SQLite WAL lock during backup", "effective_confidence": 0.95, "severity": "critical", "tags": ["sqlite"]},
            ],
        },
        state=state,
    )
    c4_sel = c4_pos["result"].get("selected_heuristics", []) if c4_pos["ok"] else []
    c4_ok = (
        c4_pos["ok"]
        and len(c4_sel) == 2
        and c4_sel[0]["id"] == "h1"
        and all(item["id"] != "h3" for item in c4_sel)
    )
    checks.append(
        {
            "layer": "v27.L04",
            "name": "stage1_heuristic_injector",
            "ok": c4_ok,
            "invariants_checked": c4_pos.get("invariants_checked", []) + ["irrelevant_high_conf_excluded"],
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
            "detail": "Ranks by lexical overlap x confidence x severity weight, respects top_k, excludes zero-overlap rules",
        }
    )

    # L05: Win pattern crystallizer (>=3 verified runs, quality >=0.85)
    t0 = time.perf_counter()
    c5_pos = run_layer(
        5,
        {
            "episodes": [
                {"episode_id": "w1", "pattern_key": "p-win", "steps": ["Read spec", "Write code", "Run verifier"], "verified": True, "quality_score": 0.90},
                {"episode_id": "w2", "pattern_key": "p-win", "steps": ["Read spec", "Write code", "Run verifier"], "verified": True, "quality_score": 0.88},
                {"episode_id": "w3", "pattern_key": "p-win", "steps": ["Read spec", "Write code", "Run verifier"], "verified": True, "quality_score": 0.86},
                {"episode_id": "u1", "pattern_key": "p-unver", "steps": ["Guess output", "Skip check"], "verified": False, "quality_score": 0.99},
                {"episode_id": "u2", "pattern_key": "p-unver", "steps": ["Guess output", "Skip check"], "verified": False, "quality_score": 0.98},
                {"episode_id": "u3", "pattern_key": "p-unver", "steps": ["Guess output", "Skip check"], "verified": False, "quality_score": 0.97},
                {"episode_id": "q1", "pattern_key": "p-lowq", "steps": ["Step A", "Step B"], "verified": True, "quality_score": 0.80},
                {"episode_id": "q2", "pattern_key": "p-lowq", "steps": ["Step A", "Step B"], "verified": True, "quality_score": 0.82},
                {"episode_id": "q3", "pattern_key": "p-lowq", "steps": ["Step A", "Step B"], "verified": True, "quality_score": 0.84},
            ]
        },
        state=state,
    )
    c5_neg = run_layer(5, {"episodes": [{"episode_id": "x", "steps": ["a", "b"], "verified": True, "quality_score": 0.9}], "min_verified_runs": 1}, state=state)
    c5_cands = c5_pos["result"].get("skill_candidates", []) if c5_pos["ok"] else []
    c5_ok = (
        c5_pos["ok"]
        and len(c5_cands) == 1
        and c5_cands[0]["pattern_signature"] == "p-win"
        and c5_pos["result"]["rejected_count"] == 2
        and not c5_neg["ok"]
    )
    checks.append(
        {
            "layer": "v27.L05",
            "name": "win_pattern_crystallizer",
            "ok": c5_ok,
            "invariants_checked": c5_pos.get("invariants_checked", []) + ["floor_lowering_rejected"],
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
            "detail": "Crystallizes >=3 verified runs with quality >=0.85; blocks unverified and low-quality patterns",
        }
    )

    # L06: Staged skill diff generator refuses auto_apply and forces STAGED
    t0 = time.perf_counter()
    c6_pos = run_layer(
        6,
        {
            "auto_apply": True,
            "requested_status": "APPLIED",
            "skill_candidates": c5_cands,
        },
        state=state,
    )
    d0 = c6_pos["result"]["staged_diffs"][0] if c6_pos["ok"] else {}
    c6_ok = (
        c6_pos["ok"]
        and d0.get("status") == "STAGED"
        and d0.get("live_skill_mutated") is False
        and d0.get("safety_override_triggered") is True
        and "@@" in d0.get("unified_diff", "")
        and len(d0.get("diff_sha256", "")) == 64
    )
    checks.append(
        {
            "layer": "v27.L06",
            "name": "staged_skill_diff_generator",
            "ok": c6_ok,
            "invariants_checked": c6_pos.get("invariants_checked", []) + ["auto_apply_request_overridden"],
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
            "detail": "Emits unified diff strictly marked STAGED even when auto_apply=True is requested",
        }
    )

    # L07: Outcome-or-death pruner (14d pause, 28d prune)
    t0 = time.perf_counter()
    c7_pos = run_layer(
        7,
        {
            "reference_time": "2026-11-19T12:00:00Z",
            "items": [
                {"id": "i-active", "name": "Active", "days_since_last_outcome": 13.9},
                {"id": "i-pause", "name": "Pause", "days_since_last_outcome": 14.0},
                {"id": "i-prune", "name": "Prune", "days_since_last_outcome": 28.0},
                {"id": "i-prot", "name": "Protected", "days_since_last_outcome": 45.0, "protected_floor": True},
            ],
        },
        state=state,
    )
    c7_map = {d["id"]: d["action"] for d in c7_pos["result"].get("decisions", [])} if c7_pos["ok"] else {}
    c7_ok = (
        c7_pos["ok"]
        and c7_map.get("i-active") == "KEEP_ACTIVE"
        and c7_map.get("i-pause") == "PAUSE_CANDIDATE"
        and c7_map.get("i-prune") == "PRUNE_CANDIDATE"
        and c7_map.get("i-prot") == "HOLD_PROTECTED_REVIEW"
        and c7_pos["result"].get("auto_deleted") is False
    )
    checks.append(
        {
            "layer": "v27.L07",
            "name": "outcome_or_death_pruner",
            "ok": c7_ok,
            "invariants_checked": c7_pos.get("invariants_checked", []) + ["exact_14d_28d_boundaries"],
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
            "detail": "Classifies <14d KEEP_ACTIVE, >=14d PAUSE_CANDIDATE, >=28d PRUNE_CANDIDATE without auto-delete",
        }
    )

    # L08: Hivemind lesson sync deduplicates and redacts secrets
    t0 = time.perf_counter()
    fake_tok = "sk-" + "1234567890abcdefghijKLMN"
    c8_pos = run_layer(
        8,
        {
            "jake_heuristics": [
                {"id": "j1", "rule": "Pin model_pin on every subagent spawn", "successes": 10, "failures": 0, "last_verified_at": "2026-11-18T12:00:00Z"},
                {"id": "j2", "rule": f"Never leak key {fake_tok} in logs", "successes": 5, "failures": 0, "last_verified_at": "2026-11-18T12:00:00Z"},
            ],
            "owen_heuristics": [
                {"id": "o1", "rule": "Pin model_pin on every subagent spawn", "successes": 4, "failures": 0, "last_verified_at": "2026-11-10T12:00:00Z"},
                {"id": "o2", "rule": "Run heavy batch jobs after 21:00 MT on rig96gb", "successes": 8, "failures": 0, "last_verified_at": "2026-11-18T12:00:00Z"},
            ],
        },
        state=state,
    )
    j2o_text = _canonical_json(c8_pos["result"].get("jake_to_owen_packet", {})) if c8_pos["ok"] else ""
    c8_ok = (
        c8_pos["ok"]
        and c8_pos["result"]["secret_redactions_applied"] >= 1
        and fake_tok not in j2o_text
        and c8_pos["result"]["dedup_stats"]["cross_host_duplicates_reconciled"] == 1
        and c8_pos["result"]["owen_to_jake_packet"]["lesson_count"] == 1
    )
    checks.append(
        {
            "layer": "v27.L08",
            "name": "hivemind_lesson_sync",
            "ok": c8_ok,
            "invariants_checked": c8_pos.get("invariants_checked", []) + ["raw_secret_never_leaves_host"],
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
            "detail": "Deduplicates cross-host lessons between rig128gb and rig96gb and redacts raw secret tokens",
        }
    )

    # L09: RLM MCP bridge formatter produces all 4 tools cleanly
    t0 = time.perf_counter()
    c9_pos = run_layer(
        9,
        {
            "task_description": "Verify v27 self-learning bridge",
            "agent_id": "jake-rig128gb",
            "events": c1_pos["result"]["events"],
            "tagged_events": c2_pos["result"]["tagged_events"],
            "mode_histogram": c2_pos["result"]["mode_histogram"],
            "dominant_root_cause": c2_pos["result"]["dominant_root_cause"],
            "skill_candidates": c5_cands,
            "staged_diffs": c6_pos["result"]["staged_diffs"],
            "outcome": "success",
            "quality_score": 0.92,
        },
        state=state,
    )
    c9_ok = (
        c9_pos["ok"]
        and tuple(c9_pos["result"]["tools_formatted"]) == REQUIRED_RLM_MCP_TOOLS
        and c9_pos["result"]["calls_by_tool"]["rlm_improve"]["args"]["auto_apply"] is False
        and c9_pos["result"]["dry_run_formatted_only"] is True
    )
    checks.append(
        {
            "layer": "v27.L09",
            "name": "rlm_mcp_bridge_formatter",
            "ok": c9_ok,
            "invariants_checked": c9_pos.get("invariants_checked", []) + ["exact_four_mcp_tools"],
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
            "detail": "Formats rlm_run_start, rlm_analyze, rlm_improve (auto_apply=False), and rlm_refine_record",
        }
    )

    # L10: Full end-to-end pipeline + weekly Kaizen retro compiler
    t0 = time.perf_counter()
    full_run = run_all_layers(state=state)
    l10_res = full_run["results"][-1]["result"] if full_run["ok"] else {}
    c10_ok = (
        full_run["ok"]
        and full_run["layers_passed"] == 10
        and l10_res.get("week_ending") == "2026-11-19"
        and l10_res.get("improvement_velocity", {}).get("auto_mutated_skills_count") == 0
        and len(l10_res.get("slop_violations", ["err"])) == 0
        and len(l10_res.get("retro_sha256", "")) == 64
    )
    checks.append(
        {
            "layer": "v27.L10",
            "name": "kaizen_retro_compiler",
            "ok": c10_ok,
            "invariants_checked": full_run["results"][-1].get("invariants_checked", []) + ["full_10_layer_pipeline_green"],
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 3),
            "detail": "Compiles dated slop-free weekly Kaizen retro with wins, Graveyard dead-ends, staged diffs, and velocity",
        }
    )

    passed = sum(1 for c in checks if c["ok"])
    return {
        "ok": passed == len(checks),
        "version": VERSION,
        "passed": passed,
        "total": len(checks),
        "duration_ms": round((time.perf_counter() - t_start) * 1000.0, 3),
        "checks": checks,
    }


if __name__ == "__main__":
    print(json.dumps(self_test(), indent=2))
