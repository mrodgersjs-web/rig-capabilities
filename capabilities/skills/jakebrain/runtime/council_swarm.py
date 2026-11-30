#!/usr/bin/env python3
"""JakeBrain Council & Roast-Room Swarm Orchestrator.

Discovers the 18 Council of High Intelligence seats (~/.claude/agents/council-*.md)
and 7 Roast Room advisor brains (~/.aside/u/0/skill-library/roast-room/references/brains/*.md),
compiles frozen zero-anchoring red-team briefs for parallel `/swarm` subagent fan-out,
and tallies validated verdicts into SQLite + Roast-Room compatible `final.json`.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

_RUNTIME_DIR = Path(__file__).resolve().parent
if str(_RUNTIME_DIR) not in sys.path:
    sys.path.insert(0, str(_RUNTIME_DIR))

from state_engine import JakeBrainState, canonical_json, sha256_hex, utc_now_iso  # noqa: E402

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


def _parse_council_doc(md_path: Path) -> Dict[str, Any]:
    text = md_path.read_text(encoding="utf-8")
    doc_hash = sha256_hex(text)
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
    doc_hash = sha256_hex(text)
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


class CouncilSwarm:
    """Discovers Council/Roast seats, builds independent swarm briefs, and tallies verdicts."""

    VALID_MODES = ("council", "roast", "hybrid")

    def __init__(
        self,
        state: JakeBrainState,
        council_dir: str = DEFAULT_COUNCIL_DIR,
        roast_brains_dir: str = DEFAULT_ROAST_BRAINS_DIR,
    ) -> None:
        self.state = state
        self.council_dir = Path(council_dir)
        self.roast_brains_dir = Path(roast_brains_dir)

    def list_seats(self, source: str = "all") -> List[Dict[str, Any]]:
        """Return structured roster of discovered Council (18) and Roast Room (7) seats."""
        src = (source or "all").strip().lower()
        seats: List[Dict[str, Any]] = []

        if src in ("all", "hybrid", "council") and self.council_dir.is_dir():
            for md in sorted(self.council_dir.glob("council-*.md")):
                if md.is_file():
                    seats.append(_parse_council_doc(md))

        if src in ("all", "hybrid", "roast", "roast_room") and self.roast_brains_dir.is_dir():
            for md in sorted(self.roast_brains_dir.glob("*.md")):
                if md.is_file():
                    seats.append(_parse_roast_doc(md))

        return seats

    @staticmethod
    def _normalize_options(options: Optional[Dict[str, str] | Sequence[str] | str]) -> Dict[str, str]:
        if options is None:
            return {
                "A": "Execute the primary proposed path now with explicit done-test",
                "B": "Run a smaller 14-day reversible proof experiment first",
                "C": "Defer or kill the proposal and reallocate capacity",
            }
        if isinstance(options, dict):
            normalized = {str(k).strip().upper(): str(v).strip() for k, v in options.items() if str(k).strip()}
            if not normalized:
                raise ValueError("options dict cannot be empty")
            return normalized
        if isinstance(options, str):
            raw_parts = [p.strip() for p in options.split("|") if p.strip()]
            out: Dict[str, str] = {}
            letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
            for idx, part in enumerate(raw_parts):
                if ":" in part and len(part.split(":", 1)[0].strip()) == 1:
                    k, v = part.split(":", 1)
                    out[k.strip().upper()] = v.strip()
                else:
                    out[letters[idx]] = part
            if not out:
                raise ValueError("options string produced zero options")
            return out
        out_seq: Dict[str, str] = {}
        letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        for idx, val in enumerate(options):
            out_seq[letters[idx]] = str(val).strip()
        if not out_seq:
            raise ValueError("options sequence cannot be empty")
        return out_seq

    def build_redteam_brief(
        self,
        question: str,
        options: Optional[Dict[str, str] | Sequence[str] | str] = None,
        mode: str = "hybrid",
        seats: Optional[Sequence[str]] = None,
        constraints: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        """Compile a frozen independent brief packet for parallel `/swarm` subagent fan-out.

        Never fabricates advisor responses: every seat entry carries its verified document
        path, SHA-256 doc ID, and an independent zero-anchoring subagent prompt.
        """
        clean_q = (question or "").strip()
        if not clean_q:
            raise ValueError("question must be non-empty")
        norm_mode = (mode or "hybrid").strip().lower()
        if norm_mode not in self.VALID_MODES:
            raise ValueError(f"mode must be one of {self.VALID_MODES}, got {norm_mode!r}")

        norm_options = self._normalize_options(options)
        norm_constraints = [str(c).strip() for c in (constraints or []) if str(c).strip()]

        if norm_mode == "council":
            pool = self.list_seats(source="council")
        elif norm_mode == "roast":
            pool = self.list_seats(source="roast_room")
        else:
            pool = self.list_seats(source="all")

        if seats:
            wanted = {s.strip().lower() for s in seats if s.strip()}
            selected = [
                s
                for s in pool
                if s["seat_id"].lower() in wanted
                or s["seat_key"].lower() in wanted
                or s["name"].lower() in wanted
            ]
            if not selected:
                raise ValueError(f"none of requested seats {sorted(wanted)} matched available seats in mode={norm_mode}")
        else:
            selected = pool

        # Enforce RIG rule: "A council seat loads a document, not a persona: no doc id behind it, no seat."
        for s in selected:
            if not s.get("doc_path") or not Path(s["doc_path"]).is_file() or not s.get("doc_sha256"):
                raise ValueError(f"seat {s.get('seat_id')} missing verified backing document")

        frozen_brief = {
            "question": clean_q,
            "options": norm_options,
            "constraints": norm_constraints,
            "scoring_scale": "0.0 to 10.0 per option (preference strength, never invented probability)",
        }
        brief_hash = sha256_hex(canonical_json(frozen_brief))
        run_id = f"council-{utc_now_iso().replace(':', '').replace('-', '')}-{brief_hash[:8]}"

        options_block = "\n".join(f"  - {k}: {v}" for k, v in norm_options.items())
        constraints_block = (
            "\n".join(f"  - {c}" for c in norm_constraints)
            if norm_constraints
            else "  - Inward deliberation only; never invent benchmarks, quotes, or numbers."
        )

        seat_prompts: List[Dict[str, Any]] = []
        for s in selected:
            prompt_text = (
                f"INDEPENDENT ADVISOR DELIBERATION — {s['name']} ({s['seat_id']})\n"
                f"1. Read your canonical advisor document FIRST: {s['doc_path']} (sha256={s['doc_sha256'][:12]}).\n"
                f"2. Apply your signature lens: {s['signature_lens']}\n"
                f"3. Evaluate the frozen brief independently (zero anchoring on other seats):\n"
                f"   QUESTION: {clean_q}\n"
                f"   OPTIONS:\n{options_block}\n"
                f"   CONSTRAINTS:\n{constraints_block}\n"
                f"4. Return STRICT JSON with keys: "
                f'{{"seat": "{s["seat_key"]}", "seat_id": "{s["seat_id"]}", "name": "{s["name"]}", '
                f'"pick": "<one of {list(norm_options.keys())}>", "score": <0..10>, '
                f'"final": {{{", ".join(f"{json.dumps(k)}: <0..10>" for k in norm_options.keys())}}}, '
                f'"reason": "<concise grounded argument>", "kill_risk": "<what would falsify this pick>"}}.'
            )
            seat_prompts.append(
                {
                    "seat_id": s["seat_id"],
                    "seat": s["seat_key"],
                    "name": s["name"],
                    "source": s["source"],
                    "doc_path": s["doc_path"],
                    "doc_sha256": s["doc_sha256"],
                    "signature_lens": s["signature_lens"],
                    "subagent_prompt": prompt_text,
                }
            )

        return {
            "run_id": run_id,
            "created_at": utc_now_iso(),
            "mode": norm_mode,
            "brief_sha256": brief_hash,
            "frozen_brief": frozen_brief,
            "seat_count": len(seat_prompts),
            "seat_prompts": seat_prompts,
        }

    def tally_verdict(
        self,
        run_id: str,
        question: str,
        votes: Sequence[Dict[str, Any]],
        recommendation: str,
        strongest_dissent: str,
        next_step: str,
        stop_criterion: str,
        mode: str = "roast",
        allowed_options: Optional[Sequence[str]] = None,
        output_final_json_path: Optional[str | Path] = None,
    ) -> Dict[str, Any]:
        """Validate independent advisor votes, compute unweighted means, save verdict, and emit Roast-Room JSON."""
        if not votes:
            raise ValueError("votes cannot be empty")
        if not (recommendation or "").strip():
            raise ValueError("recommendation is required")
        if not (strongest_dissent or "").strip():
            raise ValueError("strongest_dissent is required and must be preserved")
        if not (next_step or "").strip():
            raise ValueError("next_step is required")
        if not (stop_criterion or "").strip():
            raise ValueError("stop_criterion is required")

        legal_opts = tuple(str(k).strip().upper() for k in (allowed_options or ("A", "B", "C", "D")))
        if not legal_opts:
            raise ValueError("allowed_options cannot be empty")

        seen_seats = set()
        normalized_advisors: List[Dict[str, Any]] = []
        vote_counts: Dict[str, int] = {k: 0 for k in legal_opts}
        option_score_lists: Dict[str, List[float]] = {k: [] for k in legal_opts}

        for idx, raw_vote in enumerate(votes):
            seat_key = str(raw_vote.get("seat") or raw_vote.get("seat_id") or "").strip()
            if not seat_key:
                raise ValueError(f"vote[{idx}] missing seat identifier")
            if seat_key in seen_seats:
                raise ValueError(f"duplicate seat detected in votes: {seat_key!r}")
            seen_seats.add(seat_key)

            pick = str(raw_vote.get("pick") or "").strip().upper()
            if pick not in legal_opts:
                raise ValueError(f"vote[{idx}] ({seat_key}) pick {pick!r} not in allowed options {legal_opts}")

            final_map_raw = raw_vote.get("final")
            final_scores: Dict[str, float] = {}
            if isinstance(final_map_raw, dict):
                for opt_k, val in final_map_raw.items():
                    norm_k = str(opt_k).strip().upper()
                    if norm_k not in legal_opts:
                        raise ValueError(f"vote[{idx}] ({seat_key}) has illegal option key {norm_k!r} in final scores")
                    if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(float(val)):
                        raise ValueError(f"vote[{idx}] ({seat_key}) non-numeric score for {norm_k}")
                    fval = float(val)
                    if fval < 0.0 or fval > 10.0:
                        raise ValueError(f"vote[{idx}] ({seat_key}) score {fval} for {norm_k} out of [0, 10]")
                    final_scores[norm_k] = round(fval, 2)

            raw_score = raw_vote.get("score", final_scores.get(pick))
            if isinstance(raw_score, bool) or not isinstance(raw_score, (int, float)) or not math.isfinite(float(raw_score)):
                raise ValueError(f"vote[{idx}] ({seat_key}) missing valid numeric score")
            pick_score = round(float(raw_score), 2)
            if pick_score < 0.0 or pick_score > 10.0:
                raise ValueError(f"vote[{idx}] ({seat_key}) score {pick_score} out of [0, 10]")

            if pick not in final_scores:
                final_scores[pick] = pick_score

            reason = str(raw_vote.get("reason") or "").strip()
            if not reason:
                raise ValueError(f"vote[{idx}] ({seat_key}) reason must be non-empty")

            vote_counts[pick] += 1
            for k, v in final_scores.items():
                option_score_lists[k].append(v)

            normalized_advisors.append(
                {
                    "seat": seat_key,
                    "name": str(raw_vote.get("name") or ROAST_DISPLAY_NAMES.get(seat_key, seat_key)),
                    "pick": pick,
                    "score": pick_score,
                    "final": final_scores,
                    "reason": reason,
                }
            )

        unweighted_means: Dict[str, Optional[float]] = {}
        for k in legal_opts:
            vals = option_score_lists[k]
            unweighted_means[k] = round(sum(vals) / len(vals), 3) if vals else None

        winning_option = max(
            legal_opts,
            key=lambda k: (vote_counts[k], unweighted_means[k] if unweighted_means[k] is not None else -1.0),
        )

        verdict_panel_text = (
            f"RECOMMENDATION: {recommendation.strip()}\n"
            f"WINNING OPTION: {winning_option} ({vote_counts[winning_option]}/{len(normalized_advisors)} votes)\n"
            f"STRONGEST DISSENT: {strongest_dissent.strip()}\n"
            f"NEXT REVERSIBLE STEP: {next_step.strip()}\n"
            f"STOP CRITERION: {stop_criterion.strip()}"
        )

        scores_summary = {
            "winning_option": winning_option,
            "vote_counts": vote_counts,
            "unweighted_mean_scores": unweighted_means,
            "next_step": next_step.strip(),
            "stop_criterion": stop_criterion.strip(),
        }

        saved = self.state.save_council_verdict(
            run_id=run_id,
            mode=mode,
            question=question,
            recommendation=recommendation.strip(),
            dissent=strongest_dissent.strip(),
            scores=scores_summary,
            seats=normalized_advisors,
        )

        # Compatible with /Users/rig128gb/.aside/u/0/skill-library/roast-room/scripts/render-room.mjs
        final_json = {
            "run_id": run_id,
            "mode": mode,
            "question": question,
            "advisors": normalized_advisors,
            "seats": normalized_advisors,
            "verdict": verdict_panel_text,
            "recommendation": recommendation.strip(),
            "strongest_dissent": strongest_dissent.strip(),
            "next_step": next_step.strip(),
            "stop_criterion": stop_criterion.strip(),
            "vote_counts": vote_counts,
            "unweighted_mean_scores": unweighted_means,
            "winning_option": winning_option,
            "db_verdict_id": saved["id"],
        }

        if output_final_json_path is not None:
            out_path = Path(output_final_json_path).expanduser().resolve()
            out_path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(prefix=".final-verdict.", suffix=".tmp", dir=str(out_path.parent))
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    fh.write(json.dumps(final_json, indent=2, ensure_ascii=False) + "\n")
                    fh.flush()
                    os.fsync(fh.fileno())
                os.replace(tmp_name, str(out_path))
            except Exception:
                if os.path.exists(tmp_name):
                    try:
                        os.unlink(tmp_name)
                    except OSError:
                        pass
                raise

        return final_json
