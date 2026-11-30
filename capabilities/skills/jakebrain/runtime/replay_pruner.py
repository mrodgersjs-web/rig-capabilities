"""JakeBrain v60 frozen replay, evidence-based subtraction, and connector policy.

Pruning is a review queue, not a destructive executor. Outcome metadata records
per-decision attribution as heuristic_ids/tool_ids/seat_ids lists. An explicit
empty list means tracked but unused; an absent list means unknown, not zero.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import os
import sqlite3
import tempfile
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any

DEFAULT_CONNECTOR_POLICY = {
    "active_sales_connectors": ["scraper", "recall", "consensus", "notebooklm", "sec_edgar", "github"],
    "on_demand_parked_connectors": ["arxiv", "pubmed", "openalex", "gutenberg", "openlibrary",
                                    "semanticscholar", "crossref", "wikipedia", "worldbank", "fred", "datagov"],
}
_SALES = frozenset(DEFAULT_CONNECTOR_POLICY["active_sales_connectors"])
_CONNECTORS = _SALES | frozenset(DEFAULT_CONNECTOR_POLICY["on_demand_parked_connectors"])
_SKILL = Path(__file__).resolve().parent.parent
_SCHEMA = """
CREATE TABLE IF NOT EXISTS replay_baselines (
    baseline_id TEXT PRIMARY KEY, name TEXT NOT NULL, action_class TEXT,
    created_at TEXT NOT NULL, sha256 TEXT NOT NULL, snapshot_json TEXT NOT NULL,
    baseline_bss REAL, row_count INTEGER NOT NULL
);
CREATE TRIGGER IF NOT EXISTS replay_baselines_no_update BEFORE UPDATE ON replay_baselines
BEGIN SELECT RAISE(ABORT, 'frozen replay baseline'); END;
CREATE TRIGGER IF NOT EXISTS replay_baselines_no_delete BEFORE DELETE ON replay_baselines
BEGIN SELECT RAISE(ABORT, 'frozen replay baseline'); END;
CREATE TRIGGER IF NOT EXISTS replay_baselines_no_replace BEFORE INSERT ON replay_baselines
WHEN EXISTS (SELECT 1 FROM replay_baselines WHERE baseline_id = NEW.baseline_id)
BEGIN SELECT RAISE(ABORT, 'frozen replay baseline'); END;
CREATE TABLE IF NOT EXISTS proposed_changes (
    change_id TEXT PRIMARY KEY, target_type TEXT NOT NULL, target_id TEXT NOT NULL,
    description TEXT NOT NULL, cited_miss_ids_json TEXT NOT NULL,
    action_class TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS prune_audits (
    audit_id TEXT PRIMARY KEY, created_at TEXT NOT NULL, window_days INTEGER NOT NULL,
    min_rows INTEGER NOT NULL, dry_run INTEGER NOT NULL, status TEXT NOT NULL,
    plan_sha256 TEXT NOT NULL, report_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS replay_connector_policy (
    singleton INTEGER PRIMARY KEY CHECK (singleton = 1), policy_json TEXT NOT NULL
);
"""


def _json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _number(value: Any) -> bool:
    if type(value) is int:
        return True
    return type(value) is float and math.isfinite(value)


def _prob(value: Any) -> bool:
    return _number(value) and 0 <= value <= 1


def _labeled(row: dict) -> bool:
    return row.get("outcome") in (0, 1)


def _miss(row: dict) -> bool:
    if not _labeled(row):
        return False
    skill_delta, p_jake = row.get("skill_delta"), row.get("p_jake")
    return (_number(skill_delta) and skill_delta < 0) or (
        row["outcome"] == 0 and _prob(p_jake) and p_jake > 0.5
    )


def _timestamp(value: Any) -> dt.datetime | None:
    try:
        parsed = dt.datetime.fromisoformat(value)
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=dt.timezone.utc)
    except (TypeError, ValueError):
        return None


def _metadata(row: dict) -> dict:
    try:
        value = json.loads(row.get("metadata_json") or "{}")
        return value if isinstance(value, dict) else {}
    except (TypeError, ValueError):
        return {}


class ReplayPruner:
    def __init__(self, state: Any, heuristics_path: str | Path | None = None,
                 policy_path: str | Path | None = None):
        self.state = state
        self.heuristics_path = Path(heuristics_path or _SKILL / "rules/learned-heuristics.json")
        self.policy_path = Path(policy_path) if policy_path is not None else None
        self.conn = state.connect()
        self.conn.executescript(_SCHEMA)

    def _rows(self, table: str) -> list[dict] | None:
        if table not in ("outcome_ledger", "gate_d_diffs"):
            raise ValueError("unsupported source table")
        if not self.conn.execute(f"PRAGMA table_info({table})").fetchone():
            return None
        cur = self.conn.execute(f"SELECT * FROM {table}")
        fields = [col[0] for col in cur.description]
        return [dict(zip(fields, row)) for row in cur]

    def freeze_baseline(self, name: str, action_class: str | None = None) -> dict:
        rows = self._rows("outcome_ledger")
        if rows is None:
            return {"ok": False, "reason": "outcome_ledger unavailable"}
        items = [row for row in rows if _labeled(row) and
                 (action_class is None or row.get("action_class") == action_class)]
        if not items:
            return {"ok": False, "reason": "no resolved decisions"}
        if any(not isinstance(row.get("decision_id"), str) or not row["decision_id"] or
               not _prob(row.get("p_jake")) or not _prob(row.get("p_twin")) for row in items):
            return {"ok": False, "reason": "resolved rows missing valid IDs or probabilities"}
        if len({row["decision_id"] for row in items}) != len(items):
            return {"ok": False, "reason": "duplicate decision IDs"}
        items.sort(key=lambda row: row["decision_id"])
        ref = math.fsum((row["p_twin"] - row["outcome"]) ** 2 for row in items)
        jake = math.fsum((row["p_jake"] - row["outcome"]) ** 2 for row in items)
        # BSS = 1 - BS(model) / BS(twin). Row count cancels out on a common cohort.
        baseline_bss = 1 - jake / ref if ref else None
        if baseline_bss is not None and not math.isfinite(baseline_bss):
            return {"ok": False, "reason": "baseline BSS out of range"}
        try:
            snapshot = _json({"action_class": action_class, "items": items, "baseline_bss": baseline_bss,
                              "reference_sq_error": ref})
        except (ValueError, TypeError):
            return {"ok": False, "reason": "resolved rows are not canonically serializable"}
        baseline_id, digest = uuid.uuid4().hex, _hash(snapshot)
        with self.conn:
            self.conn.execute("INSERT INTO replay_baselines VALUES (?,?,?,?,?,?,?,?)",
                              (baseline_id, name, action_class, _now().isoformat(), digest,
                               snapshot, baseline_bss, len(items)))
        return {"ok": True, "baseline_id": baseline_id, "sha256": digest,
                "baseline_bss": baseline_bss, "row_count": len(items),
                **({"reason": "perfect twin; BSS undefined"} if not ref else {})}

    def propose_change(self, target_type: str, target_id: str, description: str,
                       cited_miss_ids: list[str], action_class: str) -> dict:
        def reject(reason: str) -> dict:
            return {"ok": False, "status": "REJECTED", "reason": reason, "change_id": None}

        if not all(isinstance(value, str) and value.strip()
                   for value in (target_type, target_id, description, action_class)):
            return reject("target, description, and action class are required")
        if (not isinstance(cited_miss_ids, list) or
                any(not isinstance(item, str) or not item.strip() for item in cited_miss_ids) or
                len(set(cited_miss_ids)) < 2):
            return reject("two distinct labeled miss IDs required")
        ledger = {row["decision_id"]: row for row in (self._rows("outcome_ledger") or [])
                  if row.get("decision_id")}
        diffs = {row["draft_id"]: row for row in (self._rows("gate_d_diffs") or []) if row.get("draft_id")}
        decisions = set()
        for miss_id in cited_miss_ids:
            row, diff = ledger.get(miss_id), diffs.get(miss_id)
            if row is not None and diff is not None:
                return reject(f"ambiguous miss ID: {miss_id}")
            if row is not None and _miss(row):
                decision_id = miss_id
            elif diff is not None and diff.get("approved") == 0 and str(diff.get("rejection_reason_tag") or "").strip():
                decision_id = diff.get("decision_id") or miss_id
                row = ledger.get(decision_id)
            else:
                return reject(f"not a labeled miss: {miss_id}")
            if row and row.get("action_class") not in (None, action_class):
                return reject(f"miss action class differs: {miss_id}")
            decisions.add(decision_id)
        if len(decisions) < 2:
            return reject("citations refer to fewer than two independent decisions")
        change_id = uuid.uuid4().hex
        with self.conn:
            self.conn.execute("INSERT INTO proposed_changes VALUES (?,?,?,?,?,?,?,?)",
                              (change_id, target_type, target_id, description, _json(cited_miss_ids),
                               action_class, "STAGED", _now().isoformat()))
        return {"ok": True, "status": "STAGED", "reason": "two independent labeled misses verified",
                "change_id": change_id}

    def evaluate_replay(self, baseline_id: str, candidate_predictions: dict[str, float]) -> dict:
        def reject(reason: str, baseline_bss: float | None = None) -> dict:
            return {"ok": False, "reason": reason, "baseline_bss": baseline_bss,
                    "candidate_bss": None, "delta_bss": None, "passed": False}

        row = self.conn.execute("SELECT sha256,snapshot_json FROM replay_baselines WHERE baseline_id=?",
                                (baseline_id,)).fetchone()
        if row is None:
            return reject("baseline not found")
        digest, payload = row
        if _hash(payload) != digest:
            return reject("frozen baseline digest mismatch")
        frozen = json.loads(payload)
        base, ref = frozen["baseline_bss"], frozen["reference_sq_error"]
        if not ref:
            return reject("perfect twin; BSS undefined")
        items = frozen["items"]
        if not isinstance(candidate_predictions, dict) or any(
            not _prob(candidate_predictions.get(item["decision_id"])) for item in items
        ):
            return reject("every baseline ID requires a finite probability in [0, 1]", base)
        errors = math.fsum((candidate_predictions[item["decision_id"]] - item["outcome"]) ** 2
                           for item in items)
        candidate = 1 - errors / ref
        delta = candidate - base
        if not math.isfinite(candidate) or not math.isfinite(delta):
            return reject("candidate BSS out of range", base)
        return {"ok": True, "baseline_bss": base, "candidate_bss": candidate,
                "delta_bss": delta, "passed": candidate > base and candidate > 0}

    def _heuristics(self) -> tuple[list[str], str]:
        raw = self.heuristics_path.read_bytes()
        doc = json.loads(raw)
        rows = doc["heuristics"] if isinstance(doc, dict) else doc
        if not isinstance(rows, list) or any(not isinstance(row, dict) or
                                              not isinstance(row.get("id"), str) or not row["id"] for row in rows):
            raise ValueError("invalid heuristic inventory")
        active = sorted({row["id"] for row in rows if row.get("active", True) and row.get("enabled", True)
                         and row.get("status") not in ("inactive", "parked", "retired", "disabled")})
        return active, hashlib.sha256(raw).hexdigest()

    @staticmethod
    def _audit_inventory(ids: set[str], rows: list[dict], field: str, min_rows: int) -> dict:
        uses: dict[str, list[dict]] = {item: [] for item in sorted(ids)}
        complete = 0
        unknown = 0
        for row in rows:
            attributions = _metadata(row).get(field)
            if not isinstance(attributions, list) or any(not isinstance(item, str) or not item for item in attributions):
                unknown += 1
                continue
            complete += _labeled(row)
            for item in set(attributions) & ids:
                uses[item].append(row)
        candidates, resolved_uses, unscored = {}, {}, {}
        for item, used in uses.items():
            resolved = [row for row in used if _labeled(row)]
            deltas = [row["skill_delta"] for row in resolved if _number(row.get("skill_delta"))]
            resolved_uses[item] = len(resolved)
            unscored[item] = len(resolved) - len(deltas)
            if complete >= min_rows and unknown == 0 and not used:
                candidates[item] = "zero_usage"
            elif complete >= min_rows and unknown == 0 and deltas and not unscored[item] and math.fsum(deltas) < 0:
                candidates[item] = "negative_skill_delta"
        return {"candidates": candidates, "used": {key: len(value) for key, value in uses.items()},
                "resolved_uses": resolved_uses, "unscored_uses": unscored,
                "resolved_attributed_rows": complete, "unknown_usage_rows": unknown}

    def audit_prune(self, window_days: int = 30, min_rows: int = 10, *, apply: bool = False,
                    review_id: str | None = None, tool_ids: list[str] | None = None,
                    seat_ids: list[str] | None = None) -> dict:
        """Persist candidates or approve an unchanged reviewed plan; never remove inventory."""
        if type(window_days) is not int or type(min_rows) is not int or min(window_days, min_rows) < 1:
            raise ValueError("window_days and min_rows must be positive integers")
        try:
            heuristics, heuristics_sha256 = self._heuristics()
        except (OSError, ValueError, KeyError, TypeError) as exc:
            return {"ok": False, "dry_run": not apply, "reason": f"heuristic inventory unavailable: {exc}"}
        if tool_ids is None:
            tool_ids = getattr(self.state, "list_mcp_tool_ids", lambda: None)()
        if seat_ids is None:
            if __package__:
                from .council_swarm import CouncilSwarm
            else:
                from council_swarm import CouncilSwarm
            seats = CouncilSwarm(self.state).list_seats("council")
            seat_ids = [seat["seat_id"] for seat in seats] if seats else None
        source = self._rows("outcome_ledger")
        now = _now()
        cutoff = now - dt.timedelta(days=window_days)
        recent = [row for row in source or [] if (ts := _timestamp(row.get("created_at") or row.get("resolved_at")))
                  is not None and cutoff <= ts <= now]
        undated = sum(_timestamp(row.get("created_at") or row.get("resolved_at")) is None for row in source or [])
        groups = {"heuristics": self._audit_inventory(set(heuristics), recent, "heuristic_ids", min_rows),
                  "tools": self._audit_inventory(set(tool_ids or []), recent, "tool_ids", min_rows),
                  "council": self._audit_inventory(set(seat_ids or []), recent, "seat_ids", min_rows)}
        if undated:
            for group in groups.values():
                group["candidates"] = {}
        h, t, c = (groups[key]["candidates"] for key in ("heuristics", "tools", "council"))
        gaps = ([] if source is not None else ["outcome_ledger unavailable"])
        if undated:
            gaps.append("outcome rows have invalid or missing timestamps")
        if tool_ids is None:
            gaps.append("MCP tool inventory unavailable")
        if seat_ids is None:
            gaps.append("Council seat inventory unavailable")
        for name, group in groups.items():
            if group["unknown_usage_rows"] or group["resolved_attributed_rows"] < min_rows:
                gaps.append(f"{name}: insufficient complete attributed outcomes")
            if any(group["unscored_uses"].values()):
                gaps.append(f"{name}: resolved uses missing skill_delta")
        plan = {"window_days": window_days, "min_rows": min_rows, "groups": groups,
                "gaps": gaps, "connector_policy": self.get_connector_policy(),
                "heuristics_sha256": heuristics_sha256,
                "evidence_sha256": _hash(_json(sorted(_json(row) for row in recent)))}
        digest = _hash(_json(plan))
        status = "STAGED_FOR_REVIEW" if h or t or c else "NO_CANDIDATES"
        with self.conn:
            if apply:
                accepted = self.conn.execute(
                    "SELECT 1 FROM prune_audits WHERE audit_id=? AND dry_run=1 AND status=? AND plan_sha256=?",
                    (review_id, "STAGED_FOR_REVIEW", digest),
                ).fetchone()
                if not accepted:
                    return {"ok": False, "dry_run": False, "reason": "unchanged staged review ID required"}
                status = "APPROVED_FOR_RETIREMENT"
            audit_id = uuid.uuid4().hex
            report = {"ok": True, "window_days": window_days, "heuristics_total": len(heuristics),
                      "heuristics_keep": len(heuristics) - len(h), "heuristics_prune_candidates": list(h),
                      "tools_zero_outcome": [item for item, resolved in groups["tools"]["resolved_uses"].items()
                                             if resolved == 0 and not undated and
                                             groups["tools"]["resolved_attributed_rows"] >= min_rows and
                                             not groups["tools"]["unknown_usage_rows"]],
                      "tools_prune_candidates": list(t), "council_prune_candidates": list(c),
                      "council_mode": "1_adversary_pass", "connector_policy": plan["connector_policy"],
                      "dry_run": not apply, "gaps": gaps, "audit_id": audit_id, "review_id": review_id,
                      "status": status, "evidence": groups, "plan_sha256": digest}
            self.conn.execute("INSERT INTO prune_audits VALUES (?,?,?,?,?,?,?,?)",
                              (audit_id, now.isoformat(), window_days, min_rows, int(not apply), status,
                               digest, _json(report)))
        return report

    def get_connector_policy(self) -> dict:
        if self.policy_path is not None:
            try:
                raw = self.policy_path.read_text(encoding="utf-8")
            except FileNotFoundError:
                raw = None
        else:
            row = self.conn.execute("SELECT policy_json FROM replay_connector_policy WHERE singleton=1").fetchone()
            raw = row[0] if row is not None else None
        policy = json.loads(raw) if raw is not None else DEFAULT_CONNECTOR_POLICY
        if not isinstance(policy, dict) or set(policy) != set(DEFAULT_CONNECTOR_POLICY):
            raise ValueError("invalid connector policy")
        active, parked = policy["active_sales_connectors"], policy["on_demand_parked_connectors"]
        if (not all(isinstance(group, list) and all(isinstance(item, str) for item in group)
                    for group in (active, parked)) or len(active) + len(parked) != len(_CONNECTORS) or
                set(active) | set(parked) != _CONNECTORS or not _SALES <= set(active)):
            raise ValueError("invalid connector partition or parked sales connector")
        return {key: list(value) for key, value in policy.items()}

    @contextmanager
    def _policy_write(self):
        self.conn.execute("SAVEPOINT replay_policy_write")
        try:
            yield
        except BaseException:
            self.conn.execute("ROLLBACK TO replay_policy_write")
            raise
        finally:
            self.conn.execute("RELEASE replay_policy_write")

    def set_connector_mode(self, connector: str, mode: str) -> dict:
        if not isinstance(connector, str) or connector not in _CONNECTORS or mode not in ("active", "on_demand"):
            return {"ok": False, "reason": "unknown connector or mode"}
        if connector in _SALES and mode == "on_demand":
            return {"ok": False, "reason": "sales-critical connector must remain active"}
        with self._policy_write():
            # Acquire the SQLite writer lock before reading; the engine uses autocommit.
            self.conn.execute("INSERT OR IGNORE INTO replay_connector_policy VALUES (1,?)",
                              (_json(DEFAULT_CONNECTOR_POLICY),))
            policy = self.get_connector_policy()
            key = "active_sales_connectors" if mode == "active" else "on_demand_parked_connectors"
            for name, values in policy.items():
                if name == key and connector not in values:
                    values.append(connector)
                elif name != key and connector in values:
                    values.remove(connector)
            if self.policy_path is None:
                self.conn.execute("UPDATE replay_connector_policy SET policy_json=? WHERE singleton=1", (_json(policy),))
            else:
                self.policy_path.parent.mkdir(parents=True, exist_ok=True)
                fd, tmp = tempfile.mkstemp(dir=self.policy_path.parent)
                try:
                    with os.fdopen(fd, "w", encoding="utf-8") as out:
                        out.write(_json(policy) + "\n")
                    os.replace(tmp, self.policy_path)
                finally:
                    Path(tmp).unlink(missing_ok=True)
        return {"ok": True, "connector": connector, "mode": mode, "connector_policy": policy}
