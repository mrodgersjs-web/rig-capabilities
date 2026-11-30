"""JakeBrain v23: Adversarial Council & Roast Room Swarm Intelligence (L01..L10).

Python 3.9+ standard library only. Enforces zero-anchoring isolation,
document-backed seats (no doc ID = no seat), unweighted tallies,
render-room.mjs schema validation, and co-founder verdict sealing.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import re
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

VERSION = "v23"
TITLE = "Adversarial Council & Roast Room Swarm Intelligence"

DEFAULT_COUNCIL_DIR = "/Users/rig128gb/.claude/agents"
DEFAULT_ROAST_BRAINS_DIR = "/Users/rig128gb/.aside/u/0/skill-library/roast-room/references/brains"

ROAST_DISPLAY_NAMES: Dict[str, str] = {
    "bezos": "Jeff Bezos (Lens)",
    "buffett": "Warren Buffett (Lens)",
    "garyv": "Gary Vaynerchuk (Lens)",
    "graham": "Paul Graham (Lens)",
    "hormozi": "Alex Hormozi (Lens)",
    "martell": "Dan Martell (Lens)",
    "wickman": "Gino Wickman (Lens)",
}

DOMAIN_PREFERENCES: Dict[str, Tuple[str, ...]] = {
    "strategy": ("munger", "sun-tzu", "taleb", "meadows", "bezos", "buffett", "graham"),
    "architecture": ("torvalds", "karpathy", "sutskever", "ada", "feynman", "rams", "meadows"),
    "offer": ("hormozi", "garyv", "martell", "bezos", "graham", "buffett", "wickman"),
    "risk": ("taleb", "munger", "aurelius", "machiavelli", "buffett", "kahneman", "aristotle"),
    "roast": ("bezos", "buffett", "garyv", "graham", "hormozi", "martell", "wickman"),
    "hybrid": ("munger", "taleb", "feynman", "karpathy", "hormozi", "bezos", "graham", "wickman", "martell"),
}

_UMBRELLA_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(do\s+both|both\s+options?|all\s+of\s+the\s+above|combine\s+[a-d]\s+and\s+[a-d])\b", re.I),
    re.compile(r"\b(hybrid\s+of\s+all|everything\s+at\s+once|keep\s+options\s+open)\b", re.I),
)

_INVENTED_METRIC_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(guaranteed|exact|proven)\s+\d+(?:\.\d+)?\s*%", re.I),
    re.compile(r"\b\d+(?:\.\d+)?%\s+(?:conversion|win\s+rate|probability|roi|lift)\b", re.I),
    re.compile(r"\$\s*\d+(?:,\d{3})*(?:\.\d+)?\s*(?:k|m|b)?\s+(?:guaranteed|certain|projected\s+revenue)\b", re.I),
)

_GROUNDED_METRIC_QUALIFIERS = re.compile(
    r"\b(estimate|estimated|from\s+brief|brief\s+states|measured|baseline|observed|source|target|cap|ceiling|floor)\b",
    re.I,
)

_MENU_HEDGE_RE = re.compile(
    r"\b(either\s+option|option\s+[a-d]\s+or\s+option\s+[a-d]|choose\s+between|up\s+to\s+you|menu\s+of\s+options)\b",
    re.I,
)


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def _sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _tokenize(text: str) -> set[str]:
    stop = {"the", "a", "an", "and", "or", "to", "for", "of", "in", "on", "with", "by", "option", "first"}
    return {t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in stop and len(t) >= 2}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    union = a | b
    if not union:
        return 0.0
    return len(a & b) / len(union)


def _parse_council_doc(md_path: Path) -> Dict[str, Any]:
    text = md_path.read_text(encoding="utf-8")
    doc_hash = _sha256_hex(text)
    slug = md_path.stem.replace("council-", "")
    figure = slug.replace("-", " ").title()
    domain = "Multi-perspective deliberation"
    polarity = ""
    reasoning_method = ""

    fm_match = re.match(r"^---\n(.*?)\n---\n", text, flags=re.DOTALL)
    if fm_match:
        fm = fm_match.group(1)
        m_fig = re.search(r"^\s*figure:\s*[\"']?(.+?)[\"']?\s*$", fm, flags=re.MULTILINE)
        if m_fig:
            figure = m_fig.group(1).strip()
        m_dom = re.search(r"^\s*domain:\s*[\"']?(.+?)[\"']?\s*$", fm, flags=re.MULTILINE)
        if m_dom:
            domain = m_dom.group(1).strip()
        m_pol = re.search(r"^\s*polarity:\s*[\"']?(.+?)[\"']?\s*$", fm, flags=re.MULTILINE)
        if m_pol:
            polarity = m_pol.group(1).strip()
        m_rm = re.search(r"^\s*reasoning_method:\s*[\"']?(.+?)[\"']?\s*$", fm, flags=re.MULTILINE)
        if m_rm:
            reasoning_method = m_rm.group(1).strip()

    return {
        "seat_id": f"council:{slug}",
        "seat_key": slug,
        "source": "council",
        "name": figure,
        "domain": domain,
        "signature_lens": polarity or reasoning_method or domain,
        "doc_path": str(md_path.resolve()),
        "doc_sha256": doc_hash,
    }


def _parse_roast_doc(md_path: Path) -> Dict[str, Any]:
    text = md_path.read_text(encoding="utf-8")
    doc_hash = _sha256_hex(text)
    slug = md_path.stem.lower()
    display = ROAST_DISPLAY_NAMES.get(slug, slug.title())

    sig_q = ""
    m_sig = re.search(r"##\s+Signature question\s*\n+([^\n#]+)", text, flags=re.IGNORECASE)
    if m_sig:
        sig_q = m_sig.group(1).strip()

    docs_loaded = ""
    m_docs = re.search(r"##\s+Documents this seat loads\s*\n+([^\n#]+)", text, flags=re.IGNORECASE)
    if m_docs:
        docs_loaded = m_docs.group(1).strip()

    return {
        "seat_id": f"roast:{slug}",
        "seat_key": slug,
        "source": "roast_room",
        "name": display,
        "domain": docs_loaded or "Commercial & operator execution lens",
        "signature_lens": sig_q or "Will this earn its place with real numbers?",
        "doc_path": str(md_path.resolve()),
        "doc_sha256": doc_hash,
    }


# ---------------------------------------------------------------------------
# L01: Falsifiable Decision Framer
# ---------------------------------------------------------------------------
def falsifiable_decision_framer(payload: dict, state: Any = None) -> Tuple[dict, List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    question = str(payload.get("question") or "").strip()
    if len(question) < 12 or ("?" not in question and "whether" not in question.lower() and "which" not in question.lower()):
        raise ValueError("question must be a specific non-trivial decision question")

    horizon = str(payload.get("horizon") or "").strip()
    if not horizon or not re.search(r"\d+\s*(day|days|week|weeks|month|months|quarter|year|hour|hours)", horizon, re.I):
        raise ValueError("horizon must specify a concrete time window (e.g. '30 days', '14 days')")

    observable_outcome = str(payload.get("observable_outcome") or "").strip()
    if len(observable_outcome) < 8:
        raise ValueError("observable_outcome must define a measurable/observable finish criterion")

    raw_options = payload.get("options")
    if not isinstance(raw_options, dict) or len(raw_options) < 2:
        raise ValueError("options must be a dict with at least 2 options (subset of A..D)")

    legal_keys = ("A", "B", "C", "D")
    options: Dict[str, str] = {}
    for k, v in raw_options.items():
        nk = str(k).strip().upper()
        if nk not in legal_keys:
            raise ValueError(f"illegal option key {k!r}; expected A..D")
        nv = str(v or "").strip()
        if len(nv) < 6:
            raise ValueError(f"option {nk} description too short")
        for pat in _UMBRELLA_PATTERNS:
            if pat.search(nv):
                raise ValueError(f"option {nk} is an umbrella/non-exclusive choice: {nv!r}")
        options[nk] = nv

    ordered_keys = sorted(options.keys())
    token_sets = {k: _tokenize(options[k]) for k in ordered_keys}
    similarity_matrix: Dict[str, float] = {}
    max_similarity = 0.0
    overlap_threshold = float(payload.get("max_option_overlap", 0.65))

    for i in range(len(ordered_keys)):
        for j in range(i + 1, len(ordered_keys)):
            ka, kb = ordered_keys[i], ordered_keys[j]
            sim = round(_jaccard(token_sets[ka], token_sets[kb]), 4)
            similarity_matrix[f"{ka}-{kb}"] = sim
            max_similarity = max(max_similarity, sim)
            if sim > overlap_threshold:
                raise ValueError(
                    f"options {ka} and {kb} overlap excessively (Jaccard={sim} > {overlap_threshold})"
                )

    frame = {
        "question": question,
        "horizon": horizon,
        "observable_outcome": observable_outcome,
        "options": {k: options[k] for k in ordered_keys},
        "option_keys": ordered_keys,
        "constraints": [str(c).strip() for c in (payload.get("constraints") or []) if str(c).strip()],
    }
    frame_sha256 = _sha256_hex(_canonical_json(frame))

    return (
        {
            "valid": True,
            "frame": frame,
            "frame_sha256": frame_sha256,
            "option_count": len(ordered_keys),
            "max_pairwise_similarity": round(max_similarity, 4),
            "pairwise_similarity": similarity_matrix,
        },
        [
            "decision question, concrete time horizon, and observable outcome verified",
            "options A..D mutually distinct with umbrella/hybrid-all choices rejected",
        ],
    )


# ---------------------------------------------------------------------------
# L02: Dynamic 25-Seat Selector
# ---------------------------------------------------------------------------
def dynamic_25_seat_selector(payload: dict, state: Any = None) -> Tuple[dict, List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    council_dir = Path(str(payload.get("council_dir") or DEFAULT_COUNCIL_DIR))
    roast_dir = Path(str(payload.get("roast_brains_dir") or DEFAULT_ROAST_BRAINS_DIR))
    domain = str(payload.get("domain") or "hybrid").strip().lower()
    if domain not in DOMAIN_PREFERENCES:
        raise ValueError(f"unsupported domain {domain!r}; expected one of {tuple(DOMAIN_PREFERENCES.keys())}")

    discovered: List[Dict[str, Any]] = []
    if council_dir.is_dir():
        for md in sorted(council_dir.glob("council-*.md")):
            if md.is_file():
                discovered.append(_parse_council_doc(md))
    if roast_dir.is_dir():
        for md in sorted(roast_dir.glob("*.md")):
            if md.is_file():
                discovered.append(_parse_roast_doc(md))

    # Enforce RIG rule: "no doc id = no seat"
    verified_roster: List[Dict[str, Any]] = []
    for s in discovered:
        doc_path = s.get("doc_path")
        doc_sha = s.get("doc_sha256")
        if not doc_path or not Path(doc_path).is_file() or not doc_sha or len(doc_sha) != 64:
            raise ValueError(f"seat {s.get('seat_id')} failed backing doc verification")
        verified_roster.append(s)

    if not verified_roster:
        raise ValueError(f"no verified seats found in {council_dir} or {roast_dir}")

    requested_seats = payload.get("seats")
    by_key: Dict[str, Dict[str, Any]] = {}
    for s in verified_roster:
        by_key[s["seat_key"].lower()] = s
        by_key[s["seat_id"].lower()] = s

    selected: List[Dict[str, Any]] = []
    seen_ids = set()

    if requested_seats:
        for req in requested_seats:
            rk = str(req).strip().lower()
            match = by_key.get(rk)
            if match is None:
                raise ValueError(f"requested seat {req!r} has no verified backing doc ID")
            if match["seat_id"] not in seen_ids:
                seen_ids.add(match["seat_id"])
                selected.append(match)
    else:
        default_count = 7 if domain == "roast" else int(payload.get("panel_size", 7))
        panel_size = max(3, min(len(verified_roster), default_count))
        pref_order = DOMAIN_PREFERENCES[domain]
        for key in pref_order:
            if len(selected) >= panel_size:
                break
            cand = by_key.get(key)
            if cand and cand["seat_id"] not in seen_ids:
                seen_ids.add(cand["seat_id"])
                selected.append(cand)
        for cand in verified_roster:
            if len(selected) >= panel_size:
                break
            if cand["seat_id"] not in seen_ids:
                seen_ids.add(cand["seat_id"])
                selected.append(cand)

    council_count = sum(1 for s in verified_roster if s["source"] == "council")
    roast_count = sum(1 for s in verified_roster if s["source"] == "roast_room")
    panel_hash = _sha256_hex(_canonical_json([{"id": s["seat_id"], "doc": s["doc_sha256"]} for s in selected]))

    return (
        {
            "domain": domain,
            "discovered_total": len(verified_roster),
            "council_seats_discovered": council_count,
            "roast_seats_discovered": roast_count,
            "selected_count": len(selected),
            "panel_sha256": panel_hash,
            "selected_seats": selected,
        },
        [
            "every selected seat carries verified readable file path and 64-hex SHA-256 doc ID",
            "no doc ID = no seat enforced prior to panel emission",
        ],
    )


# ---------------------------------------------------------------------------
# L03: Frozen Brief Sealer
# ---------------------------------------------------------------------------
def frozen_brief_sealer(payload: dict, state: Any = None) -> Tuple[dict, List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    frame = payload.get("frame") if isinstance(payload.get("frame"), dict) else payload
    question = str(frame.get("question") or "").strip()
    options = frame.get("options")
    if not question or not isinstance(options, dict) or len(options) < 2:
        raise ValueError("frozen_brief_sealer requires question and options dict")

    seats = payload.get("selected_seats") or payload.get("seats")
    if not isinstance(seats, list) or not seats:
        raise ValueError("selected_seats must be a non-empty list of verified seat dicts")

    horizon = str(frame.get("horizon") or "30 days").strip()
    observable_outcome = str(frame.get("observable_outcome") or "Verified outcome metric").strip()
    constraints = [str(c).strip() for c in (frame.get("constraints") or []) if str(c).strip()]

    frozen_brief = {
        "question": question,
        "horizon": horizon,
        "observable_outcome": observable_outcome,
        "options": {str(k).upper(): str(v) for k, v in sorted(options.items())},
        "constraints": constraints,
        "scoring_scale": "0.0 to 10.0 preference strength per option (never invented probability)",
    }
    brief_sha256 = _sha256_hex(_canonical_json(frozen_brief))
    run_id = str(payload.get("run_id") or f"council-{_utc_now_iso().replace(':', '').replace('-', '')}-{brief_sha256[:8]}")

    opt_lines = "\n".join(f"  - {k}: {v}" for k, v in frozen_brief["options"].items())
    con_lines = (
        "\n".join(f"  - {c}" for c in constraints)
        if constraints
        else "  - Zero anchoring: evaluate solely from brief and your canonical doc."
    )

    seat_packets: List[Dict[str, Any]] = []
    other_names = {str(s.get("name") or s.get("seat_key") or "").lower() for s in seats}
    for s in seats:
        if not s.get("doc_path") or not s.get("doc_sha256"):
            raise ValueError(f"seat {s.get('seat_id') or s.get('seat_key')} missing doc_path/doc_sha256")
        seat_key = str(s.get("seat_key") or s.get("seat") or "")
        seat_name = str(s.get("name") or seat_key)
        prompt = (
            f"INDEPENDENT ROUND-1 DELIBERATION — {seat_name} ({s.get('seat_id', seat_key)})\n"
            f"DOC_ID: {s['doc_path']} (sha256={s['doc_sha256'][:12]})\n"
            f"BRIEF_HASH: {brief_sha256[:16]}\n"
            f"QUESTION: {question}\n"
            f"HORIZON: {horizon}\n"
            f"OBSERVABLE_OUTCOME: {observable_outcome}\n"
            f"OPTIONS:\n{opt_lines}\n"
            f"CONSTRAINTS:\n{con_lines}\n"
            f"RETURN STRICT JSON with pick, score (0..10), final map, reason, unknown, failure_case."
        )
        # Verify zero peer leakage inside prompt body
        peer_leaks = [
            other
            for other in other_names
            if other and other != seat_name.lower() and other != seat_key.lower() and other in prompt.lower()
        ]
        if peer_leaks:
            raise ValueError(f"peer opinion/identity leakage detected in prompt for {seat_key}: {peer_leaks}")

        seat_packets.append(
            {
                "seat_id": s.get("seat_id", f"seat:{seat_key}"),
                "seat": seat_key,
                "name": seat_name,
                "doc_path": s["doc_path"],
                "doc_sha256": s["doc_sha256"],
                "brief_sha256": brief_sha256,
                "subagent_prompt": prompt,
            }
        )

    return (
        {
            "run_id": run_id,
            "brief_sha256": brief_sha256,
            "frozen_brief": frozen_brief,
            "seat_count": len(seat_packets),
            "zero_anchoring_verified": True,
            "seat_packets": seat_packets,
        },
        [
            "identical frozen_brief sealed under single SHA-256 hash",
            "Round-1 subagent prompts carry zero peer opinions or identities",
        ],
    )


# ---------------------------------------------------------------------------
# L04: Round-1 Vote Validator
# ---------------------------------------------------------------------------
def round1_vote_validator(payload: dict, state: Any = None) -> Tuple[dict, List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    votes = payload.get("votes")
    if not isinstance(votes, list) or not votes:
        raise ValueError("votes must be a non-empty list")

    allowed_options = tuple(str(k).strip().upper() for k in (payload.get("allowed_options") or ("A", "B", "C", "D")))
    if not allowed_options:
        raise ValueError("allowed_options cannot be empty")

    seen_seats = set()
    validated_votes: List[Dict[str, Any]] = []
    rejected_metrics: List[Dict[str, Any]] = []

    for idx, raw in enumerate(votes):
        if not isinstance(raw, dict):
            raise ValueError(f"votes[{idx}] must be a dict")
        seat = str(raw.get("seat") or raw.get("seat_key") or raw.get("seat_id") or "").strip()
        if not seat:
            raise ValueError(f"votes[{idx}] missing seat identifier")
        if seat in seen_seats:
            raise ValueError(f"duplicate seat in Round-1 votes: {seat!r}")
        seen_seats.add(seat)

        pick = str(raw.get("pick") or "").strip().upper()
        if pick not in allowed_options:
            raise ValueError(f"votes[{idx}] ({seat}) pick {pick!r} not in allowed_options {allowed_options}")

        final_raw = raw.get("final")
        final_scores: Dict[str, float] = {}
        if isinstance(final_raw, dict):
            for ok, ov in final_raw.items():
                nok = str(ok).strip().upper()
                if nok not in allowed_options:
                    raise ValueError(f"votes[{idx}] ({seat}) illegal option key {nok!r} in final scores")
                if isinstance(ov, bool) or not isinstance(ov, (int, float)) or not math.isfinite(float(ov)):
                    raise ValueError(f"votes[{idx}] ({seat}) non-numeric score for {nok}")
                fv = float(ov)
                if fv < 0.0 or fv > 10.0:
                    raise ValueError(f"votes[{idx}] ({seat}) score {fv} out of [0, 10]")
                final_scores[nok] = round(fv, 2)

        raw_score = raw.get("score", final_scores.get(pick))
        if isinstance(raw_score, bool) or not isinstance(raw_score, (int, float)) or not math.isfinite(float(raw_score)):
            raise ValueError(f"votes[{idx}] ({seat}) missing numeric score in [0, 10]")
        score = round(float(raw_score), 2)
        if score < 0.0 or score > 10.0:
            raise ValueError(f"votes[{idx}] ({seat}) score {score} out of [0, 10]")
        if pick not in final_scores:
            final_scores[pick] = score

        reason = str(raw.get("reason") or raw.get("rationale") or "").strip()
        unknown = str(raw.get("unknown") or raw.get("missing_evidence") or "").strip()
        failure_case = str(raw.get("failure_case") or raw.get("kill_risk") or "").strip()
        if not reason:
            raise ValueError(f"votes[{idx}] ({seat}) missing rationale/reason")
        if not unknown:
            raise ValueError(f"votes[{idx}] ({seat}) missing required unknown/missing_evidence")
        if not failure_case:
            raise ValueError(f"votes[{idx}] ({seat}) missing required failure_case/kill_risk")

        # Reject invented metrics unless grounded with explicit qualifier/source
        if raw.get("invented_metric") is True:
            rejected_metrics.append({"seat": seat, "reason": "explicitly flagged invented_metric"})
        else:
            for pat in _INVENTED_METRIC_PATTERNS:
                m = pat.search(reason)
                if m and not _GROUNDED_METRIC_QUALIFIERS.search(reason):
                    rejected_metrics.append({"seat": seat, "claim": m.group(0), "reason": "ungrounded metric claim"})

        validated_votes.append(
            {
                "seat": seat,
                "name": str(raw.get("name") or ROAST_DISPLAY_NAMES.get(seat, seat)),
                "pick": pick,
                "score": score,
                "final": final_scores,
                "reason": reason,
                "unknown": unknown,
                "failure_case": failure_case,
            }
        )

    if rejected_metrics and payload.get("strict_metrics", True):
        raise ValueError(f"invented/ungrounded metrics rejected: {rejected_metrics}")

    return (
        {
            "valid_vote_count": len(validated_votes),
            "distinct_seats": sorted(seen_seats),
            "invented_metrics_rejected": rejected_metrics,
            "validated_votes": validated_votes,
        },
        [
            "all Round-1 seats distinct with legal option keys and [0, 10] numeric scores",
            "rationale, explicit unknown, and failure_case present on every vote",
            "ungrounded invented metrics rejected",
        ],
    )


# ---------------------------------------------------------------------------
# L05: Max Disagreement Rebuttal Router
# ---------------------------------------------------------------------------
def _score_vector_distance(v1: Dict[str, float], v2: Dict[str, float], keys: Sequence[str]) -> Tuple[float, float]:
    sq_sum = 0.0
    l1_sum = 0.0
    for k in keys:
        a = float(v1.get(k, 0.0))
        b = float(v2.get(k, 0.0))
        diff = abs(a - b)
        sq_sum += diff * diff
        l1_sum += diff
    return round(math.sqrt(sq_sum), 4), round(l1_sum, 4)


def max_disagreement_rebuttal_router(payload: dict, state: Any = None) -> Tuple[dict, List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    votes = payload.get("validated_votes") or payload.get("votes")
    if not isinstance(votes, list) or len(votes) < 2:
        raise ValueError("at least 2 Round-1 votes are required for rebuttal routing")

    all_keys = sorted({k for v in votes for k in (v.get("final") or {}).keys()} | {v["pick"] for v in votes})
    picks = {v["pick"] for v in votes}
    unanimous = len(picks) == 1

    pairs: List[Dict[str, Any]] = []
    for i in range(len(votes)):
        for j in range(i + 1, len(votes)):
            va, vb = votes[i], votes[j]
            euclid, l1 = _score_vector_distance(va.get("final") or {}, vb.get("final") or {}, all_keys)
            opposite_pick = va["pick"] != vb["pick"]
            pairs.append(
                {
                    "seat_a": va["seat"],
                    "pick_a": va["pick"],
                    "seat_b": vb["seat"],
                    "pick_b": vb["pick"],
                    "opposite_pick": opposite_pick,
                    "euclidean_distance": euclid,
                    "l1_distance": l1,
                    "prompt": (
                        f"Rebuttal pair: {va['seat']} ({va['pick']}) vs {vb['seat']} ({vb['pick']}). "
                        f"Attack the weakest assumption in the opposing argument and name what evidence resolves it."
                    ),
                }
            )

    pairs.sort(key=lambda p: (not p["opposite_pick"], -p["euclidean_distance"], -p["l1_distance"], p["seat_a"], p["seat_b"]))
    max_pairs = int(payload.get("max_pairs", 3))
    selected_pairs = pairs[:max_pairs]

    steelman_assignments: List[Dict[str, Any]] = []
    if unanimous:
        winning_pick = next(iter(picks))
        # Find strongest runner-up option by mean score
        runner_candidates = [k for k in all_keys if k != winning_pick]
        if runner_candidates:
            runner_up = max(
                runner_candidates,
                key=lambda k: sum(float((v.get("final") or {}).get(k, 0.0)) for v in votes) / len(votes),
            )
        else:
            runner_up = "B" if winning_pick != "B" else "C"

        # Pick 2 seats with lowest conviction or highest runner-up score to steelman the alternative
        sorted_for_steelman = sorted(
            votes,
            key=lambda v: (float(v.get("score", 5.0)), -float((v.get("final") or {}).get(runner_up, 0.0)), v["seat"]),
        )
        for challenger in sorted_for_steelman[:2]:
            steelman_assignments.append(
                {
                    "seat": challenger["seat"],
                    "forced_position": runner_up,
                    "original_pick": challenger["pick"],
                    "prompt": (
                        f"UNANIMOUS ROUND-1 GUARDRAIL: Round-1 voted unanimously for {winning_pick}. "
                        f"Steelman option {runner_up} as strongly as possible and identify how {winning_pick} fails."
                    ),
                }
            )

    return (
        {
            "unanimous_round1": unanimous,
            "steelman_forced": bool(steelman_assignments),
            "rebuttal_pairs": selected_pairs,
            "steelman_assignments": steelman_assignments,
            "max_pairwise_distance": selected_pairs[0]["euclidean_distance"] if selected_pairs else 0.0,
        },
        [
            "pairwise Euclidean/L1 score distances computed deterministically",
            "unanimous Round-1 votes automatically trigger a 2-seat steelman challenge",
        ],
    )


# ---------------------------------------------------------------------------
# L06: Bayesian Conviction Tracker
# ---------------------------------------------------------------------------
def _mean_and_std(vals: List[float]) -> Tuple[Optional[float], Optional[float]]:
    if not vals:
        return None, None
    mean = sum(vals) / len(vals)
    var = sum((x - mean) ** 2 for x in vals) / len(vals)
    return round(mean, 4), round(math.sqrt(var), 4)


def bayesian_conviction_tracker(payload: dict, state: Any = None) -> Tuple[dict, List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    r1_votes = payload.get("round1_votes") or payload.get("validated_votes")
    r2_votes = payload.get("round2_votes")
    if not isinstance(r1_votes, list) or not r1_votes:
        raise ValueError("round1_votes must be a non-empty list")
    if not isinstance(r2_votes, list) or not r2_votes:
        raise ValueError("round2_votes must be a non-empty list")

    r1_by_seat = {str(v["seat"]): v for v in r1_votes}
    r2_by_seat = {str(v["seat"]): v for v in r2_votes}

    common_seats = sorted(set(r1_by_seat.keys()) & set(r2_by_seat.keys()))
    if not common_seats:
        raise ValueError("round1_votes and round2_votes share no common seats")

    all_opts = sorted(
        {k for v in r1_votes + r2_votes for k in (v.get("final") or {}).keys()}
        | {v["pick"] for v in r1_votes + r2_votes}
    )

    seat_shifts: List[Dict[str, Any]] = []
    decisive_arguments: List[Dict[str, Any]] = []
    pick_flips = 0

    for seat in common_seats:
        v1 = r1_by_seat[seat]
        v2 = r2_by_seat[seat]
        s1 = float(v1.get("score", 0.0))
        s2 = float(v2.get("score", 0.0))
        score_delta = round(s2 - s1, 4)

        opt_deltas: Dict[str, float] = {}
        f1 = v1.get("final") or {}
        f2 = v2.get("final") or {}
        for opt in all_opts:
            if opt in f1 or opt in f2:
                opt_deltas[opt] = round(float(f2.get(opt, s2 if v2["pick"] == opt else 0.0)) - float(f1.get(opt, s1 if v1["pick"] == opt else 0.0)), 4)

        flipped = v1["pick"] != v2["pick"]
        if flipped:
            pick_flips += 1

        max_opt_move = max((abs(d) for d in opt_deltas.values()), default=abs(score_delta))
        moved = flipped or max_opt_move >= 1.0
        shift_rec = {
            "seat": seat,
            "r1_pick": v1["pick"],
            "r2_pick": v2["pick"],
            "pick_flipped": flipped,
            "r1_score": s1,
            "r2_score": s2,
            "conviction_delta": score_delta,
            "option_deltas": opt_deltas,
            "decisive_shift": moved,
        }
        seat_shifts.append(shift_rec)

        if moved:
            decisive_arguments.append(
                {
                    "seat": seat,
                    "from_pick": v1["pick"],
                    "to_pick": v2["pick"],
                    "max_score_shift": round(max_opt_move, 4),
                    "trigger_argument": str(v2.get("moved_by") or v2.get("reason") or ""),
                }
            )

    option_convergence: Dict[str, Dict[str, Any]] = {}
    for opt in all_opts:
        r1_vals = [float((v.get("final") or {}).get(opt)) for v in r1_votes if opt in (v.get("final") or {})]
        r2_vals = [float((v.get("final") or {}).get(opt)) for v in r2_votes if opt in (v.get("final") or {})]
        m1, sd1 = _mean_and_std(r1_vals)
        m2, sd2 = _mean_and_std(r2_vals)
        option_convergence[opt] = {
            "r1_mean": m1,
            "r1_std": sd1,
            "r2_mean": m2,
            "r2_std": sd2,
            "mean_delta": round(m2 - m1, 4) if (m1 is not None and m2 is not None) else None,
            "std_delta": round(sd2 - sd1, 4) if (sd1 is not None and sd2 is not None) else None,
        }

    return (
        {
            "tracked_seats": len(common_seats),
            "pick_flips_count": pick_flips,
            "seat_shifts": seat_shifts,
            "option_convergence": option_convergence,
            "decisive_arguments": decisive_arguments,
        },
        [
            "Round-1 to Round-2 conviction deltas and pick flips measured per seat",
            "mean and standard deviation deltas track convergence vs polarization",
        ],
    )


# ---------------------------------------------------------------------------
# L07: Premortem Black-Swan Extractor
# ---------------------------------------------------------------------------
_TYPE1_RUINOUS_KEYWORDS = re.compile(
    r"\b(irreversible|ruin|bankrupt|outage|data\s+loss|security\s+breach|ban|suspended|account\s+lock|legal|compliance|leak)\b",
    re.I,
)


def premortem_blackswan_extractor(payload: dict, state: Any = None) -> Tuple[dict, List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    votes = payload.get("votes") or payload.get("round2_votes") or payload.get("validated_votes")
    if not isinstance(votes, list) or not votes:
        raise ValueError("votes must be a non-empty list")

    risk_matrix: List[Dict[str, Any]] = []
    type1_ruinous: List[Dict[str, Any]] = []
    type2_reversible: List[Dict[str, Any]] = []

    for v in votes:
        seat = str(v.get("seat") or "unknown")
        fc = str(v.get("failure_case") or v.get("kill_risk") or "").strip()
        if not fc:
            continue

        explicit_class = str(v.get("risk_class") or "").strip().upper()
        is_type1 = explicit_class == "TYPE_1" or bool(_TYPE1_RUINOUS_KEYWORDS.search(fc))

        severity = int(v.get("severity", 5 if is_type1 else 2))
        likelihood = int(v.get("likelihood", 3))
        severity = max(1, min(5, severity))
        likelihood = max(1, min(5, likelihood))
        risk_score = severity * likelihood

        entry = {
            "seat": seat,
            "failure_case": fc,
            "risk_class": "TYPE_1_RUINOUS" if is_type1 else "TYPE_2_REVERSIBLE",
            "reversible": not is_type1,
            "severity": severity,
            "likelihood": likelihood,
            "risk_score": risk_score,
            "band": "CRITICAL" if risk_score >= 15 else ("HIGH" if risk_score >= 9 else "MODERATE"),
        }
        risk_matrix.append(entry)
        if is_type1:
            type1_ruinous.append(entry)
        else:
            type2_reversible.append(entry)

    risk_matrix.sort(key=lambda r: (-r["risk_score"], r["risk_class"], r["seat"]))
    return (
        {
            "total_risks_extracted": len(risk_matrix),
            "type1_ruinous_count": len(type1_ruinous),
            "type2_reversible_count": len(type2_reversible),
            "requires_hard_guardrail": len(type1_ruinous) > 0,
            "type1_ruinous_risks": type1_ruinous,
            "type2_reversible_risks": type2_reversible,
            "risk_matrix": risk_matrix,
        },
        [
            "Type-1 ruinous risks separated from Type-2 reversible experiment risks",
            "severity x likelihood matrix bounded to [1..5] x [1..5]",
        ],
    )


# ---------------------------------------------------------------------------
# L08: Unweighted Tally & Dissent
# ---------------------------------------------------------------------------
def unweighted_tally_and_dissent(payload: dict, state: Any = None) -> Tuple[dict, List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    votes = payload.get("votes") or payload.get("round2_votes") or payload.get("validated_votes")
    if not isinstance(votes, list) or not votes:
        raise ValueError("votes must be a non-empty list")

    allowed_options = tuple(str(k).strip().upper() for k in (payload.get("allowed_options") or ("A", "B", "C", "D")))
    vote_counts: Dict[str, int] = {k: 0 for k in allowed_options}
    score_lists: Dict[str, List[float]] = {k: [] for k in allowed_options}

    for v in votes:
        pick = str(v.get("pick") or "").strip().upper()
        if pick not in vote_counts:
            raise ValueError(f"illegal pick {pick!r} in tally")
        vote_counts[pick] += 1
        final_map = v.get("final") or {pick: float(v.get("score", 0.0))}
        for k, val in final_map.items():
            nk = str(k).strip().upper()
            if nk in score_lists:
                score_lists[nk].append(float(val))

    unweighted_means: Dict[str, Optional[float]] = {
        k: (round(sum(score_lists[k]) / len(score_lists[k]), 3) if score_lists[k] else None)
        for k in allowed_options
    }

    max_votes = max(vote_counts.values())
    top_by_votes = [k for k, cnt in vote_counts.items() if cnt == max_votes]
    tie_detected = len(top_by_votes) > 1

    if tie_detected:
        winning_option = max(
            top_by_votes,
            key=lambda k: (unweighted_means[k] if unweighted_means[k] is not None else -1.0, k),
        )
        mean_tied = len({unweighted_means[k] for k in top_by_votes}) == 1
    else:
        winning_option = top_by_votes[0]
        mean_tied = False

    # Isolate strongest minority dissent
    minority_votes = [v for v in votes if str(v.get("pick") or "").strip().upper() != winning_option]
    if minority_votes:
        strongest = max(minority_votes, key=lambda v: (float(v.get("score", 0.0)), v["seat"]))
        strongest_dissent = (
            f"{strongest.get('name', strongest['seat'])} backed {strongest['pick']} "
            f"({strongest.get('score', 0)}/10): {strongest.get('reason', '')}"
        )
        dissent_answer = str(
            payload.get("dissent_answer")
            or f"Mitigation for {strongest['seat']}'s objection: bound execution with explicit 14-day stop criterion."
        ).strip()
    else:
        # Unanimous case: surface sharpest risk/failure_case as synthetic minority check
        risk_holder = max(votes, key=lambda v: len(str(v.get("failure_case") or "")))
        strongest_dissent = (
            f"No vote dissent (unanimous {winning_option}); sharpest kill-risk from {risk_holder['seat']}: "
            f"{risk_holder.get('failure_case') or risk_holder.get('unknown') or 'none recorded'}"
        )
        dissent_answer = str(
            payload.get("dissent_answer")
            or "Steelman and premortem kill-risk explicitly guarded in stop_criterion."
        ).strip()

    return (
        {
            "total_votes": len(votes),
            "vote_counts": vote_counts,
            "unweighted_mean_scores": unweighted_means,
            "winning_option": winning_option,
            "vote_tie_detected": tie_detected,
            "tied_options": top_by_votes if tie_detected else [],
            "unresolved_exact_tie": tie_detected and mean_tied,
            "strongest_dissent": strongest_dissent,
            "dissent_answer": dissent_answer,
        },
        [
            "equal-weight arithmetic means only (no hidden seat weights)",
            "ties reported explicitly without fabricated confidence",
            "strongest minority dissent and its answer preserved",
        ],
    )


# ---------------------------------------------------------------------------
# L09: Roast Room Artifact Builder
# ---------------------------------------------------------------------------
def roast_room_artifact_builder(payload: dict, state: Any = None) -> Tuple[dict, List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    mode = str(payload.get("mode") or "roast").strip().lower()
    run_id = str(payload.get("run_id") or f"council-{_utc_now_iso().replace(':', '').replace('-', '')}").strip()
    question = str(payload.get("question") or "").strip()
    if not question:
        raise ValueError("question is required")

    raw_seats = payload.get("advisors") or payload.get("seats") or payload.get("votes")
    if not isinstance(raw_seats, list) or not raw_seats:
        raise ValueError("advisors/seats list is required")

    if mode == "roast" and len(raw_seats) != 7:
        raise ValueError(f"render-room.mjs requires exactly 7 distinct advisors in roast mode, got {len(raw_seats)}")

    seen = set()
    normalized_seats: List[Dict[str, Any]] = []
    legal_counts = {"A": 0, "B": 0, "C": 0, "D": 0}

    for idx, s in enumerate(raw_seats):
        seat_key = str(s.get("seat") or "").strip()
        if not seat_key:
            raise ValueError(f"seat[{idx}] missing seat id")
        if seat_key in seen:
            raise ValueError(f"duplicate seat {seat_key!r}; distinct seats required")
        seen.add(seat_key)

        pick = str(s.get("pick") or "").strip().upper()
        if pick not in legal_counts:
            raise ValueError(f"seat[{idx}] ({seat_key}) invalid option pick {pick!r}")
        legal_counts[pick] += 1

        final_map = s.get("final") if isinstance(s.get("final"), dict) else {}
        score = s.get("score", final_map.get(pick))
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(float(score)):
            raise ValueError(f"seat[{idx}] ({seat_key}) score must be finite number")
        fscore = round(float(score), 2)
        if fscore < 0.0 or fscore > 10.0:
            raise ValueError(f"seat[{idx}] ({seat_key}) score {fscore} must be 0-10")

        reason = str(s.get("reason") or "").strip()
        if not reason:
            raise ValueError(f"seat[{idx}] ({seat_key}) reason required")

        normalized_seats.append(
            {
                "seat": seat_key,
                "name": str(s.get("name") or ROAST_DISPLAY_NAMES.get(seat_key, seat_key)),
                "pick": pick,
                "score": fscore,
                "final": {str(k).upper(): round(float(v), 2) for k, v in final_map.items()} if final_map else {pick: fscore},
                "reason": reason,
            }
        )

    recommendation = str(payload.get("recommendation") or "").strip()
    strongest_dissent = str(payload.get("strongest_dissent") or "").strip()
    next_step = str(payload.get("next_step") or "").strip()
    stop_criterion = str(payload.get("stop_criterion") or "").strip()
    winning_option = str(payload.get("winning_option") or max(legal_counts, key=lambda k: legal_counts[k])).upper()

    verdict_text = str(
        payload.get("verdict")
        or (
            f"RECOMMENDATION: {recommendation or f'Execute Option {winning_option}'}\n"
            f"WINNING OPTION: {winning_option} ({legal_counts[winning_option]}/{len(normalized_seats)} votes)\n"
            f"STRONGEST DISSENT: {strongest_dissent or 'Preserved in dissent log'}\n"
            f"NEXT REVERSIBLE STEP: {next_step or 'Execute bounded first step'}\n"
            f"STOP CRITERION: {stop_criterion or 'Abort if primary KPI misses at day 14'}"
        )
    ).strip()

    if not verdict_text:
        raise ValueError("verdict text required for render-room.mjs")

    unweighted_means = payload.get("unweighted_mean_scores")
    if not isinstance(unweighted_means, dict):
        unweighted_means = {}
        for k in ("A", "B", "C", "D"):
            vals = [float(s["final"][k]) for s in normalized_seats if k in s["final"]]
            unweighted_means[k] = round(sum(vals) / len(vals), 3) if vals else None

    final_json = {
        "run_id": run_id,
        "mode": mode,
        "question": question,
        "advisors": normalized_seats,
        "seats": normalized_seats,
        "verdict": verdict_text,
        "recommendation": recommendation or f"Execute Option {winning_option}",
        "strongest_dissent": strongest_dissent or "Preserved in dissent log",
        "next_step": next_step or "Execute bounded first step",
        "stop_criterion": stop_criterion or "Abort if primary KPI misses at day 14",
        "vote_counts": legal_counts,
        "unweighted_mean_scores": unweighted_means,
        "winning_option": winning_option,
    }

    return (
        {
            "render_room_compatible": True,
            "validated_seat_count": len(normalized_seats),
            "final_json": final_json,
        },
        [
            "render-room.mjs contract validated (7 distinct advisors in roast mode, 0-10 scores, reason, verdict)",
            "top-level final.json keys complete for CouncilSwarm + HTML room renderer",
        ],
    )


# ---------------------------------------------------------------------------
# L10: Co-Founder Verdict Sealer
# ---------------------------------------------------------------------------
def cofounder_verdict_sealer(payload: dict, state: Any = None) -> Tuple[dict, List[str]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dict")

    run_id = str(payload.get("run_id") or f"council-{_utc_now_iso().replace(':', '').replace('-', '')}").strip()
    mode = str(payload.get("mode") or "roast").strip().lower()
    question = str(payload.get("question") or "").strip()
    recommendation = str(payload.get("recommendation") or "").strip()
    strongest_dissent = str(payload.get("strongest_dissent") or "").strip()
    stop_criterion = str(payload.get("stop_criterion") or "").strip()

    if not question:
        raise ValueError("question is required")
    if len(recommendation) < 10:
        raise ValueError("recommendation must be a concrete single co-founder call")
    if _MENU_HEDGE_RE.search(recommendation):
        raise ValueError(f"recommendation must emit ONE clear call, never a menu of options: {recommendation!r}")
    if not strongest_dissent:
        raise ValueError("strongest_dissent must be preserved")
    if len(stop_criterion) < 10:
        raise ValueError("falsifiable stop_criterion is required")

    # Next internal step with explicit owner and deadline
    owner = str(payload.get("next_step_owner") or "").strip()
    deadline = str(payload.get("next_step_deadline") or "").strip()
    next_step = str(payload.get("next_step") or "").strip()
    if not owner or not deadline or not next_step:
        raise ValueError("next_step, next_step_owner, and next_step_deadline are all required")

    seats = payload.get("seats") or payload.get("advisors") or []
    scores_summary = {
        "winning_option": payload.get("winning_option"),
        "vote_counts": payload.get("vote_counts") or {},
        "unweighted_mean_scores": payload.get("unweighted_mean_scores") or {},
        "next_step": next_step,
        "next_step_owner": owner,
        "next_step_deadline": deadline,
        "stop_criterion": stop_criterion,
    }

    db_verdict = None
    if state is not None and hasattr(state, "save_council_verdict"):
        db_verdict = state.save_council_verdict(
            run_id=run_id,
            mode=mode,
            question=question,
            recommendation=recommendation,
            dissent=strongest_dissent,
            scores=scores_summary,
            seats=list(seats),
        )

    verdict_sha256 = _sha256_hex(
        _canonical_json(
            {
                "run_id": run_id,
                "recommendation": recommendation,
                "next_step": next_step,
                "owner": owner,
                "deadline": deadline,
                "stop_criterion": stop_criterion,
                "strongest_dissent": strongest_dissent,
            }
        )
    )

    return (
        {
            "run_id": run_id,
            "mode": mode,
            "recommendation": recommendation,
            "next_step": {
                "action": next_step,
                "owner": owner,
                "deadline": deadline,
                "internal_only": True,
            },
            "stop_criterion": stop_criterion,
            "strongest_dissent": strongest_dissent,
            "verdict_sha256": verdict_sha256,
            "persisted_to_state": db_verdict is not None,
            "db_verdict": db_verdict,
        },
        [
            "emitted ONE decisive recommendation (no option menu)",
            "next internal step includes explicit owner and deadline",
            "falsifiable stop criterion sealed and persisted when state provided",
        ],
    )


# ---------------------------------------------------------------------------
# Uniform Layer Specs & Dispatch Contract
# ---------------------------------------------------------------------------
LAYER_SPECS: List[Dict[str, Any]] = [
    {
        "id": "v23.L01",
        "layer_num": 1,
        "name": "falsifiable_decision_framer",
        "summary": "Validates question, horizon, observable outcome, and distinctness of options A-D.",
        "handler": falsifiable_decision_framer,
    },
    {
        "id": "v23.L02",
        "layer_num": 2,
        "name": "dynamic_25_seat_selector",
        "summary": "Reads real 18 council + 7 roast-room seat docs with SHA-256 doc IDs and selects domain panel.",
        "handler": dynamic_25_seat_selector,
    },
    {
        "id": "v23.L03",
        "layer_num": 3,
        "name": "frozen_brief_sealer",
        "summary": "Seals identical zero-anchoring brief packet with SHA-256 hash so Round-1 never leaks peer opinions.",
        "handler": frozen_brief_sealer,
    },
    {
        "id": "v23.L04",
        "layer_num": 4,
        "name": "round1_vote_validator",
        "summary": "Validates Round-1 votes (distinct seats, 0-10 scores, rationale/unknown/failure) and rejects invented metrics.",
        "handler": round1_vote_validator,
    },
    {
        "id": "v23.L05",
        "layer_num": 5,
        "name": "max_disagreement_rebuttal_router",
        "summary": "Pairs strongest Round-1 opponents by score distance and forces 2-seat steelman if unanimous.",
        "handler": max_disagreement_rebuttal_router,
    },
    {
        "id": "v23.L06",
        "layer_num": 6,
        "name": "bayesian_conviction_tracker",
        "summary": "Computes Round-1 -> Round-2 belief shifts, mean/std-dev deltas, and decisive arguments.",
        "handler": bayesian_conviction_tracker,
    },
    {
        "id": "v23.L07",
        "layer_num": 7,
        "name": "premortem_blackswan_extractor",
        "summary": "Aggregates failure cases into severity x likelihood matrix separating Type-2 vs Type-1 ruinous risks.",
        "handler": premortem_blackswan_extractor,
    },
    {
        "id": "v23.L08",
        "layer_num": 8,
        "name": "unweighted_tally_and_dissent",
        "summary": "Tallies unweighted votes and means honestly, flags ties, and isolates strongest minority dissent.",
        "handler": unweighted_tally_and_dissent,
    },
    {
        "id": "v23.L09",
        "layer_num": 9,
        "name": "roast_room_artifact_builder",
        "summary": "Builds render-room.mjs-validated final.json schema payload with 7-seat roast verification.",
        "handler": roast_room_artifact_builder,
    },
    {
        "id": "v23.L10",
        "layer_num": 10,
        "name": "cofounder_verdict_sealer",
        "summary": "Emits ONE co-founder recommendation, next step with owner/deadline, stop criterion, and saves to state.",
        "handler": cofounder_verdict_sealer,
    },
]

_LAYER_MAP: Dict[int, Dict[str, Any]] = {spec["layer_num"]: spec for spec in LAYER_SPECS}


def run_layer(layer_num: int, payload: dict, state: Any = None) -> dict:
    start = time.perf_counter()
    if isinstance(layer_num, bool) or not isinstance(layer_num, int) or layer_num not in _LAYER_MAP:
        return {
            "ok": False,
            "version": VERSION,
            "layer": f"{VERSION}.L{int(layer_num):02d}" if isinstance(layer_num, int) else f"{VERSION}.L??",
            "name": "unknown",
            "error": f"invalid layer_num {layer_num!r}; expected 1..10",
            "invariants_checked": [],
            "duration_ms": round((time.perf_counter() - start) * 1000.0, 3),
        }

    spec = _LAYER_MAP[layer_num]
    handler: Callable[[dict, Any], Tuple[dict, List[str]]] = spec["handler"]
    try:
        result, invariants = handler(payload, state)
        return {
            "ok": True,
            "version": VERSION,
            "layer": spec["id"],
            "name": spec["name"],
            "result": result,
            "invariants_checked": invariants,
            "duration_ms": round((time.perf_counter() - start) * 1000.0, 3),
        }
    except Exception as exc:
        return {
            "ok": False,
            "version": VERSION,
            "layer": spec["id"],
            "name": spec["name"],
            "error": str(exc),
            "invariants_checked": [],
            "duration_ms": round((time.perf_counter() - start) * 1000.0, 3),
        }


def _default_roast_votes(round_num: int = 1) -> List[Dict[str, Any]]:
    # Grounded 7-seat Roast Room deliberation fixture (no fabricated precision metrics)
    if round_num == 1:
        return [
            {
                "seat": "bezos",
                "pick": "B",
                "score": 8.5,
                "final": {"A": 4.0, "B": 8.5, "C": 5.5},
                "reason": "Option B tests customer pull directly via reversible two-way door in 14 days.",
                "unknown": "Whether pilot buyers convert to recurring retainers after initial diagnostic.",
                "failure_case": "Scope creep turns the 14-day pilot into unbilled custom engineering.",
            },
            {
                "seat": "buffett",
                "pick": "B",
                "score": 8.0,
                "final": {"A": 3.5, "B": 8.0, "C": 6.0},
                "reason": "Option B preserves capital inside our circle of competence with clear margin of safety.",
                "unknown": "Actual gross margin after delivery hours are counted.",
                "failure_case": "Hidden support overhead erodes unit economics.",
            },
            {
                "seat": "garyv",
                "pick": "A",
                "score": 7.8,
                "final": {"A": 7.8, "B": 6.5, "C": 3.0},
                "reason": "Option A drives immediate attention volume before worrying about packaging polish.",
                "unknown": "Daily outbound reply rate on the core message.",
                "failure_case": "Low message-market resonance wastes 14 days of distribution reps.",
            },
            {
                "seat": "graham",
                "pick": "B",
                "score": 8.7,
                "final": {"A": 5.0, "B": 8.7, "C": 4.5},
                "reason": "Option B forces talking to real users with something small rather than overbuilding.",
                "unknown": "Which workflow bottleneck causes the sharpest user pain.",
                "failure_case": "We build features nobody actually uses.",
            },
            {
                "seat": "hormozi",
                "pick": "B",
                "score": 9.0,
                "final": {"A": 5.5, "B": 9.0, "C": 4.0},
                "reason": "Option B puts a concrete offer with deposit and 14-day proof test in market.",
                "unknown": "Estimate of close rate on warm founder calls from brief baseline.",
                "failure_case": "No prospect puts down a deposit inside 14 days.",
            },
            {
                "seat": "martell",
                "pick": "B",
                "score": 8.2,
                "final": {"A": 5.2, "B": 8.2, "C": 5.0},
                "reason": "Option B protects founder time by standardizing a repeatable diagnostic sprint.",
                "unknown": "How much of the diagnostic can be delegated to a documented playbook.",
                "failure_case": "Founder remains the delivery bottleneck on every account.",
            },
            {
                "seat": "wickman",
                "pick": "C",
                "score": 7.2,
                "final": {"A": 4.5, "B": 6.8, "C": 7.2},
                "reason": "Option C keeps operational scorecard focus tight on existing commitments first.",
                "unknown": "Current weekly capacity remaining across active client rocks.",
                "failure_case": "Accountability slips across existing deliverables.",
            },
        ]
    # Round 2: garyv shifts toward B after rebuttal on unvalidated offer packaging
    r2 = _default_roast_votes(1)
    for item in r2:
        if item["seat"] == "garyv":
            item["pick"] = "B"
            item["score"] = 8.1
            item["final"] = {"A": 6.8, "B": 8.1, "C": 3.2}
            item["moved_by"] = "Hormozi rebuttal showed distribution without a deposit-tested offer leaks reps."
            item["reason"] = "Shifted to B: pair daily outreach volume with the 14-day paid diagnostic offer."
    return r2


def run_all_layers(payload: dict | None = None, state: Any = None) -> dict:
    base = payload or {}
    results: List[Dict[str, Any]] = []
    passed = 0

    # L01
    p1 = base.get("L01") or {
        "question": "Which RIG revenue motion should we execute over the next 30 days?",
        "horizon": "30 days",
        "observable_outcome": "At least 2 paid diagnostic deposits verified in Stripe within 14 days.",
        "options": {
            "A": "Run high-volume outbound content campaign without fixed sprint offer",
            "B": "Launch a 14-day paid AI ops diagnostic sprint with clear deposit",
            "C": "Pause new acquisition and focus exclusively on internal tooling",
        },
        "constraints": ["Inward draft-first only", "Zero invented benchmarks"],
    }
    r1 = run_layer(1, p1, state=state)
    results.append(r1)
    if r1.get("ok"):
        passed += 1

    # L02
    p2 = base.get("L02") or {"domain": "roast"}
    r2 = run_layer(2, p2, state=state)
    results.append(r2)
    if r2.get("ok"):
        passed += 1

    # L03
    p3 = base.get("L03") or {
        "frame": r1.get("result", {}).get("frame", p1),
        "selected_seats": r2.get("result", {}).get("selected_seats", []),
    }
    r3 = run_layer(3, p3, state=state)
    results.append(r3)
    if r3.get("ok"):
        passed += 1

    # L04
    r1_votes = (base.get("L04") or {}).get("votes") or _default_roast_votes(1)
    p4 = base.get("L04") or {
        "votes": r1_votes,
        "allowed_options": r1.get("result", {}).get("frame", {}).get("option_keys", ["A", "B", "C"]),
    }
    r4 = run_layer(4, p4, state=state)
    results.append(r4)
    if r4.get("ok"):
        passed += 1

    # L05
    p5 = base.get("L05") or {"validated_votes": r4.get("result", {}).get("validated_votes", r1_votes)}
    r5 = run_layer(5, p5, state=state)
    results.append(r5)
    if r5.get("ok"):
        passed += 1

    # L06
    r2_votes = (base.get("L06") or {}).get("round2_votes") or _default_roast_votes(2)
    p6 = base.get("L06") or {
        "round1_votes": r4.get("result", {}).get("validated_votes", r1_votes),
        "round2_votes": r2_votes,
    }
    r6 = run_layer(6, p6, state=state)
    results.append(r6)
    if r6.get("ok"):
        passed += 1

    # L07
    p7 = base.get("L07") or {"votes": r2_votes}
    r7 = run_layer(7, p7, state=state)
    results.append(r7)
    if r7.get("ok"):
        passed += 1

    # L08
    p8 = base.get("L08") or {
        "votes": r2_votes,
        "allowed_options": ["A", "B", "C", "D"],
    }
    r8 = run_layer(8, p8, state=state)
    results.append(r8)
    if r8.get("ok"):
        passed += 1

    # L09
    run_id = r3.get("result", {}).get("run_id") or "council-v23-smoke"
    question = p1["question"]
    win_opt = r8.get("result", {}).get("winning_option", "B")
    dissent_txt = r8.get("result", {}).get("strongest_dissent", "Preserved minority objection")
    rec_txt = f"Execute Option {win_opt}: ship the 14-day paid AI ops diagnostic sprint with explicit deposit."
    next_step_txt = "Draft the 1-page diagnostic sprint offer sheet and send to Gate-D review."
    stop_txt = "Kill or pivot if zero paid deposits close within 14 days of offer launch."

    p9 = base.get("L09") or {
        "mode": "roast",
        "run_id": run_id,
        "question": question,
        "advisors": r2_votes,
        "recommendation": rec_txt,
        "strongest_dissent": dissent_txt,
        "next_step": next_step_txt,
        "stop_criterion": stop_txt,
        "unweighted_mean_scores": r8.get("result", {}).get("unweighted_mean_scores"),
        "winning_option": win_opt,
    }
    r9 = run_layer(9, p9, state=state)
    results.append(r9)
    if r9.get("ok"):
        passed += 1

    # L10
    p10 = base.get("L10") or {
        "run_id": run_id,
        "mode": "roast",
        "question": question,
        "recommendation": rec_txt,
        "strongest_dissent": dissent_txt,
        "next_step": next_step_txt,
        "next_step_owner": "Jake",
        "next_step_deadline": "2026-11-20T18:00:00Z",
        "stop_criterion": stop_txt,
        "winning_option": win_opt,
        "vote_counts": r8.get("result", {}).get("vote_counts"),
        "unweighted_mean_scores": r8.get("result", {}).get("unweighted_mean_scores"),
        "seats": r9.get("result", {}).get("final_json", {}).get("seats", r2_votes),
    }
    r10 = run_layer(10, p10, state=state)
    results.append(r10)
    if r10.get("ok"):
        passed += 1

    return {
        "ok": passed == 10,
        "version": VERSION,
        "title": TITLE,
        "layers_passed": passed,
        "layers_total": 10,
        "results": results,
    }


def self_test(state: Any = None) -> dict:
    checks: List[Dict[str, Any]] = []
    pipe = run_all_layers(state=state)
    for item in pipe["results"]:
        checks.append(
            {
                "id": item["layer"],
                "name": item["name"],
                "ok": bool(item.get("ok")),
                "detail": item.get("error") or "passed positive pipeline check",
            }
        )

    # Edge / negative checks
    bad_opt = run_layer(
        1,
        {
            "question": "Which option should we run?",
            "horizon": "14 days",
            "observable_outcome": "Revenue collected",
            "options": {"A": "Launch offer X", "B": "Do both options together"},
        },
    )
    assert bad_opt["ok"] is False, "L01 must reject umbrella option"

    l02_all = run_layer(2, {"domain": "hybrid", "panel_size": 25})
    assert l02_all["ok"] and l02_all["result"]["discovered_total"] == 25, "L02 must discover all 25 real seats"

    unanimous = run_layer(
        5,
        {
            "validated_votes": [
                {"seat": "bezos", "pick": "A", "score": 8.0, "final": {"A": 8.0, "B": 5.0}},
                {"seat": "hormozi", "pick": "A", "score": 8.5, "final": {"A": 8.5, "B": 6.0}},
                {"seat": "graham", "pick": "A", "score": 7.5, "final": {"A": 7.5, "B": 6.5}},
            ]
        },
    )
    assert unanimous["ok"] and unanimous["result"]["steelman_forced"] is True
    assert len(unanimous["result"]["steelman_assignments"]) == 2

    bad_layer = run_layer(11, {})
    assert bad_layer["ok"] is False, "invalid layer dispatch must return ok=False"

    passed_count = sum(1 for c in checks if c["ok"])
    return {
        "ok": passed_count == 10,
        "version": VERSION,
        "passed": passed_count,
        "total": 10,
        "checks": checks,
    }
