#!/usr/bin/env python3
"""JakeBrain Self-Learner: Postmortem Extraction, Atomic Heuristics & Stage-1 Ranking."""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_RUNTIME_DIR = Path(__file__).resolve().parent
if str(_RUNTIME_DIR) not in sys.path:
    sys.path.insert(0, str(_RUNTIME_DIR))

from state_engine import DEFAULT_DATA_DIR, JakeBrainState, sha256_hex, utc_now_iso  # noqa: E402

CANONICAL_RULES_PATH = Path("/Users/rig128gb/.aside/u/0/skills/user/jakebrain/rules/learned-heuristics.json")

REQUIRED_HEURISTIC_FIELDS = (
    "id",
    "category",
    "trigger_pattern",
    "rule_text",
    "source",
    "score",
    "hits",
    "created_at",
    "last_applied",
)


def resolve_rules_path(state: JakeBrainState, rules_path: Optional[str | Path] = None) -> Path:
    """Resolve active rules JSON path.

    In production (default data dir), reads/writes CANONICAL_RULES_PATH directly.
    When JAKEBRAIN_DATA_DIR points to an isolated test directory and JAKEBRAIN_RULES_PATH
    is not set, seeds `<data_dir>/rules/learned-heuristics.json` from CANONICAL_RULES_PATH
    so unit tests inherit all 12 real rules without mutating the live repo copy.
    """
    if rules_path is not None:
        return Path(rules_path).expanduser().resolve()
    env_rules = os.environ.get("JAKEBRAIN_RULES_PATH", "").strip()
    if env_rules:
        return Path(env_rules).expanduser().resolve()
    default_data = Path(DEFAULT_DATA_DIR).resolve()
    if state.data_dir.resolve() != default_data:
        isolated = state.data_dir / "rules" / "learned-heuristics.json"
        if not isolated.exists() and CANONICAL_RULES_PATH.exists():
            isolated.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(str(CANONICAL_RULES_PATH), str(isolated))
        return isolated
    return CANONICAL_RULES_PATH


class SelfLearner:
    """Extracts operational lessons from corrections, errors, and failures."""

    def __init__(
        self,
        state: JakeBrainState,
        rules_path: Optional[str | Path] = None,
    ) -> None:
        self.state = state
        self.rules_path = resolve_rules_path(state, rules_path)
        self.rules_path.parent.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Atomic JSON Persistence
    # ------------------------------------------------------------------
    def _read_document(self) -> Dict[str, Any]:
        if not self.rules_path.exists():
            return {
                "schema_version": "1.0",
                "updated_at": utc_now_iso(),
                "description": "JakeBrain learned operational heuristics.",
                "heuristics": [],
            }
        raw = json.loads(self.rules_path.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            return {
                "schema_version": "1.0",
                "updated_at": utc_now_iso(),
                "description": "JakeBrain learned operational heuristics.",
                "heuristics": raw,
            }
        if not isinstance(raw.get("heuristics"), list):
            raw["heuristics"] = []
        return raw

    def load_heuristics(self) -> List[Dict[str, Any]]:
        doc = self._read_document()
        return list(doc.get("heuristics", []))

    def save_heuristics(self, heuristics: List[Dict[str, Any]]) -> Path:
        """Persist heuristics JSON atomically via temp file + fsync + os.replace."""
        doc = self._read_document()
        doc["schema_version"] = str(doc.get("schema_version") or "1.0")
        doc["updated_at"] = utc_now_iso()
        doc["heuristics"] = heuristics

        serialized = json.dumps(doc, indent=2, ensure_ascii=False) + "\n"
        fd, tmp_name = tempfile.mkstemp(
            prefix=".learned-heuristics.",
            suffix=".tmp",
            dir=str(self.rules_path.parent),
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(serialized)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp_name, str(self.rules_path))
        except Exception:
            if os.path.exists(tmp_name):
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass
            raise
        return self.rules_path

    # ------------------------------------------------------------------
    # Signal Parsing (User Corrections, Tool Errors, Test Failures)
    # ------------------------------------------------------------------
    @staticmethod
    def _derive_trigger_pattern(text: str) -> str:
        stop_words = {
            "the", "and", "for", "with", "that", "this", "from", "into", "when",
            "never", "always", "must", "should", "dont", "not", "use", "only",
            "before", "after", "every", "was", "were", "have", "has", "had",
        }
        words = [
            w.lower()
            for w in re.findall(r"[A-Za-z0-9_-]{3,}", text)
            if w.lower() not in stop_words
        ]
        unique: List[str] = []
        for w in words:
            if w not in unique:
                unique.append(w)
            if len(unique) >= 6:
                break
        return "|".join(re.escape(w) for w in unique) if unique else "general"

    def parse_signal(self, kind: str, raw_text: str, source: str = "session") -> Dict[str, str]:
        """Parse raw correction, error, or failure text into structured fields."""
        clean = " ".join((raw_text or "").strip().split())
        norm_kind = (kind or "correction").strip().lower()

        if norm_kind == "correction":
            category = "user-correction"
            root_cause = f"Prior agent behavior diverged from explicit guidance ({source})"
            rule_text = clean if clean.endswith(".") else f"{clean}."
        elif norm_kind in ("error", "tool_error"):
            category = "tool-resilience"
            exc_match = re.search(r"([A-Za-z0-9_]+(?:Error|Exception)|exit code \d+)", clean)
            err_label = exc_match.group(1) if exc_match else "runtime tool error"
            root_cause = f"Unhandled {err_label}: {clean[:180]}"
            rule_text = f"Guard against {err_label} before execution ({clean[:160]})."
        else:
            category = "test-regression"
            root_cause = f"Automated verification failure: {clean[:180]}"
            rule_text = f"Verify invariant to prevent regression: {clean[:160]}."

        trigger = self._derive_trigger_pattern(clean)
        return {
            "kind": norm_kind,
            "category": category,
            "summary": clean[:240] or f"{norm_kind} recorded",
            "root_cause": root_cause,
            "rule_text": rule_text,
            "trigger_pattern": trigger,
            "source": source,
        }

    # ------------------------------------------------------------------
    # Postmortem Recording -> JSON Rules + Graveyard + Episodic Memory
    # ------------------------------------------------------------------
    def record_postmortem(
        self,
        kind: str,
        summary: str,
        root_cause: str,
        rule_text: str,
        source: str = "runtime",
        category: Optional[str] = None,
        trigger_pattern: Optional[str] = None,
        score: float = 0.88,
    ) -> Dict[str, Any]:
        """Persist a postmortem lesson to JSON heuristics, Graveyard, and Episodic memory."""
        now = utc_now_iso()
        norm_kind = (kind or "postmortem").strip().lower()
        clean_summary = summary.strip()
        clean_root = root_cause.strip()
        clean_rule = rule_text.strip()
        if not clean_summary or not clean_root or not clean_rule:
            raise ValueError("summary, root_cause, and rule_text must all be non-empty")

        cat = (category or "").strip() or (
            "user-correction"
            if norm_kind == "correction"
            else "tool-resilience"
            if norm_kind == "error"
            else "verification"
        )
        trig = (trigger_pattern or "").strip() or self._derive_trigger_pattern(f"{clean_summary} {clean_rule}")
        rule_id = "lh-" + sha256_hex(clean_rule.lower())[:12]

        heuristics = self.load_heuristics()
        matched_entry: Optional[Dict[str, Any]] = None
        for item in heuristics:
            if item.get("id") == rule_id or str(item.get("rule_text", "")).strip().lower() == clean_rule.lower():
                item["hits"] = int(item.get("hits", 1)) + 1
                item["score"] = round(min(1.0, max(float(item.get("score", 0.8)), float(score)) + 0.01), 4)
                item["last_applied"] = now
                if source:
                    item["source"] = source
                matched_entry = item
                break

        if matched_entry is None:
            matched_entry = {
                "id": rule_id,
                "category": cat,
                "trigger_pattern": trig,
                "rule_text": clean_rule,
                "source": source,
                "score": round(max(0.0, min(1.0, float(score))), 4),
                "hits": 1,
                "created_at": now,
                "last_applied": now,
            }
            heuristics.append(matched_entry)

        self.save_heuristics(heuristics)

        grave = self.state.record_graveyard(
            approach=clean_summary,
            failure_reason=f"[{norm_kind}] {clean_summary}",
            root_cause=clean_root,
            never_repeat_rule=clean_rule,
        )
        episode = self.state.record_episode(
            actor="SelfLearner",
            category=f"learn.{norm_kind}",
            summary=f"{clean_summary} -> {clean_rule}",
            payload={
                "heuristic_id": matched_entry["id"],
                "graveyard_fingerprint": grave["fingerprint"],
                "root_cause": clean_root,
                "source": source,
            },
            outcome_score=float(matched_entry["score"]),
            tags=[norm_kind, cat, "postmortem"],
        )
        self.state.append_event(
            "self_learner.postmortem_recorded",
            {
                "heuristic_id": matched_entry["id"],
                "kind": norm_kind,
                "graveyard_fingerprint": grave["fingerprint"],
                "episode_id": episode["id"],
            },
            actor="SelfLearner",
        )
        return {
            "heuristic": matched_entry,
            "graveyard": grave,
            "episode": episode,
            "rules_path": str(self.rules_path),
        }

    def ingest_correction(self, text: str, source: str = "user") -> Dict[str, Any]:
        parsed = self.parse_signal("correction", text, source=source)
        return self.record_postmortem(
            kind="correction",
            summary=parsed["summary"],
            root_cause=parsed["root_cause"],
            rule_text=parsed["rule_text"],
            source=source,
            category=parsed["category"],
            trigger_pattern=parsed["trigger_pattern"],
            score=0.95,
        )

    def ingest_tool_error(self, tool_name: str, error_text: str, approach: str = "") -> Dict[str, Any]:
        raw = f"{tool_name}: {error_text}" if not approach else f"{approach} ({tool_name}: {error_text})"
        parsed = self.parse_signal("error", raw, source=f"tool:{tool_name}")
        return self.record_postmortem(
            kind="error",
            summary=approach or f"{tool_name} failed: {error_text[:120]}",
            root_cause=parsed["root_cause"],
            rule_text=parsed["rule_text"],
            source=f"tool:{tool_name}",
            category=parsed["category"],
            trigger_pattern=parsed["trigger_pattern"],
            score=0.86,
        )

    def ingest_test_failure(self, test_name: str, failure_text: str) -> Dict[str, Any]:
        raw = f"{test_name}: {failure_text}"
        parsed = self.parse_signal("failure", raw, source=f"test:{test_name}")
        return self.record_postmortem(
            kind="failure",
            summary=f"Test {test_name} failed",
            root_cause=parsed["root_cause"],
            rule_text=parsed["rule_text"],
            source=f"test:{test_name}",
            category=parsed["category"],
            trigger_pattern=parsed["trigger_pattern"],
            score=0.90,
        )

    # ------------------------------------------------------------------
    # Stage-1 Heuristic Ranking
    # ------------------------------------------------------------------
    def top_heuristics(self, query: str = "", limit: int = 8) -> List[Dict[str, Any]]:
        """Rank and return top learned heuristics for Stage-1 hydration."""
        heuristics = self.load_heuristics()
        q_clean = (query or "").strip().lower()
        q_tokens = [t for t in re.findall(r"[a-z0-9_-]{2,}", q_clean)]

        scored: List[Tuple[float, Dict[str, Any]]] = []
        for item in heuristics:
            base = float(item.get("score", 0.5)) + 0.04 * math.log1p(max(0, int(item.get("hits", 0))))
            relevance = 0.0
            if q_clean:
                trig = str(item.get("trigger_pattern", ""))
                if trig:
                    try:
                        matches = re.findall(trig, q_clean, flags=re.IGNORECASE)
                        if matches:
                            relevance += 1.5 + 0.25 * min(len(matches), 4)
                    except re.error:
                        for part in trig.lower().split("|"):
                            if part and part in q_clean:
                                relevance += 1.2
                haystack = " ".join(
                    [
                        str(item.get("id", "")),
                        str(item.get("category", "")),
                        str(item.get("rule_text", "")),
                    ]
                ).lower()
                for tok in q_tokens:
                    if tok in haystack:
                        relevance += 0.35

            total_rank = round(base + relevance, 5)
            enriched = dict(item)
            enriched["hydration_rank"] = total_rank
            scored.append((total_rank, enriched))

        scored.sort(key=lambda pair: (pair[0], pair[1].get("score", 0.0), pair[1].get("hits", 0)), reverse=True)
        return [entry for _, entry in scored[: max(1, int(limit))]]
