#!/usr/bin/env python3
"""JakeBrain v60 Era 1: Outcome Spine.

SQLite outcome-scoring spine on top of JakeBrainState's WAL database:
  * outcome_ledger   - every probabilistic claim Jake makes, later resolved 0/1.
  * gate_d_diffs     - exact-text diffs between Jake's draft and Mike's approved text.
  * adversary_checks - 1-Adversary pre-check log (failure prediction + kill condition).

Scoring:
  brier = (p - y)^2
  p_twin = Base-Rate Twin = Laplace-smoothed base rate of already-resolved outcomes
           in the same action_class (excluding the decision itself); 0.5 with no history.
  BSS = 1 - mean_brier_jake / mean_brier_twin   (positive = Jake beats the base-rate twin)

Inward only. Never sends, never bypasses Gate-D; it only records hashes and diffs.
"""
from __future__ import annotations

import datetime as dt
import difflib
import hashlib
import json
import sys
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

RUNTIME_DIR = Path(__file__).resolve().parent
if str(RUNTIME_DIR) not in sys.path:
    sys.path.insert(0, str(RUNTIME_DIR))

MIN_N_FOR_SIGNIFICANCE = 30

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS outcome_ledger (
    decision_id TEXT PRIMARY KEY,
    action_class TEXT,
    claim TEXT,
    p_jake REAL,
    p_twin REAL,
    deadline TEXT,
    resolution_source TEXT,
    outcome INTEGER,
    grader_id TEXT,
    brier_jake REAL,
    brier_twin REAL,
    skill_delta REAL,
    metadata_json TEXT,
    created_at TEXT,
    resolved_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_outcome_ledger_class ON outcome_ledger(action_class);
CREATE INDEX IF NOT EXISTS idx_outcome_ledger_outcome ON outcome_ledger(outcome);
CREATE TABLE IF NOT EXISTS gate_d_diffs (
    draft_id TEXT PRIMARY KEY,
    decision_id TEXT,
    jake_draft_hash TEXT,
    mike_exact_text_hash TEXT,
    edit_distance REAL,
    diff_patch TEXT,
    rejection_reason_tag TEXT,
    approved INTEGER,
    created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_gate_d_diffs_decision ON gate_d_diffs(decision_id);
CREATE TABLE IF NOT EXISTS adversary_checks (
    check_id TEXT PRIMARY KEY,
    decision_id TEXT,
    failure_prediction TEXT,
    kill_condition TEXT,
    confidence REAL,
    created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_adversary_checks_decision ON adversary_checks(decision_id);
"""


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _clamp_prob(p: float, name: str = "probability") -> float:
    try:
        v = float(p)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a number in [0,1], got {p!r}")
    if v != v or v < 0.0 or v > 1.0:
        raise ValueError(f"{name} must be within [0,1], got {p!r}")
    return v


def _parse_ts(value: str) -> Optional[dt.datetime]:
    """Parse ISO date/datetime into aware UTC datetime; None when unparseable."""
    if not value:
        return None
    s = str(value).strip()
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        d = dt.datetime.fromisoformat(s)
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(dt.timezone.utc)


def brier(p: float, y: int) -> float:
    """Brier score for one binary forecast: (p - y)^2."""
    return (float(p) - float(y)) ** 2


class OutcomeSpine:
    """Outcome ledger, Gate-D diff log and adversary pre-check log."""

    def __init__(self, state: Any) -> None:
        self.state = state
        self.ensure_schema()

    # ------------------------------------------------------------------
    def _conn(self):
        return self.state.connect()

    def ensure_schema(self) -> None:
        conn = self._conn()
        conn.executescript(SCHEMA_SQL)

    def _event(self, event_type: str, payload: Dict[str, Any]) -> None:
        self.state.append_event(event_type, payload, actor="Jake")

    @staticmethod
    def _row(row: Any) -> Dict[str, Any]:
        d = dict(row)
        if "metadata_json" in d:
            try:
                d["metadata"] = json.loads(d["metadata_json"] or "{}")
            except (TypeError, ValueError):
                d["metadata"] = {}
        return d

    # ------------------------------------------------------------------
    # Base-rate twin
    # ------------------------------------------------------------------
    def base_rate_twin(self, action_class: str, exclude_decision_id: Optional[str] = None) -> float:
        """Laplace-smoothed base rate of resolved outcomes in this action_class.

        (successes + 1) / (n + 2); 0.5 when there is no resolved history.
        """
        row = self._conn().execute(
            "SELECT COUNT(*) AS n, COALESCE(SUM(outcome),0) AS k FROM outcome_ledger "
            "WHERE action_class=? AND outcome IS NOT NULL AND decision_id != ?",
            (action_class, exclude_decision_id or ""),
        ).fetchone()
        n, k = int(row["n"]), int(row["k"])
        return (k + 1.0) / (n + 2.0)

    # ------------------------------------------------------------------
    # Predictions
    # ------------------------------------------------------------------
    def record_prediction(
        self,
        action_class: str,
        claim: str,
        p_jake: float,
        deadline: str,
        resolution_source: str = "manual",
        decision_id: Optional[str] = None,
        p_twin: Optional[float] = None,
        metadata: Optional[dict] = None,
    ) -> dict:
        if not str(action_class or "").strip():
            raise ValueError("action_class required")
        if not str(claim or "").strip():
            raise ValueError("claim required")
        p = _clamp_prob(p_jake, "p_jake")
        did = decision_id or f"dec_{uuid.uuid4().hex[:16]}"
        existing = self._conn().execute(
            "SELECT 1 FROM outcome_ledger WHERE decision_id=?", (did,)
        ).fetchone()
        if existing:
            raise ValueError(f"decision_id already exists: {did}")
        if p_twin is None:
            twin = self.base_rate_twin(action_class, exclude_decision_id=did)
            twin_source = "base_rate"
        else:
            twin = _clamp_prob(p_twin, "p_twin")
            twin_source = "supplied"
        meta = dict(metadata or {})
        meta.setdefault("p_twin_source", twin_source)
        now = _now()
        self._conn().execute(
            "INSERT INTO outcome_ledger (decision_id, action_class, claim, p_jake, p_twin, deadline, "
            "resolution_source, outcome, grader_id, brier_jake, brier_twin, skill_delta, metadata_json, "
            "created_at, resolved_at) VALUES (?,?,?,?,?,?,?,NULL,NULL,NULL,NULL,NULL,?,?,NULL)",
            (did, action_class, claim, p, twin, str(deadline or ""), resolution_source,
             json.dumps(meta, sort_keys=True, ensure_ascii=False, default=str), now),
        )
        self._event("outcome_spine.prediction_recorded", {
            "decision_id": did, "action_class": action_class, "p_jake": p, "p_twin": twin,
            "deadline": str(deadline or ""), "resolution_source": resolution_source,
        })
        return self.get_prediction(did)

    def register_prediction(self, *args: Any, **kwargs: Any) -> dict:
        """Alias of record_prediction for sibling-module compatibility."""
        return self.record_prediction(*args, **kwargs)

    def get_prediction(self, decision_id: str) -> dict:
        row = self._conn().execute(
            "SELECT * FROM outcome_ledger WHERE decision_id=?", (decision_id,)
        ).fetchone()
        if row is None:
            raise KeyError(f"unknown decision_id: {decision_id}")
        return self._row(row)

    def resolve_prediction(self, decision_id: str, outcome: int, grader_id: str = "mike", notes: str = "") -> dict:
        if outcome not in (0, 1):
            raise ValueError(f"outcome must be 0 or 1, got {outcome!r}")
        y = int(outcome)
        rec = self.get_prediction(decision_id)
        if rec["outcome"] is not None:
            raise ValueError(f"decision already resolved: {decision_id}")
        bj = brier(rec["p_jake"], y)
        bt = brier(rec["p_twin"], y)
        delta = bt - bj  # positive = Jake closer to truth than the twin
        meta = rec.get("metadata") or {}
        if notes:
            meta["resolution_notes"] = notes
        now = _now()
        self._conn().execute(
            "UPDATE outcome_ledger SET outcome=?, grader_id=?, brier_jake=?, brier_twin=?, skill_delta=?, "
            "metadata_json=?, resolved_at=? WHERE decision_id=?",
            (y, grader_id, bj, bt, delta,
             json.dumps(meta, sort_keys=True, ensure_ascii=False, default=str), now, decision_id),
        )
        self._event("outcome_spine.prediction_resolved", {
            "decision_id": decision_id, "outcome": y, "grader_id": grader_id,
            "brier_jake": bj, "brier_twin": bt, "skill_delta": delta,
        })
        return self.get_prediction(decision_id)

    # ------------------------------------------------------------------
    # Gate-D exact-text diffs
    # ------------------------------------------------------------------
    def record_gate_d_diff(
        self,
        decision_id: str,
        jake_draft: str,
        mike_exact_text: str,
        rejection_reason_tag: str = "",
        approved: bool = True,
    ) -> dict:
        jd, mt = str(jake_draft), str(mike_exact_text)
        ratio = difflib.SequenceMatcher(None, jd, mt).ratio()
        edit_distance = round(1.0 - ratio, 6)  # 0.0 identical .. 1.0 fully rewritten
        patch = "".join(difflib.unified_diff(
            jd.splitlines(keepends=True), mt.splitlines(keepends=True),
            fromfile="jake_draft", tofile="mike_exact_text", n=2,
        ))
        draft_id = f"gd_{uuid.uuid4().hex[:16]}"
        jh, mh = _sha256(jd), _sha256(mt)
        now = _now()
        self._conn().execute(
            "INSERT INTO gate_d_diffs (draft_id, decision_id, jake_draft_hash, mike_exact_text_hash, "
            "edit_distance, diff_patch, rejection_reason_tag, approved, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (draft_id, decision_id, jh, mh, edit_distance, patch,
             rejection_reason_tag or "", 1 if approved else 0, now),
        )
        self._event("outcome_spine.gate_d_diff", {
            "draft_id": draft_id, "decision_id": decision_id, "jake_draft_hash": jh,
            "mike_exact_text_hash": mh, "edit_distance": edit_distance,
            "rejection_reason_tag": rejection_reason_tag or "", "approved": bool(approved),
        })
        row = self._conn().execute("SELECT * FROM gate_d_diffs WHERE draft_id=?", (draft_id,)).fetchone()
        return dict(row)

    # ------------------------------------------------------------------
    # 1-Adversary pre-check
    # ------------------------------------------------------------------
    def record_adversary_check(
        self,
        decision_id: str,
        failure_prediction: str,
        kill_condition: str,
        confidence: float = 0.5,
    ) -> dict:
        conf = _clamp_prob(confidence, "confidence")
        if not str(failure_prediction or "").strip():
            raise ValueError("failure_prediction required")
        if not str(kill_condition or "").strip():
            raise ValueError("kill_condition required")
        check_id = f"adv_{uuid.uuid4().hex[:16]}"
        now = _now()
        self._conn().execute(
            "INSERT INTO adversary_checks (check_id, decision_id, failure_prediction, kill_condition, "
            "confidence, created_at) VALUES (?,?,?,?,?,?)",
            (check_id, decision_id, failure_prediction, kill_condition, conf, now),
        )
        self._event("outcome_spine.adversary_check", {
            "check_id": check_id, "decision_id": decision_id, "confidence": conf,
            "kill_condition": kill_condition,
        })
        row = self._conn().execute("SELECT * FROM adversary_checks WHERE check_id=?", (check_id,)).fetchone()
        return dict(row)

    # ------------------------------------------------------------------
    # Listing
    # ------------------------------------------------------------------
    def list_predictions(
        self, status: Optional[str] = None, action_class: Optional[str] = None, limit: int = 50
    ) -> List[dict]:
        """status: 'pending' | 'resolved' | None (all)."""
        sql = "SELECT * FROM outcome_ledger WHERE 1=1"
        args: List[Any] = []
        if status == "pending":
            sql += " AND outcome IS NULL"
        elif status == "resolved":
            sql += " AND outcome IS NOT NULL"
        elif status not in (None, "", "all"):
            raise ValueError(f"unknown status: {status!r}")
        if action_class:
            sql += " AND action_class=?"
            args.append(action_class)
        sql += " ORDER BY created_at DESC, rowid DESC LIMIT ?"
        args.append(int(limit))
        return [self._row(r) for r in self._conn().execute(sql, args).fetchall()]

    def list_overdue(self) -> List[dict]:
        """Pending predictions whose deadline has passed (unparseable deadlines are skipped)."""
        now = dt.datetime.now(dt.timezone.utc)
        out = []
        for rec in self.list_predictions(status="pending", limit=100000):
            d = _parse_ts(rec.get("deadline") or "")
            if d is not None and d < now:
                out.append(rec)
        out.sort(key=lambda r: r.get("deadline") or "")
        return out

    # ------------------------------------------------------------------
    # Scorecard
    # ------------------------------------------------------------------
    def scorecard(self, action_class: Optional[str] = None, days: Optional[int] = None) -> dict:
        where, args = "WHERE 1=1", []
        if action_class:
            where += " AND action_class=?"
            args.append(action_class)
        if days is not None:
            cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=int(days))).replace(
                microsecond=0).isoformat().replace("+00:00", "Z")
            where += " AND created_at >= ?"
            args.append(cutoff)
        conn = self._conn()
        n_pending = int(conn.execute(
            f"SELECT COUNT(*) FROM outcome_ledger {where} AND outcome IS NULL", args).fetchone()[0])
        agg = conn.execute(
            f"SELECT COUNT(*) AS n, AVG(brier_jake) AS bj, AVG(brier_twin) AS bt, AVG(outcome) AS base "
            f"FROM outcome_ledger {where} AND outcome IS NOT NULL", args).fetchone()
        n_resolved = int(agg["n"])
        mean_bj = float(agg["bj"]) if n_resolved else None
        mean_bt = float(agg["bt"]) if n_resolved else None
        bss: Optional[float] = None
        if n_resolved and mean_bt and mean_bt > 0:
            bss = 1.0 - mean_bj / mean_bt
        significant = n_resolved >= MIN_N_FOR_SIGNIFICANCE
        n_overdue = len(self.list_overdue()) if not action_class else sum(
            1 for r in self.list_overdue() if r["action_class"] == action_class)

        by_class = []
        for r in conn.execute(
            f"SELECT action_class, COUNT(*) AS n, AVG(brier_jake) AS bj, AVG(brier_twin) AS bt "
            f"FROM outcome_ledger {where} AND outcome IS NOT NULL GROUP BY action_class "
            f"ORDER BY action_class", args).fetchall():
            bt = float(r["bt"]) if r["bt"] is not None else None
            by_class.append({
                "action_class": r["action_class"], "n_resolved": int(r["n"]),
                "mean_brier_jake": float(r["bj"]), "mean_brier_twin": bt,
                "bss": (1.0 - float(r["bj"]) / bt) if bt else None,
                "significant": int(r["n"]) >= MIN_N_FOR_SIGNIFICANCE,
            })

        gd_args: List[Any] = []
        gd_sql = "SELECT COUNT(*) AS n, AVG(edit_distance) AS ed, COALESCE(SUM(approved),0) AS ap FROM gate_d_diffs"
        gd = conn.execute(gd_sql + (" WHERE created_at >= ?" if days is not None else ""),
                          [cutoff] if days is not None else []).fetchone()
        n_gd = int(gd["n"])
        adv_n = int(conn.execute("SELECT COUNT(*) FROM adversary_checks").fetchone()[0])

        if n_resolved == 0:
            verdict = "no resolved predictions yet; skill unmeasured"
        elif not significant:
            verdict = (f"n_resolved={n_resolved} < {MIN_N_FOR_SIGNIFICANCE}: directional only, "
                       f"NOT statistically significant")
        elif bss is not None and bss > 0:
            verdict = f"Jake beats base-rate twin (BSS={bss:.3f}, n_resolved={n_resolved})"
        else:
            verdict = f"Jake does NOT beat base-rate twin (BSS={bss}, n_resolved={n_resolved})"

        report = (f"BSS report | n_resolved={n_resolved} n_pending={n_pending} "
                  f"n_overdue={n_overdue} | mean_brier_jake={mean_bj} mean_brier_twin={mean_bt} "
                  f"BSS={bss} | significant={significant} | {verdict}")
        return {
            "action_class": action_class, "days": days,
            "n_resolved": n_resolved, "n_pending": n_pending, "n_overdue": n_overdue,
            "mean_brier_jake": mean_bj, "mean_brier_twin": mean_bt,
            "brier_skill_score": bss, "bss": bss,
            "base_rate_outcome": float(agg["base"]) if n_resolved else None,
            "significant": significant, "min_n_for_significance": MIN_N_FOR_SIGNIFICANCE,
            "verdict": verdict, "by_action_class": by_class,
            "gate_d": {
                "n_diffs": n_gd,
                "mean_edit_distance": float(gd["ed"]) if n_gd else None,
                "n_approved": int(gd["ap"]),
            },
            "adversary_checks": adv_n,
            "report": report,
        }


def main(argv: Optional[List[str]] = None) -> int:
    from state_engine import JakeBrainState
    argv = list(sys.argv[1:] if argv is None else argv)
    with JakeBrainState() as st:
        spine = OutcomeSpine(st)
        card = spine.scorecard(argv[0] if argv else None)
        print(card["report"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
