#!/usr/bin/env python3
"""JakeBrain MiroFish Prediction & Impact Verification Bridge (v60 slice 4/5).

Simulates how a proposed answer/offer/strategy will land, using live MiroFish
(REST, http://127.0.0.1:5001) when reachable, else a deterministic 5-stakeholder
local impact rehearsal. Every output is a SIMULATED_FORECAST, never real-world fact.
Stdlib only. Secrets from MiroFish's .env are checked for presence, never read out.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import sys
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib import error as urlerror
from urllib import request as urlrequest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from state_engine import JakeBrainState, canonical_json, utc_now_iso  # noqa: E402

EVIDENCE_CLASS = "SIMULATED_FORECAST"
MAX_ROUNDS_CAP = 20
DEFAULT_BACKEND = "http://127.0.0.1:5001"
DEFAULT_REPO = "/Users/rig128gb/Developer/MiroFish"
START_CMD = "python3 /Users/rig128gb/.aside/u/0/skill-library/mirofish/scripts/mirofish.py start"
SECRET_KEYS = ("ZEP_API_KEY", "LLM_API_KEY")

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS mirofish_simulations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sim_id TEXT UNIQUE NOT NULL,
    created_at TEXT NOT NULL,
    mode TEXT NOT NULL,
    evidence_class TEXT NOT NULL DEFAULT 'SIMULATED_FORECAST',
    title TEXT NOT NULL,
    seed_sha256 TEXT NOT NULL,
    seed_path TEXT NOT NULL DEFAULT '',
    max_rounds INTEGER NOT NULL DEFAULT 15,
    predicted_probability REAL NOT NULL,
    impact_score REAL NOT NULL,
    impact_verdict TEXT NOT NULL,
    result_json TEXT NOT NULL,
    mirofish_simulation_id TEXT NOT NULL DEFAULT '',
    outcome_decision_id TEXT NOT NULL DEFAULT '',
    actual_outcome INTEGER,
    calibration_error REAL,
    resolved_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_mirofish_created ON mirofish_simulations(created_at DESC);
"""

# Stakeholder lenses: (key, label, base weight, keyword signals that raise/lower reaction)
STAKEHOLDERS = [
    ("buyer_icp", "Buyer / ICP", 0.30),
    ("skeptic_veto", "Skeptic / Veto", 0.25),
    ("operator_delivery", "Operator / Delivery", 0.20),
    ("competitor", "Competitor", 0.10),
    ("gate_d_risk", "Gate-D / Risk", 0.15),
]
_PROOF = ("proof", "case study", "receipt", "guarantee", "pilot", "metric", "evidence", "result")
_CLEAR = ("price", "$", "deadline", "deliver", "scope", "within", "days", "weeks", "outcome")
_HYPE = ("revolutionary", "guaranteed", "10x", "100x", "game-changing", "unlock", "synergy", "disrupt")
_RISKY = ("send", "email", "post", "publish", "outreach", "invoice", "contract", "legal", "minor",
          "spend", "pay", "charge", "dm ", "linkedin")
_OPS = ("manual", "custom", "bespoke", "24/7", "unlimited", "all ", "every ")
_MOAT = ("proprietary", "unique", "only", "first", "patent", "data moat", "integrated")


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def _hits(text: str, words) -> int:
    t = text.lower()
    return sum(1 for w in words if w in t)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48] or "scenario"


def verdict_for(p: float) -> str:
    if p >= 0.66:
        return "HIGH_IMPACT"
    if p >= 0.40:
        return "MIXED_IMPACT"
    return "LOW_IMPACT_REVISE"


class MiroFishBridge:
    def __init__(self, state: Any | None = None, backend_url: str = DEFAULT_BACKEND,
                 repo_dir: str | Path = DEFAULT_REPO) -> None:
        self._owns_state = state is None
        self.state = state if state is not None else JakeBrainState()
        self.backend_url = backend_url.rstrip("/")
        self.repo_dir = Path(repo_dir).expanduser()
        self.http_timeout = 8.0
        self.poll_interval = 2.0
        self.poll_timeout = 600.0
        self._ensure_schema()

    # ------------------------------------------------------------------ infra
    def _conn(self) -> sqlite3.Connection:
        return self.state.connect()

    def _ensure_schema(self) -> None:
        self._conn().executescript(SCHEMA_SQL)

    def _env_key_presence(self) -> Dict[str, Any]:
        """Report which keys are set (booleans only) - never values."""
        env_path = self.repo_dir / ".env"
        out: Dict[str, Any] = {"env_file_present": env_path.is_file()}
        present = {k: False for k in SECRET_KEYS}
        if env_path.is_file():
            try:
                for line in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    k = k.strip()
                    if k in present:
                        present[k] = bool(v.strip().strip("'\""))
            except OSError:
                pass
        out["keys_present"] = present
        return out

    def _http(self, method: str, path: str, body: Any = None, form_files: Optional[dict] = None,
              form_fields: Optional[dict] = None, timeout: Optional[float] = None) -> Any:
        url = self.backend_url + path
        headers: Dict[str, str] = {}
        data: Optional[bytes] = None
        if form_files is not None:
            boundary = "----jb" + uuid.uuid4().hex
            parts: List[bytes] = []
            for k, v in (form_fields or {}).items():
                parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
            for k, (fname, content) in form_files.items():
                parts.append((f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"; filename="{fname}"\r\n'
                              f'Content-Type: text/markdown\r\n\r\n').encode() + content + b"\r\n")
            parts.append(f"--{boundary}--\r\n".encode())
            data = b"".join(parts)
            headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
        elif body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urlrequest.Request(url, data=data, method=method, headers=headers)
        with urlrequest.urlopen(req, timeout=timeout or self.http_timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {"raw": raw}

    def _probe_live(self) -> Dict[str, Any]:
        try:
            body = self._http("GET", "/health", timeout=3.0)
            return {"reachable": True, "detail": body if isinstance(body, dict) else {}}
        except (urlerror.URLError, OSError, ValueError) as exc:
            return {"reachable": False, "error": type(exc).__name__}

    def sim_count(self) -> int:
        return int(self._conn().execute("SELECT COUNT(*) FROM mirofish_simulations").fetchone()[0])

    # ----------------------------------------------------------------- health
    def health(self) -> Dict[str, Any]:
        env = self._env_key_presence()
        live = self._probe_live()
        keys = env["keys_present"]
        ready_live = bool(live["reachable"] and keys.get("ZEP_API_KEY"))
        return {
            "ok": True,
            "evidence_class": EVIDENCE_CLASS,
            "not_real_world_fact": True,
            "repo_dir": str(self.repo_dir),
            "repo_present": self.repo_dir.is_dir(),
            "env_file_present": env["env_file_present"],
            "keys_present": keys,
            "backend_url": self.backend_url,
            "backend_reachable": live["reachable"],
            "live_ready": ready_live,
            "simulation_count": self.sim_count(),
            "max_rounds_cap": MAX_ROUNDS_CAP,
            "mode_if_run_now": "live_mirofish" if ready_live else "local_impact_rehearsal",
            "start_command": START_CMD,
        }

    # ------------------------------------------------------------ seed builder
    def build_scenario_seed(self, title: str, proposal: str, target_audience: str, desired_impact: str,
                            constraints: Optional[List[str]] = None,
                            out_dir: str | Path | None = None) -> Dict[str, Any]:
        constraints = [str(c) for c in (constraints or [])]
        md = [
            f"# Scenario: {title}", "",
            "> SIMULATION SEED. Everything below is a hypothetical proposal for forecasting; "
            "it is not a statement of real-world fact.", "",
            "## Proposal", proposal.strip(), "",
            "## Target audience / stakeholders", target_audience.strip(), "",
            "## Desired impact (what success looks like)", desired_impact.strip(), "",
            "## Constraints",
        ]
        md += [f"- {c}" for c in constraints] or ["- none stated"]
        md += ["", "## Stakeholder roles to simulate",
               "- Buyer / ICP: would they act on this?",
               "- Skeptic / Veto holder: what makes them say no?",
               "- Operator / Delivery: can this actually be delivered?",
               "- Competitor: how do they respond?",
               "- Gate-D / Risk reviewer: what outward or irreversible risk exists?", ""]
        seed_md = "\n".join(md)
        sha = _sha256(seed_md)
        spec = {
            "title": title, "proposal": proposal, "target_audience": target_audience,
            "desired_impact": desired_impact, "constraints": constraints,
            "evidence_class": EVIDENCE_CLASS, "not_real_world_fact": True,
            "stakeholders": [s[0] for s in STAKEHOLDERS],
            "simulation_requirement": (f"Predict how '{title}' lands with: {target_audience}. "
                                       f"Success means: {desired_impact}."),
            "max_rounds_cap": MAX_ROUNDS_CAP, "seed_sha256": sha, "created_at": utc_now_iso(),
        }
        base = Path(out_dir).expanduser() if out_dir else (Path(self.state.data_dir) / "mirofish_seeds")
        d = base / f"{_slug(title)}-{sha[:10]}"
        d.mkdir(parents=True, exist_ok=True)
        seed_path = d / "seed.md"
        spec_path = d / "scenario_spec.json"
        seed_path.write_text(seed_md, encoding="utf-8")
        spec_path.write_text(json.dumps(spec, indent=2, sort_keys=True), encoding="utf-8")
        return {"ok": True, "evidence_class": EVIDENCE_CLASS, "not_real_world_fact": True,
                "seed_path": str(seed_path), "spec_path": str(spec_path), "seed_sha256": sha,
                "seed_markdown": seed_md, "spec": spec}

    # ------------------------------------------------- local impact rehearsal
    def _rehearse(self, title: str, proposal: str, audience: str, impact: str) -> Dict[str, Any]:
        """Deterministic 5-stakeholder matrix. Heuristic, text-driven, no network."""
        text = " ".join([title, proposal, audience, impact])
        proof, clear = _hits(text, _PROOF), _hits(text, _CLEAR)
        hype, risky = _hits(text, _HYPE), _hits(text, _RISKY)
        ops, moat = _hits(text, _OPS), _hits(text, _MOAT)
        words = len(proposal.split())
        specific = _clamp(0.35 + 0.08 * clear + (0.05 if words >= 25 else -0.1 if words < 8 else 0))
        scores = {
            "buyer_icp": _clamp(0.45 + 0.07 * clear + 0.05 * proof - 0.08 * hype + (0.05 if audience.strip() else -0.2)),
            "skeptic_veto": _clamp(0.40 + 0.09 * proof - 0.12 * hype + 0.03 * clear),
            "operator_delivery": _clamp(0.62 - 0.07 * ops + 0.04 * clear + (0.05 if words >= 25 else -0.05)),
            "competitor": _clamp(0.50 + 0.07 * moat - 0.04 * hype),
            "gate_d_risk": _clamp(0.75 - 0.10 * risky + 0.03 * proof),
        }
        scores = {k: round(0.7 * v + 0.3 * specific, 4) for k, v in scores.items()}
        reactions, risks, adjust = [], [], []
        msgs = {
            "buyer_icp": ("Buyer sees a clear, priced, time-bound outcome" , "Buyer cannot tell what they get, by when, for what",
                          "State the concrete outcome, price and timeframe in the first two lines"),
            "skeptic_veto": ("Skeptic finds proof that backs the claim", "Skeptic vetoes: claim has no proof, receipt or pilot behind it",
                             "Add a receipt, pilot result or case study; strip hype words"),
            "operator_delivery": ("Delivery looks bounded and doable", "Delivery risk: open-ended or bespoke scope the operator cannot sustain",
                                  "Cap scope, name what is out, define the hand-off"),
            "competitor": ("Competitor cannot easily copy this position", "Competitor matches this in a week: no defensible difference",
                           "Name the one thing only RIG can show (data, proof, integration)"),
            "gate_d_risk": ("No outward or irreversible action exposed", "Gate-D exposure: outward send/spend/legal step needs exact-text approval",
                            "Hold as draft; route outward steps through Gate-D and the gate chain"),
        }
        for key, label, weight in STAKEHOLDERS:
            s = scores[key]
            ok, bad, fix = msgs[key]
            stance = "SUPPORT" if s >= 0.60 else "NEUTRAL" if s >= 0.45 else "RESIST"
            reactions.append({"stakeholder": key, "label": label, "weight": weight,
                              "score": s, "stance": stance, "reaction": ok if s >= 0.55 else bad})
            if s < 0.55:
                risks.append({"stakeholder": key, "severity": round(1 - s, 4), "failure_mode": bad})
                adjust.append({"stakeholder": key, "adjustment": fix})
        p = round(_clamp(sum(scores[k] * w for k, _, w in STAKEHOLDERS)), 4)
        risks.sort(key=lambda r: -r["severity"])
        return {"predicted_probability": p, "impact_score": round(p * 100, 1),
                "stakeholder_reactions": reactions, "failure_modes": risks[:5],
                "adjustments": adjust, "stakeholder_scores": scores}

    # ------------------------------------------------------------- live mode
    def _unwrap(self, resp: Any) -> Dict[str, Any]:
        if isinstance(resp, dict) and resp.get("success") is False:
            raise RuntimeError(str(resp.get("error", "mirofish error"))[:300])
        return (resp.get("data") if isinstance(resp, dict) and isinstance(resp.get("data"), dict) else resp) or {}

    def _poll(self, fn, done_states=("completed", "ready", "success"), fail_states=("failed", "error")) -> Dict[str, Any]:
        deadline = time.monotonic() + self.poll_timeout
        while True:
            d = fn()
            st = str(d.get("status", "")).lower()
            if st in done_states or d.get("already_completed") or d.get("already_prepared"):
                return d
            if st in fail_states:
                raise RuntimeError(f"mirofish task {st}: {str(d.get('error') or d.get('message') or '')[:200]}")
            if time.monotonic() > deadline:
                raise TimeoutError("mirofish poll timeout")
            time.sleep(self.poll_interval)

    def _run_live(self, seed: Dict[str, Any], title: str, max_rounds: int) -> Dict[str, Any]:
        spec = seed["spec"]
        md_bytes = seed["seed_markdown"].encode("utf-8")
        onto = self._unwrap(self._http(
            "POST", "/api/graph/ontology/generate", form_files={"files": ("seed.md", md_bytes)},
            form_fields={"simulation_requirement": spec["simulation_requirement"],
                         "project_name": f"jb-{_slug(title)}"}, timeout=120))
        project_id = onto.get("project_id")
        if not project_id:
            raise RuntimeError("ontology/generate returned no project_id")
        build = self._unwrap(self._http("POST", "/api/graph/build", {"project_id": project_id}, timeout=30))
        if build.get("task_id"):
            self._poll(lambda: self._unwrap(self._http("GET", f"/api/graph/task/{build['task_id']}")))
        sim = self._unwrap(self._http("POST", "/api/simulation/create", {"project_id": project_id}))
        sim_id = sim.get("simulation_id")
        if not sim_id:
            raise RuntimeError("simulation/create returned no simulation_id")
        prep = self._unwrap(self._http("POST", "/api/simulation/prepare", {"simulation_id": sim_id}, timeout=60))
        if prep.get("task_id"):
            self._poll(lambda: self._unwrap(self._http(
                "POST", "/api/simulation/prepare/status", {"task_id": prep["task_id"], "simulation_id": sim_id})))
        self._unwrap(self._http("POST", "/api/simulation/start",
                                {"simulation_id": sim_id, "max_rounds": max_rounds}, timeout=60))
        self._poll(lambda: self._unwrap(self._http("GET", f"/api/simulation/{sim_id}/run-status")),
                   done_states=("completed", "stopped", "finished"))
        rep = self._unwrap(self._http("POST", "/api/report/generate", {"simulation_id": sim_id}, timeout=60))
        report_id = rep.get("report_id")
        if rep.get("task_id") and not rep.get("already_generated"):
            st = self._poll(lambda: self._unwrap(self._http(
                "POST", "/api/report/generate/status", {"task_id": rep["task_id"], "simulation_id": sim_id})))
            report_id = report_id or (st.get("result") or {}).get("report_id") or st.get("report_id")
        sections: Any = []
        if report_id:
            try:
                sections = self._unwrap(self._http("GET", f"/api/report/{report_id}/sections"))
            except Exception:
                sections = []
        return {"mirofish_simulation_id": sim_id, "project_id": project_id, "report_id": report_id,
                "report_sections": sections}

    def _live_signal(self, live: Dict[str, Any]) -> Dict[str, Any]:
        """Extract risk/support signal from live report text for blending with the rehearsal prior."""
        blob = json.dumps(live.get("report_sections", ""))[:20000].lower()
        neg = _hits(blob, ("backlash", "reject", "skeptic", "fail", "risk", "concern", "distrust", "oppose", "negative"))
        pos = _hits(blob, ("adopt", "support", "positive", "engage", "trust", "success", "endorse", "convert"))
        if neg + pos == 0:
            return {"delta": 0.0, "pos": 0, "neg": 0}
        return {"delta": round(_clamp((pos - neg) / (pos + neg + 4), -1, 1) * 0.15, 4), "pos": pos, "neg": neg}

    # --------------------------------------------------------------- predict
    def predict_impact(self, title: str, proposal: str, target_audience: str, desired_impact: str,
                       max_rounds: int = 15, prefer_live: bool = True,
                       register_outcome_prediction: bool = False, deadline: Optional[str] = None) -> Dict[str, Any]:
        max_rounds = int(max(1, min(int(max_rounds), MAX_ROUNDS_CAP)))
        seed = self.build_scenario_seed(title, proposal, target_audience, desired_impact)
        rehearsal = self._rehearse(title, proposal, target_audience, desired_impact)
        mode, live, live_error, signal = "local_impact_rehearsal", {}, "", {"delta": 0.0}
        h = self.health()
        if prefer_live and h["live_ready"]:
            try:
                live = self._run_live(seed, title, max_rounds)
                mode = "live_mirofish"
                signal = self._live_signal(live)
            except Exception as exc:  # graceful fallback, never leak secrets
                live_error = f"{type(exc).__name__}: {str(exc)[:200]}"
        elif prefer_live:
            live_error = ("backend unreachable" if not h["backend_reachable"] else "ZEP_API_KEY not set")
        p = round(_clamp(rehearsal["predicted_probability"] + signal["delta"]), 4)
        verdict = verdict_for(p)
        sim_id = "mf-" + uuid.uuid4().hex[:12]
        result = {
            "ok": True, "sim_id": sim_id, "mode": mode, "evidence_class": EVIDENCE_CLASS,
            "not_real_world_fact": True, "title": title, "max_rounds": max_rounds,
            "predicted_probability": p, "impact_score": round(p * 100, 1), "impact_verdict": verdict,
            "stakeholder_reactions": rehearsal["stakeholder_reactions"],
            "failure_modes": rehearsal["failure_modes"], "adjustments": rehearsal["adjustments"],
            "seed_path": seed["seed_path"], "spec_path": seed["spec_path"], "seed_sha256": seed["seed_sha256"],
            "mirofish": live, "live_fallback_reason": live_error,
            "label": "SIMULATED_FORECAST: a model-based prediction, not a real-world fact",
        }
        if mode == "local_impact_rehearsal":
            result["start_live_command"] = START_CMD
            result["upload_note"] = "Upload seed_path to MiroFish (/api/graph/ontology/generate) to run the live swarm."
        result["decision_id"] = ""
        if register_outcome_prediction:
            result["decision_id"] = self._register_outcome(sim_id, title, p, deadline)
        self._persist(result, rehearsal["impact_score"] if mode != "live_mirofish" else round(p * 100, 1))
        return result

    # ----------------------------------------------------- outcome ledger link
    def _register_outcome(self, sim_id: str, title: str, p: float, deadline: Optional[str]) -> str:
        decision_id = f"mirofish:{sim_id}"
        conn = self._conn()
        has = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='outcome_ledger'").fetchone()
        if has:
            cols = {r[1] for r in conn.execute("PRAGMA table_info(outcome_ledger)")}
            row = {"decision_id": decision_id, "claim": f"[SIMULATED_FORECAST] {title}",
                   "predicted_probability": p, "deadline": deadline or "", "source": "mirofish_bridge",
                   "created_at": utc_now_iso(), "status": "open"}
            use = {k: v for k, v in row.items() if k in cols}
            if "decision_id" in use:
                try:
                    conn.execute(f"INSERT INTO outcome_ledger ({','.join(use)}) VALUES ({','.join('?' * len(use))})",
                                 tuple(use.values()))
                    return decision_id
                except sqlite3.Error:
                    pass
        try:  # optional OutcomeSpine module, if another slice ships one
            import outcome_spine  # type: ignore
            spine = outcome_spine.OutcomeSpine(self.state)
            spine.register_prediction(decision_id=decision_id, claim=f"[SIMULATED_FORECAST] {title}",
                                      probability=p, deadline=deadline)
            return decision_id
        except Exception:
            pass
        # no ledger available: keep the link in our own table + event so reality can still score it
        self.state.append_event("mirofish.outcome_prediction_pending",
                                {"decision_id": decision_id, "sim_id": sim_id, "p": p, "deadline": deadline,
                                 "evidence_class": EVIDENCE_CLASS}, actor="mirofish_bridge")
        return decision_id

    def _persist(self, r: Dict[str, Any], impact_score: float) -> None:
        self._conn().execute(
            """INSERT INTO mirofish_simulations (sim_id, created_at, mode, evidence_class, title, seed_sha256,
               seed_path, max_rounds, predicted_probability, impact_score, impact_verdict, result_json,
               mirofish_simulation_id, outcome_decision_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (r["sim_id"], utc_now_iso(), r["mode"], EVIDENCE_CLASS, r["title"], r["seed_sha256"], r["seed_path"],
             r["max_rounds"], r["predicted_probability"], float(r["impact_score"]), r["impact_verdict"],
             canonical_json(r), str((r.get("mirofish") or {}).get("mirofish_simulation_id", "")), r["decision_id"]))
        self.state.record_episode(
            actor="mirofish_bridge", category="mirofish_prediction",
            summary=f"[SIMULATED_FORECAST] {r['title']}: p={r['predicted_probability']} {r['impact_verdict']} ({r['mode']})",
            payload={"sim_id": r["sim_id"], "mode": r["mode"], "evidence_class": EVIDENCE_CLASS,
                     "seed_sha256": r["seed_sha256"]},
            outcome_score=0.0, tags="mirofish,simulated_forecast")
        self.state.append_event("mirofish.prediction", {
            "sim_id": r["sim_id"], "mode": r["mode"], "evidence_class": EVIDENCE_CLASS,
            "predicted_probability": r["predicted_probability"], "impact_verdict": r["impact_verdict"],
            "seed_sha256": r["seed_sha256"]}, actor="mirofish_bridge")

    # ------------------------------------------------------------------ query
    def list_simulations(self, limit: int = 20) -> List[Dict[str, Any]]:
        rows = self._conn().execute(
            """SELECT sim_id, created_at, mode, evidence_class, title, predicted_probability, impact_score,
               impact_verdict, seed_path, outcome_decision_id, actual_outcome, calibration_error, resolved_at
               FROM mirofish_simulations ORDER BY id DESC LIMIT ?""", (int(limit),)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["not_real_world_fact"] = True
            out.append(d)
        return out

    def compare_to_reality(self, sim_id: str, actual_outcome: int, notes: str = "") -> Dict[str, Any]:
        if int(actual_outcome) not in (0, 1):
            return {"ok": False, "error": "actual_outcome must be 0 or 1"}
        row = self._conn().execute(
            "SELECT predicted_probability, title, mode FROM mirofish_simulations WHERE sim_id=?", (sim_id,)).fetchone()
        if not row:
            return {"ok": False, "error": f"unknown sim_id {sim_id}"}
        p, actual = float(row["predicted_probability"]), int(actual_outcome)
        err = round((p - actual) ** 2, 6)
        quality = "WELL_CALIBRATED" if err <= 0.1 else "MISCALIBRATED" if err <= 0.35 else "BADLY_WRONG"
        self._conn().execute(
            "UPDATE mirofish_simulations SET actual_outcome=?, calibration_error=?, resolved_at=? WHERE sim_id=?",
            (actual, err, utc_now_iso(), sim_id))
        lesson = (f"MiroFish forecast '{row['title']}' predicted {p} vs actual {actual}: "
                  f"Brier {err} ({quality}). {notes}".strip())
        self.state.record_episode(actor="mirofish_bridge", category="mirofish_calibration", summary=lesson,
                                  payload={"sim_id": sim_id, "predicted": p, "actual": actual, "brier": err},
                                  outcome_score=round(1 - err, 4), tags="mirofish,calibration,lesson")
        self.state.append_event("mirofish.calibration", {"sim_id": sim_id, "predicted": p, "actual": actual,
                                                         "brier": err, "quality": quality}, actor="mirofish_bridge")
        return {"ok": True, "sim_id": sim_id, "predicted_probability": p, "actual_outcome": actual,
                "calibration_error": err, "quality": quality, "lesson": lesson,
                "evidence_class": EVIDENCE_CLASS, "not_real_world_fact": True}


def main(argv: Optional[List[str]] = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="JakeBrain MiroFish bridge")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("health")
    sub.add_parser("list")
    pr = sub.add_parser("predict")
    for a in ("title", "proposal", "audience", "impact"):
        pr.add_argument(f"--{a}", required=True)
    pr.add_argument("--max-rounds", type=int, default=15)
    pr.add_argument("--register", action="store_true")
    args = ap.parse_args(argv)
    b = MiroFishBridge()
    if args.cmd == "health":
        out: Any = b.health()
    elif args.cmd == "list":
        out = b.list_simulations()
    else:
        out = b.predict_impact(args.title, args.proposal, args.audience, args.impact,
                               max_rounds=args.max_rounds, register_outcome_prediction=args.register)
        out.pop("mirofish", None)
    print(json.dumps(out, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
