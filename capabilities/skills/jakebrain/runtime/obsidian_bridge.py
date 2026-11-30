#!/usr/bin/env python3
"""JakeBrain v60 Obsidian Vault Bidirectional Sync Engine (stdlib only).

Connects `state.db` (plus v60 Outcome Spine, Gate-D Diffs, Commercial Loop,
Graveyard, MiroFish Forecasts, and Semantic Entities) directly to Mike's
Obsidian vault (`/Users/rig128gb/Documents/JakeStudio/JakeBrain/`).

Hard Invariants:
1. Write confinement: ONLY creates/modifies files inside `<vault_root>/JakeBrain/`.
   Never overwrites or deletes Mike's other Obsidian folders (`Projects/`,
   `Company/`, `CRITICAL_FACTS.md`, etc.).
2. Native Obsidian Graph/Dataview format: Every exported note includes clean
   YAML frontmatter (`id`, `type`, `updated_at`, `source`, `tags`, `sha256`),
   `[[wikilinks]]`, and `#tags`.
3. Zero secret leakage: Redacts credential-looking patterns before writing to vault
   or ingesting into `state.db`.
4. Untrusted Evidence Boundary: All notes ingested from the vault into `state.db`
   are tagged `evidence_class="UNTRUSTED_EVIDENCE"` and deduplicated by SHA-256.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

DEFAULT_VAULT_ROOT = Path("/Users/rig128gb/Documents/JakeStudio")
JAKEBRAIN_SUBDIR = "JakeBrain"
INBOX_SUBDIR = "Inbox"

EXPORT_FILES = {
    "dashboard": "00-JakeBrain-v60-Dashboard.md",
    "outcome_ledger": "01-Outcome-Ledger.md",
    "graveyard_moc": "02-Graveyard-MOC.md",
    "mirofish_forecasts": "03-MiroFish-Forecasts.md",
    "commercial_pipeline": "04-Commercial-Pipeline.md",
    "inbox_readme": f"{INBOX_SUBDIR}/README.md",
}

COMMERCIAL_PIPELINE_STATES: Tuple[str, ...] = (
    "01_Signal_Detected",
    "02_Qualified_ICP",
    "03_Teaser_Drafted",
    "04_GateD_Approved",
    "05_Outreach_Dispatched",
    "06_Discovery_Active",
    "07_Signed_Client",
)

SECRET_RE = re.compile(
    r"(?i)(api[_-]?key|token|secret|password|passwd|cookie|authorization|bearer|private[_-]?key)"
    r"(\s*[:=]\s*|\s+)([^\s\"'`\n]{6,})"
)
RAW_KEY_RE = re.compile(
    r"\b(sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9-]{16,}|AIza[0-9A-Za-z_-]{25,})\b"
)
WIKILINK_RE = re.compile(r"\[\[([^\[\]|#]+)(?:#[^\[\]|]*)?(?:\|([^\[\]]+))?\]\]")
HASHTAG_RE = re.compile(r"(?:^|\s)#([A-Za-z][A-Za-z0-9_/-]{1,60})\b")


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format with Z suffix."""
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_hex(text: str) -> str:
    """Compute SHA-256 hex digest of UTF-8 text."""
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def redact_secrets(text: str) -> str:
    """Redact credential-shaped tokens so secrets never enter the vault or state.db."""
    if not text:
        return ""
    cleaned = SECRET_RE.sub(lambda m: f"{m.group(1)}{m.group(2)}[REDACTED]", text)
    cleaned = RAW_KEY_RE.sub("[REDACTED_KEY]", cleaned)
    return cleaned


def _md_cell(val: Any, max_len: int = 160) -> str:
    """Sanitize a value for an Obsidian Markdown table cell."""
    raw = redact_secrets(str(val if val is not None else "")).replace("\r", " ").replace("\n", " ").strip()
    raw = raw.replace("|", "\\|")
    if len(raw) > max_len:
        return raw[: max_len - 3] + "..."
    return raw


def _atomic_write_inside_jakebrain(jb_dir: Path, rel_path: str, content: str) -> Path:
    """Atomically write content inside `<vault_root>/JakeBrain/`, enforcing path confinement."""
    jb_resolved = jb_dir.resolve()
    target = (jb_resolved / rel_path).resolve()
    try:
        target.relative_to(jb_resolved)
    except ValueError as exc:
        raise PermissionError(
            f"Write confinement violation: {target} is outside {jb_resolved}"
        ) from exc

    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = target.with_name(f".{target.name}.tmp.{os.getpid()}")
    with tmp_path.open("w", encoding="utf-8") as fh:
        fh.write(content)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(str(tmp_path), str(target))
    return target


def _build_note_with_frontmatter(
    note_id: str,
    note_type: str,
    updated_at: str,
    source: str,
    tags: Sequence[str],
    body: str,
    extra_meta: Optional[Dict[str, Any]] = None,
) -> Tuple[str, str]:
    """Build an Obsidian Markdown document with YAML frontmatter and body SHA-256."""
    clean_body = redact_secrets(body).strip() + "\n"
    body_sha = sha256_hex(clean_body)
    norm_tags = sorted({str(t).lstrip("#").strip() for t in tags if str(t).strip()})
    tag_yaml = "[" + ", ".join(norm_tags) + "]"

    fm_lines = [
        "---",
        f"id: {note_id}",
        f"type: {note_type}",
        f"updated_at: {updated_at}",
        f"source: {source}",
        f"tags: {tag_yaml}",
        f"sha256: {body_sha}",
    ]
    if extra_meta:
        for k, v in extra_meta.items():
            safe_k = re.sub(r"[^A-Za-z0-9_-]", "_", str(k))
            if isinstance(v, bool):
                fm_lines.append(f"{safe_k}: {'true' if v else 'false'}")
            elif isinstance(v, (int, float)):
                fm_lines.append(f"{safe_k}: {v}")
            else:
                safe_v = redact_secrets(str(v)).replace("\n", " ").replace('"', "'")
                fm_lines.append(f'{safe_k}: "{safe_v}"')
    fm_lines.append("---")
    full_text = "\n".join(fm_lines) + "\n\n" + clean_body
    return full_text, body_sha


def parse_markdown_note(raw_text: str) -> Dict[str, Any]:
    """Parse YAML frontmatter, `[[wikilinks]]`, `#tags`, and title from an Obsidian note."""
    text = raw_text or ""
    frontmatter: Dict[str, Any] = {}
    body = text

    if text.startswith("---\n") or text.startswith("---\r\n"):
        lines = text.splitlines()
        end_idx: Optional[int] = None
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                end_idx = idx
                break
        if end_idx is not None:
            fm_lines = lines[1:end_idx]
            body = "\n".join(lines[end_idx + 1 :]).lstrip("\n")
            current_list_key: Optional[str] = None
            for line in fm_lines:
                stripped = line.strip()
                if not stripped or stripped.startswith("#"):
                    continue
                if stripped.startswith("- ") and current_list_key:
                    item_val = stripped[2:].strip().strip("\"'")
                    if isinstance(frontmatter.get(current_list_key), list):
                        frontmatter[current_list_key].append(item_val)
                    continue
                current_list_key = None
                if ":" in stripped:
                    key, val = stripped.split(":", 1)
                    key = key.strip()
                    val = val.strip()
                    if not val:
                        frontmatter[key] = []
                        current_list_key = key
                    elif val.startswith("[") and val.endswith("]"):
                        inner = val[1:-1].strip()
                        items = [
                            x.strip().strip("\"'")
                            for x in inner.split(",")
                            if x.strip().strip("\"'")
                        ]
                        frontmatter[key] = items
                    elif val.lower() in ("true", "false"):
                        frontmatter[key] = val.lower() == "true"
                    else:
                        frontmatter[key] = val.strip("\"'")

    wikilinks: List[str] = []
    for match in WIKILINK_RE.finditer(text):
        target = match.group(1).strip()
        if target and target not in wikilinks:
            wikilinks.append(target)

    tags: List[str] = []
    fm_tags = frontmatter.get("tags")
    if isinstance(fm_tags, list):
        for t in fm_tags:
            clean_t = str(t).lstrip("#").strip()
            if clean_t and clean_t not in tags:
                tags.append(clean_t)
    elif isinstance(fm_tags, str) and fm_tags.strip():
        for t in re.split(r"[,\s]+", fm_tags):
            clean_t = t.lstrip("#").strip()
            if clean_t and clean_t not in tags:
                tags.append(clean_t)

    for match in HASHTAG_RE.finditer(body):
        t = match.group(1).strip()
        if t and t not in tags:
            tags.append(t)

    title = str(frontmatter.get("title") or "").strip()
    if not title:
        for line in body.splitlines():
            s = line.strip()
            if s.startswith("# "):
                title = s[2:].strip()
                break

    return {
        "frontmatter": frontmatter,
        "title": title,
        "body": body.strip(),
        "wikilinks": wikilinks,
        "tags": tags,
        "sha256": sha256_hex(redact_secrets(text)),
    }


class ObsidianBridge:
    """Bidirectional sync engine between JakeBrain state.db and Mike's Obsidian vault."""

    def __init__(self, state: Any, vault_root: str | Path = DEFAULT_VAULT_ROOT) -> None:
        self.state = state
        self.vault_root = Path(vault_root).expanduser().resolve()
        self.jakebrain_dir = self.vault_root / JAKEBRAIN_SUBDIR
        self.inbox_dir = self.jakebrain_dir / INBOX_SUBDIR

    # ------------------------------------------------------------------
    # Health Probe (Read-Only)
    # ------------------------------------------------------------------
    def health(self) -> dict:
        """Read-only probe of vault existence, `.obsidian` dir, `JakeBrain/` subdir, and note count."""
        vault_exists = self.vault_root.is_dir()
        obsidian_dir = self.vault_root / ".obsidian"
        obsidian_exists = obsidian_dir.is_dir()
        jb_exists = self.jakebrain_dir.is_dir()
        inbox_exists = self.inbox_dir.is_dir()

        vault_note_count = 0
        jb_note_count = 0
        inbox_note_count = 0

        if vault_exists:
            try:
                for root, dirs, files in os.walk(self.vault_root):
                    dirs[:] = [
                        d for d in dirs
                        if not d.startswith(".") and d not in ("node_modules", "__pycache__", "_retired")
                    ]
                    md_count = sum(1 for f in files if f.endswith(".md"))
                    vault_note_count += md_count
            except Exception:
                pass

        if jb_exists:
            try:
                jb_note_count = sum(1 for _ in self.jakebrain_dir.rglob("*.md"))
            except Exception:
                pass

        if inbox_exists:
            try:
                inbox_note_count = sum(1 for _ in self.inbox_dir.glob("*.md"))
            except Exception:
                pass

        return {
            "ok": vault_exists,
            "vault_root": str(self.vault_root),
            "vault_exists": vault_exists,
            "obsidian_config_exists": obsidian_exists,
            "jakebrain_dir": str(self.jakebrain_dir),
            "jakebrain_dir_exists": jb_exists,
            "inbox_dir": str(self.inbox_dir),
            "inbox_dir_exists": inbox_exists,
            "note_count": vault_note_count,
            "jakebrain_note_count": jb_note_count,
            "inbox_note_count": inbox_note_count,
            "write_confinement_root": str(self.jakebrain_dir),
        }

    # ------------------------------------------------------------------
    # Internal Data Collectors (v30 + v60 Spine Compatible)
    # ------------------------------------------------------------------
    def _conn(self) -> Optional[sqlite3.Connection]:
        if self.state is None:
            return None
        if hasattr(self.state, "connect"):
            try:
                return self.state.connect()
            except Exception:
                return None
        return None

    @staticmethod
    def _table_exists(conn: Optional[sqlite3.Connection], table_name: str) -> bool:
        if conn is None:
            return False
        try:
            row = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name = ?",
                (table_name,),
            ).fetchone()
            return row is not None
        except Exception:
            return False

    def _collect_counts(self) -> Dict[str, Any]:
        if self.state is not None and hasattr(self.state, "counts_summary"):
            try:
                return self.state.counts_summary()
            except Exception:
                pass
        return {
            "tier1_working": {"working_memory": 0, "jake_to_owen_staged": 0},
            "tier2_episodic": {"episodic_memory": 0, "graveyard_ledger": 0},
            "tier3_semantic": {"active_entities": 0, "semantic_edges": 0},
            "tier4_procedural": {"procedural_skills": 0},
            "durability": {"active_checkpoints": 0, "council_verdicts": 0, "event_log_entries": 0},
        }

    def _collect_outcomes(self) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """Collect predictions & Brier Skill metrics from v60 tables or semantic/working memory."""
        records: List[Dict[str, Any]] = []
        conn = self._conn()

        for table in ("outcome_predictions", "outcome_ledger", "predictions"):
            if self._table_exists(conn, table):
                try:
                    rows = conn.execute(f"SELECT * FROM {table} ORDER BY rowid DESC LIMIT 100").fetchall()
                    for r in rows:
                        d = dict(r)
                        p_jake = float(d.get("p_jake", d.get("probability", 0.5)) or 0.5)
                        p_twin = float(d.get("p_twin", d.get("baseline_prob", 0.5)) or 0.5)
                        outcome = d.get("outcome", d.get("actual_outcome"))
                        brier_jake = (
                            round((p_jake - float(outcome)) ** 2, 4)
                            if outcome is not None and str(outcome) != ""
                            else None
                        )
                        brier_twin = (
                            round((p_twin - float(outcome)) ** 2, 4)
                            if outcome is not None and str(outcome) != ""
                            else None
                        )
                        skill_delta = d.get("skill_delta")
                        if skill_delta is None and brier_jake is not None and brier_twin is not None:
                            skill_delta = round(brier_twin - brier_jake, 4)
                        records.append(
                            {
                                "id": str(d.get("prediction_id") or d.get("id") or f"pred-{len(records)+1}"),
                                "claim": str(d.get("claim") or d.get("title") or d.get("question") or "Prediction"),
                                "status": str(d.get("status") or ("resolved" if outcome is not None else "active")),
                                "p_jake": round(p_jake, 4),
                                "p_twin": round(p_twin, 4),
                                "outcome": outcome,
                                "brier_jake": brier_jake,
                                "brier_twin": brier_twin,
                                "skill_delta": skill_delta,
                                "updated_at": str(d.get("updated_at") or d.get("created_at") or utc_now_iso()),
                            }
                        )
                except Exception:
                    pass

        if conn is not None and self._table_exists(conn, "semantic_entities"):
            try:
                rows = conn.execute(
                    """
                    SELECT * FROM semantic_entities
                    WHERE valid_to IS NULL
                      AND entity_type IN ('outcome_prediction', 'prediction', 'brier_forecast')
                    ORDER BY id DESC LIMIT 100
                    """
                ).fetchall()
                for r in rows:
                    attrs = json.loads(r["attributes_json"] or "{}")
                    p_jake = float(attrs.get("p_jake", attrs.get("probability", 0.5)) or 0.5)
                    p_twin = float(attrs.get("p_twin", attrs.get("baseline_prob", 0.5)) or 0.5)
                    outcome = attrs.get("outcome")
                    brier_jake = attrs.get("brier_jake")
                    brier_twin = attrs.get("brier_twin")
                    if outcome is not None and brier_jake is None:
                        brier_jake = round((p_jake - float(outcome)) ** 2, 4)
                    if outcome is not None and brier_twin is None:
                        brier_twin = round((p_twin - float(outcome)) ** 2, 4)
                    skill_delta = attrs.get("skill_delta")
                    if skill_delta is None and brier_jake is not None and brier_twin is not None:
                        skill_delta = round(float(brier_twin) - float(brier_jake), 4)
                    records.append(
                        {
                            "id": str(attrs.get("prediction_id") or r["name"]),
                            "claim": str(attrs.get("claim") or attrs.get("title") or r["name"]),
                            "status": str(attrs.get("status") or ("resolved" if outcome is not None else "active")),
                            "p_jake": round(p_jake, 4),
                            "p_twin": round(p_twin, 4),
                            "outcome": outcome,
                            "brier_jake": brier_jake,
                            "brier_twin": brier_twin,
                            "skill_delta": skill_delta,
                            "updated_at": str(r["valid_from"]),
                        }
                    )
            except Exception:
                pass

        resolved = [r for r in records if r.get("brier_jake") is not None]
        active = [r for r in records if r.get("brier_jake") is None]
        if resolved:
            mean_brier_jake = round(sum(float(r["brier_jake"]) for r in resolved) / len(resolved), 4)
            mean_brier_twin = round(
                sum(float(r.get("brier_twin") if r.get("brier_twin") is not None else 0.25) for r in resolved)
                / len(resolved),
                4,
            )
            mean_skill_delta = round(mean_brier_twin - mean_brier_jake, 4)
            bss = round(1.0 - (mean_brier_jake / max(mean_brier_twin, 1e-6)), 4)
        else:
            mean_brier_jake = 0.0
            mean_brier_twin = 0.25
            mean_skill_delta = 0.0
            bss = 0.0

        summary = {
            "total_predictions": len(records),
            "active_predictions": len(active),
            "resolved_predictions": len(resolved),
            "mean_brier_jake": mean_brier_jake,
            "mean_brier_twin": mean_brier_twin,
            "mean_skill_delta": mean_skill_delta,
            "brier_skill_score": bss,
        }
        return records, summary

    def _collect_graveyard(self) -> List[Dict[str, Any]]:
        if self.state is not None and hasattr(self.state, "list_graveyard"):
            try:
                return self.state.list_graveyard(limit=100)
            except Exception:
                pass
        return []

    def _collect_mirofish_forecasts(self) -> List[Dict[str, Any]]:
        """Collect MiroFish simulated impact forecasts from v60 tables or semantic/working memory."""
        forecasts: List[Dict[str, Any]] = []
        conn = self._conn()

        for table in ("mirofish_forecasts", "mirofish_simulations"):
            if self._table_exists(conn, table):
                try:
                    rows = conn.execute(f"SELECT * FROM {table} ORDER BY rowid DESC LIMIT 50").fetchall()
                    for r in rows:
                        d = dict(r)
                        forecasts.append(
                            {
                                "sim_id": str(d.get("sim_id") or d.get("id") or f"mf-{len(forecasts)+1}"),
                                "scenario": str(d.get("scenario") or d.get("question") or d.get("title") or "Scenario"),
                                "horizon": str(d.get("horizon") or "30d"),
                                "expected_impact": str(d.get("expected_impact") or d.get("summary") or ""),
                                "confidence": float(d.get("confidence", 0.5) or 0.5),
                                "dissent": str(d.get("dissent") or d.get("risk_notes") or ""),
                                "evidence_class": "SIMULATED_FORECAST",
                                "updated_at": str(d.get("updated_at") or d.get("created_at") or utc_now_iso()),
                            }
                        )
                except Exception:
                    pass

        if conn is not None and self._table_exists(conn, "semantic_entities"):
            try:
                rows = conn.execute(
                    """
                    SELECT * FROM semantic_entities
                    WHERE valid_to IS NULL
                      AND entity_type IN ('mirofish_forecast', 'mirofish_simulation', 'simulated_forecast')
                    ORDER BY id DESC LIMIT 50
                    """
                ).fetchall()
                for r in rows:
                    attrs = json.loads(r["attributes_json"] or "{}")
                    forecasts.append(
                        {
                            "sim_id": str(attrs.get("sim_id") or r["name"]),
                            "scenario": str(attrs.get("scenario") or attrs.get("question") or r["name"]),
                            "horizon": str(attrs.get("horizon") or "30d"),
                            "expected_impact": str(attrs.get("expected_impact") or attrs.get("summary") or ""),
                            "confidence": float(attrs.get("confidence", r["confidence"]) or 0.5),
                            "dissent": str(attrs.get("dissent") or ""),
                            "evidence_class": "SIMULATED_FORECAST",
                            "updated_at": str(r["valid_from"]),
                        }
                    )
            except Exception:
                pass

        return forecasts

    def _collect_commercial_pipeline(self) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
        """Collect 7-state commercial deals from v60 tables or semantic entities."""
        deals: List[Dict[str, Any]] = []
        state_counts: Dict[str, int] = {st: 0 for st in COMMERCIAL_PIPELINE_STATES}
        conn = self._conn()

        for table in ("commercial_pipeline", "commercial_deals", "deals"):
            if self._table_exists(conn, table):
                try:
                    rows = conn.execute(f"SELECT * FROM {table} ORDER BY rowid DESC LIMIT 100").fetchall()
                    for r in rows:
                        d = dict(r)
                        stage = str(d.get("stage") or d.get("state") or COMMERCIAL_PIPELINE_STATES[0])
                        if stage not in state_counts:
                            state_counts[stage] = 0
                        state_counts[stage] += 1
                        deals.append(
                            {
                                "deal_id": str(d.get("deal_id") or d.get("id") or f"deal-{len(deals)+1}"),
                                "account": str(d.get("account") or d.get("company") or d.get("name") or "Account"),
                                "stage": stage,
                                "offer": str(d.get("offer") or d.get("package") or "RIG System"),
                                "mrr_usd": d.get("mrr_usd", d.get("value_usd", 0)),
                                "next_gate": str(d.get("next_gate") or "Gate-D Approval"),
                                "owner": str(d.get("owner") or "Jake"),
                                "updated_at": str(d.get("updated_at") or d.get("created_at") or utc_now_iso()),
                            }
                        )
                except Exception:
                    pass

        if conn is not None and self._table_exists(conn, "semantic_entities"):
            try:
                rows = conn.execute(
                    """
                    SELECT * FROM semantic_entities
                    WHERE valid_to IS NULL
                      AND entity_type IN ('commercial_deal', 'pipeline_deal', 'client_deal')
                    ORDER BY id DESC LIMIT 100
                    """
                ).fetchall()
                for r in rows:
                    attrs = json.loads(r["attributes_json"] or "{}")
                    stage = str(attrs.get("stage") or attrs.get("state") or COMMERCIAL_PIPELINE_STATES[0])
                    if stage not in state_counts:
                        state_counts[stage] = 0
                    state_counts[stage] += 1
                    deals.append(
                        {
                            "deal_id": str(attrs.get("deal_id") or r["name"]),
                            "account": str(attrs.get("account") or attrs.get("company") or r["name"]),
                            "stage": stage,
                            "offer": str(attrs.get("offer") or "RIG System"),
                            "mrr_usd": attrs.get("mrr_usd", attrs.get("value_usd", 0)),
                            "next_gate": str(attrs.get("next_gate") or "Gate-D Approval"),
                            "owner": str(attrs.get("owner") or "Jake"),
                            "updated_at": str(r["valid_from"]),
                        }
                    )
            except Exception:
                pass

        return deals, state_counts

    # ------------------------------------------------------------------
    # Export to Obsidian Vault (`sync_to_vault`)
    # ------------------------------------------------------------------
    def sync_to_vault(self) -> dict:
        """Export JakeBrain v60 Dashboard, Outcome Ledger, Graveyard MOC, MiroFish Forecasts,
        Commercial Pipeline, and Inbox README inside `<vault_root>/JakeBrain/`.
        """
        now = utc_now_iso()
        self.jakebrain_dir.mkdir(parents=True, exist_ok=True)
        self.inbox_dir.mkdir(parents=True, exist_ok=True)

        counts = self._collect_counts()
        outcomes, outcome_summary = self._collect_outcomes()
        graveyard = self._collect_graveyard()
        forecasts = self._collect_mirofish_forecasts()
        deals, stage_counts = self._collect_commercial_pipeline()

        files_written: List[str] = []
        sha256_manifest: Dict[str, str] = {}

        # 1. 00-JakeBrain-v60-Dashboard.md
        t1 = counts.get("tier1_working", {})
        t2 = counts.get("tier2_episodic", {})
        t3 = counts.get("tier3_semantic", {})
        t4 = counts.get("tier4_procedural", {})
        dur = counts.get("durability", {})

        stage_lines = "\n".join(
            f"| `{st}` | {stage_counts.get(st, 0)} |" for st in COMMERCIAL_PIPELINE_STATES
        )
        dashboard_body = f"""# JakeBrain v60 Apex Cognitive & Outcome Dashboard

#jakebrain #v60 #dashboard #outcome-spine #mirofish #obsidian-sync

> [!info] Sovereign Cognitive Hub
> Synchronized from `state.db` at `{now}`. Write-confined to `JakeBrain/`.
> Quick Navigation: [[01-Outcome-Ledger]] | [[02-Graveyard-MOC]] | [[03-MiroFish-Forecasts]] | [[04-Commercial-Pipeline]] | [[JakeBrain/Inbox/README|Inbox Guide]]

## 1. Memory & Durability Counts
| Tier / Subsystem | Metric | Count | Linked Surface |
|---|---|---:|---|
| Tier 1 Working | Active Keys | {t1.get('working_memory', 0)} | `working_memory` |
| Tier 1 Queue | Jake -> Owen Staged | {t1.get('jake_to_owen_staged', 0)} | `jake_to_owen_queue` |
| Tier 2 Episodic | Episodes Recorded | {t2.get('episodic_memory', 0)} | `episodic_memory` |
| Tier 2 Graveyard | Dead-Ends & Traps | {t2.get('graveyard_ledger', len(graveyard))} | [[02-Graveyard-MOC]] |
| Tier 3 Semantic | Active Entities | {t3.get('active_entities', 0)} | `semantic_entities` |
| Tier 3 Graph | Semantic Edges | {t3.get('semantic_edges', 0)} | `semantic_edges` |
| Tier 4 Procedural | Procedural Skills | {t4.get('procedural_skills', 0)} | `procedural_skills` |
| Durability | Active Checkpoints | {dur.get('active_checkpoints', 0)} | `task_checkpoints` |
| Durability | Council Verdicts | {dur.get('council_verdicts', 0)} | `council_verdicts` |
| Durability | Hash-Chained Events | {dur.get('event_log_entries', 0)} | `events.jsonl` |

## 2. Outcome Spine & Brier Skill Score
- **Brier Skill Score (BSS)**: `{outcome_summary['brier_skill_score']}`
- **Mean Brier (Jake vs Twin)**: `{outcome_summary['mean_brier_jake']}` vs `{outcome_summary['mean_brier_twin']}` (`skill_delta`: `{outcome_summary['mean_skill_delta']}`)
- **Predictions**: `{outcome_summary['active_predictions']}` active / `{outcome_summary['resolved_predictions']}` resolved (`{outcome_summary['total_predictions']}` total)
- Ledger: [[01-Outcome-Ledger]]

## 3. Commercial Loop (7-State Pipeline)
| Pipeline State | Deal Count |
|---|---:|
{stage_lines}

- Full Deal Table: [[04-Commercial-Pipeline]]

## 4. MiroFish Swarm Forecasts
- **Total Simulated Forecasts**: `{len(forecasts)}` (all tagged `SIMULATED_FORECAST`)
- Forecast Index: [[03-MiroFish-Forecasts]]
"""
        dash_text, dash_sha = _build_note_with_frontmatter(
            note_id="jb-v60-dashboard",
            note_type="jakebrain_dashboard",
            updated_at=now,
            source="jakebrain.obsidian_bridge",
            tags=["jakebrain", "v60", "dashboard", "outcome-spine"],
            body=dashboard_body,
            extra_meta={
                "brier_skill_score": outcome_summary["brier_skill_score"],
                "active_entities": t3.get("active_entities", 0),
                "graveyard_count": len(graveyard),
                "mirofish_count": len(forecasts),
                "commercial_deals": len(deals),
            },
        )
        p_dash = _atomic_write_inside_jakebrain(self.jakebrain_dir, EXPORT_FILES["dashboard"], dash_text)
        files_written.append(str(p_dash))
        sha256_manifest[EXPORT_FILES["dashboard"]] = dash_sha

        # 2. 01-Outcome-Ledger.md
        if outcomes:
            outcome_rows = "\n".join(
                f"| `{_md_cell(r['id'], 40)}` | {_md_cell(r['claim'], 90)} | `{_md_cell(r['status'], 20)}` "
                f"| {r['p_jake']} | {r['p_twin']} | {_md_cell(r['outcome'], 16)} "
                f"| {_md_cell(r['skill_delta'], 16)} | `{_md_cell(r['updated_at'], 24)}` |"
                for r in outcomes
            )
        else:
            outcome_rows = "| `none` | No predictions recorded yet | `idle` | 0.5 | 0.5 | - | 0.0 | `-` |"

        outcome_body = f"""# JakeBrain v60 Outcome Spine & Prediction Ledger

#jakebrain #v60 #outcome-ledger #brier-score #calibration

Back to [[00-JakeBrain-v60-Dashboard]] | Cross-check with [[03-MiroFish-Forecasts]] and [[02-Graveyard-MOC]]

## Calibration Summary
- **Brier Skill Score**: `{outcome_summary['brier_skill_score']}`
- **Mean Brier (Jake)**: `{outcome_summary['mean_brier_jake']}`
- **Mean Brier (Baseline Twin)**: `{outcome_summary['mean_brier_twin']}`
- **Mean Skill Delta (`brier_twin - brier_jake`)**: `{outcome_summary['mean_skill_delta']}`

## Active & Resolved Predictions
| ID | Claim / Decision | Status | `p_jake` | `p_twin` | Outcome | `skill_delta` | Updated At |
|---|---|---|---:|---:|---|---:|---|
{outcome_rows}
"""
        out_text, out_sha = _build_note_with_frontmatter(
            note_id="jb-v60-outcome-ledger",
            note_type="jakebrain_outcome_ledger",
            updated_at=now,
            source="jakebrain.obsidian_bridge",
            tags=["jakebrain", "v60", "outcome-ledger", "brier-score"],
            body=outcome_body,
            extra_meta=outcome_summary,
        )
        p_out = _atomic_write_inside_jakebrain(self.jakebrain_dir, EXPORT_FILES["outcome_ledger"], out_text)
        files_written.append(str(p_out))
        sha256_manifest[EXPORT_FILES["outcome_ledger"]] = out_sha

        # 3. 02-Graveyard-MOC.md
        gy_blocks: List[str] = []
        for g in graveyard:
            fp = _md_cell(g.get("fingerprint", "gy-unknown"), 40)
            approach = _md_cell(g.get("approach", ""), 140)
            reason = _md_cell(g.get("failure_reason", ""), 200)
            root_cause = _md_cell(g.get("root_cause", ""), 200)
            rule = _md_cell(g.get("never_repeat_rule", ""), 220)
            hits = int(g.get("hits", 1) or 1)
            last_seen = _md_cell(g.get("last_seen", now), 30)
            gy_blocks.append(
                f"> [!danger] `{fp}` — {approach} (hits: {hits})\n"
                f"> - **Failure Reason**: {reason}\n"
                f"> - **Root Cause**: {root_cause}\n"
                f"> - **Never-Repeat Rule**: **{rule}**\n"
                f"> - **Last Seen**: `{last_seen}` | Linked: [[00-JakeBrain-v60-Dashboard]]"
            )
        gy_section = "\n\n".join(gy_blocks) if gy_blocks else "> [!note] Graveyard Empty\n> No dead-ends recorded."

        gy_body = f"""# JakeBrain v60 Graveyard MOC (Dead-Ends & Never-Repeat Rules)

#jakebrain #v60 #graveyard #anti-patterns #never-repeat

Back to [[00-JakeBrain-v60-Dashboard]] | Calibrate against [[01-Outcome-Ledger]]

## Active Never-Repeat Callouts ({len(graveyard)} total)

{gy_section}
"""
        gy_text, gy_sha = _build_note_with_frontmatter(
            note_id="jb-v60-graveyard-moc",
            note_type="jakebrain_graveyard_moc",
            updated_at=now,
            source="jakebrain.obsidian_bridge",
            tags=["jakebrain", "v60", "graveyard", "never-repeat"],
            body=gy_body,
            extra_meta={"graveyard_entries": len(graveyard)},
        )
        p_gy = _atomic_write_inside_jakebrain(self.jakebrain_dir, EXPORT_FILES["graveyard_moc"], gy_text)
        files_written.append(str(p_gy))
        sha256_manifest[EXPORT_FILES["graveyard_moc"]] = gy_sha

        # 4. 03-MiroFish-Forecasts.md
        mf_blocks: List[str] = []
        if forecasts:
            mf_table_rows = "\n".join(
                f"| `{_md_cell(f['sim_id'], 40)}` | {_md_cell(f['scenario'], 80)} | `{_md_cell(f['horizon'], 16)}` "
                f"| {f['confidence']} | `SIMULATED_FORECAST` | {_md_cell(f['expected_impact'], 100)} |"
                for f in forecasts
            )
            for f in forecasts:
                mf_blocks.append(
                    f"### Simulation `{_md_cell(f['sim_id'], 50)}` — {_md_cell(f['scenario'], 100)}\n"
                    f"- **Evidence Class**: `SIMULATED_FORECAST` (Never treat as verified empirical truth)\n"
                    f"- **Horizon**: `{_md_cell(f['horizon'], 20)}` | **Confidence**: `{f['confidence']}`\n"
                    f"- **Expected Impact**: {_md_cell(f['expected_impact'], 240)}\n"
                    f"- **Preserved Dissent**: {_md_cell(f['dissent'], 240)}\n"
                    f"- **Cross-References**: [[01-Outcome-Ledger]] | [[04-Commercial-Pipeline]]"
                )
        else:
            mf_table_rows = "| `none` | No MiroFish simulations stored yet | `-` | 0.0 | `SIMULATED_FORECAST` | - |"
            mf_blocks.append(
                "> [!warning] `SIMULATED_FORECAST` Boundary\n"
                "> No active MiroFish simulations found in `state.db`. All future simulations exported here carry "
                "the mandatory `SIMULATED_FORECAST` label."
            )

        mf_details = "\n\n".join(mf_blocks)
        mf_body = f"""# JakeBrain v60 MiroFish Swarm Impact Forecasts

#jakebrain #v60 #mirofish #simulated-forecast #swarm

Back to [[00-JakeBrain-v60-Dashboard]] | Compare with empirical outcomes in [[01-Outcome-Ledger]]

> [!warning] Epistemic Boundary: `SIMULATED_FORECAST`
> Every record in this note is a multi-agent swarm simulation (`SIMULATED_FORECAST`). It is priored hypothesis generation, NEVER empirical proof or outward claim clearance.

## Forecast Matrix
| Sim ID | Scenario | Horizon | Confidence | Evidence Class | Expected Impact |
|---|---|---|---:|---|---|
{mf_table_rows}

## Simulation Briefs
{mf_details}
"""
        mf_text, mf_sha = _build_note_with_frontmatter(
            note_id="jb-v60-mirofish-forecasts",
            note_type="jakebrain_mirofish_forecasts",
            updated_at=now,
            source="jakebrain.obsidian_bridge",
            tags=["jakebrain", "v60", "mirofish", "simulated-forecast"],
            body=mf_body,
            extra_meta={
                "forecast_count": len(forecasts),
                "evidence_class": "SIMULATED_FORECAST",
            },
        )
        p_mf = _atomic_write_inside_jakebrain(self.jakebrain_dir, EXPORT_FILES["mirofish_forecasts"], mf_text)
        files_written.append(str(p_mf))
        sha256_manifest[EXPORT_FILES["mirofish_forecasts"]] = mf_sha

        # 5. 04-Commercial-Pipeline.md
        if deals:
            deal_rows = "\n".join(
                f"| `{_md_cell(d['deal_id'], 36)}` | [[{_md_cell(d['account'], 60)}]] | `{_md_cell(d['stage'], 28)}` "
                f"| {_md_cell(d['offer'], 50)} | {d['mrr_usd']} | `{_md_cell(d['next_gate'], 30)}` "
                f"| `{_md_cell(d['owner'], 20)}` | `{_md_cell(d['updated_at'], 24)}` |"
                for d in deals
            )
        else:
            deal_rows = (
                "| `none` | No active commercial deals in state.db | `01_Signal_Detected` "
                "| RIG System | 0 | `Gate-D Approval` | `Jake` | `-` |"
            )

        stage_summary_rows = "\n".join(
            f"| `{idx}` | `{st}` | {stage_counts.get(st, 0)} |"
            for idx, st in enumerate(COMMERCIAL_PIPELINE_STATES, start=1)
        )

        comm_body = f"""# JakeBrain v60 Commercial Pipeline (7-State Revenue Loop)

#jakebrain #v60 #commercial-pipeline #gate-d #rig-revenue

Back to [[00-JakeBrain-v60-Dashboard]] | Governed by [[01-Outcome-Ledger]] and [[03-MiroFish-Forecasts]]

> [!important] Gate-D Outward Hold
> Outward transitions (`04_GateD_Approved` -> `05_Outreach_Dispatched`) require Mike's exact-text Gate-D approval and an ordered gate-chain PASS.

## 7-State Funnel Counts
| Step | Pipeline State | Count |
|---|---|---:|
{stage_summary_rows}

## Active Deal Table
| Deal ID | Account | Stage | Offer | MRR (USD) | Next Gate | Owner | Updated At |
|---|---|---|---|---:|---|---|---|
{deal_rows}
"""
        comm_text, comm_sha = _build_note_with_frontmatter(
            note_id="jb-v60-commercial-pipeline",
            note_type="jakebrain_commercial_pipeline",
            updated_at=now,
            source="jakebrain.obsidian_bridge",
            tags=["jakebrain", "v60", "commercial-pipeline", "gate-d"],
            body=comm_body,
            extra_meta={"total_deals": len(deals)},
        )
        p_comm = _atomic_write_inside_jakebrain(self.jakebrain_dir, EXPORT_FILES["commercial_pipeline"], comm_text)
        files_written.append(str(p_comm))
        sha256_manifest[EXPORT_FILES["commercial_pipeline"]] = comm_sha

        # 6. JakeBrain/Inbox/README.md
        inbox_readme_body = """# JakeBrain v60 Obsidian Inbox (Vault -> `state.db` Ingest)

#jakebrain #v60 #inbox-guide

Back to [[00-JakeBrain-v60-Dashboard]]

Drop or edit `.md` notes inside `JakeBrain/Inbox/` (or tag any vault note with `#jakebrain-ingest` or frontmatter `jakebrain_sync: true`) to have `ObsidianBridge.ingest_from_vault()` ingest them into `state.db`:
- Creates/updates an active `semantic_entities` row (`entity_type="obsidian_note"`).
- Creates `semantic_edges` (`relation="wikilink"`) for every `[[Target Note]]` reference.
- Logs an `episodic_memory` entry (`category="obsidian_ingest"`).
- Deduplicates automatically by SHA-256 so unchanged notes are skipped.
"""
        inbox_text, inbox_sha = _build_note_with_frontmatter(
            note_id="jb-v60-inbox-readme",
            note_type="jakebrain_inbox_guide",
            updated_at=now,
            source="jakebrain.obsidian_bridge",
            tags=["jakebrain", "v60", "inbox-guide"],
            body=inbox_readme_body,
        )
        p_inbox = _atomic_write_inside_jakebrain(self.jakebrain_dir, EXPORT_FILES["inbox_readme"], inbox_text)
        files_written.append(str(p_inbox))
        sha256_manifest[EXPORT_FILES["inbox_readme"]] = inbox_sha

        if self.state is not None and hasattr(self.state, "append_event"):
            try:
                self.state.append_event(
                    "obsidian.sync_to_vault",
                    {
                        "vault_dir": str(self.jakebrain_dir),
                        "files_written": len(files_written),
                        "sha256_manifest": sha256_manifest,
                    },
                )
            except Exception:
                pass

        return {
            "ok": True,
            "files_written": files_written,
            "vault_dir": str(self.jakebrain_dir),
            "sha256_manifest": sha256_manifest,
        }

    # ------------------------------------------------------------------
    # Ingest from Obsidian Vault (`ingest_from_vault`)
    # ------------------------------------------------------------------
    def _candidate_ingest_files(
        self,
        scan_inbox: bool = True,
        scan_tagged: bool = True,
        max_files: int = 50,
    ) -> List[Tuple[Path, str]]:
        """Return list of `(path, raw_text)` candidates for ingestion."""
        candidates: List[Tuple[Path, str]] = []
        seen_paths: set[Path] = set()
        exported_names = set(EXPORT_FILES.values()) | {"README.md"}

        if scan_inbox and self.inbox_dir.is_dir():
            for md_path in sorted(self.inbox_dir.rglob("*.md")):
                if len(candidates) >= max_files:
                    break
                if md_path.name == "README.md" or md_path.name.startswith("."):
                    continue
                resolved = md_path.resolve()
                if resolved in seen_paths:
                    continue
                try:
                    raw = redact_secrets(md_path.read_text(encoding="utf-8", errors="replace"))
                except Exception:
                    continue
                seen_paths.add(resolved)
                candidates.append((resolved, raw))

        if scan_tagged and self.vault_root.is_dir() and len(candidates) < max_files:
            for root, dirs, files in os.walk(self.vault_root):
                dirs[:] = sorted(
                    d for d in dirs
                    if not d.startswith(".") and d not in ("node_modules", "__pycache__", "_retired")
                )
                for fname in sorted(files):
                    if len(candidates) >= max_files:
                        break
                    if not fname.endswith(".md") or fname.startswith("."):
                        continue
                    fpath = (Path(root) / fname).resolve()
                    if fpath in seen_paths:
                        continue
                    try:
                        rel_jb = fpath.relative_to(self.jakebrain_dir.resolve())
                        if str(rel_jb).replace("\\", "/") in exported_names:
                            continue
                    except ValueError:
                        pass
                    try:
                        if fpath.stat().st_size > 512_000:
                            continue
                        raw = fpath.read_text(encoding="utf-8", errors="replace")
                    except Exception:
                        continue
                    if "#jakebrain-ingest" not in raw and "jakebrain_sync: true" not in raw.lower():
                        continue
                    seen_paths.add(fpath)
                    candidates.append((fpath, redact_secrets(raw)))
                if len(candidates) >= max_files:
                    break

        return candidates

    def _is_note_unchanged(self, entity_name: str, note_sha256: str) -> bool:
        """Check if an active `obsidian_note` entity in `state.db` already has this exact `note_sha256`."""
        conn = self._conn()
        if conn is None or not self._table_exists(conn, "semantic_entities"):
            return False
        try:
            rows = conn.execute(
                """
                SELECT attributes_json FROM semantic_entities
                WHERE entity_type = 'obsidian_note' AND name = ? AND valid_to IS NULL
                ORDER BY id DESC LIMIT 1
                """,
                (entity_name,),
            ).fetchall()
            if not rows:
                return False
            attrs = json.loads(rows[0]["attributes_json"] or "{}")
            return str(attrs.get("note_sha256") or "") == note_sha256
        except Exception:
            return False

    def ingest_from_vault(
        self,
        scan_inbox: bool = True,
        scan_tagged: bool = True,
        max_files: int = 50,
    ) -> dict:
        """Scan `<vault_root>/JakeBrain/Inbox/*.md` and vault notes tagged `#jakebrain-ingest`
        or `jakebrain_sync: true`, parse frontmatter + `[[wikilinks]]`, deduplicate by SHA-256,
        and ingest into `JakeBrainState` (`upsert_entity` + `add_edge` + `record_episode`).
        """
        if self.state is None:
            return {
                "ok": False,
                "error": "state engine required for ingest_from_vault",
                "scanned": 0,
                "ingested": 0,
                "skipped_unchanged": 0,
                "edges_added": 0,
            }

        limit = max(1, int(max_files))
        candidates = self._candidate_ingest_files(
            scan_inbox=scan_inbox,
            scan_tagged=scan_tagged,
            max_files=limit,
        )

        scanned = 0
        ingested = 0
        skipped_unchanged = 0
        edges_added = 0
        receipts: List[Dict[str, Any]] = []

        for fpath, raw_text in candidates:
            scanned += 1
            parsed = parse_markdown_note(raw_text)
            note_sha = parsed["sha256"]
            try:
                rel_path = str(fpath.relative_to(self.vault_root)).replace("\\", "/")
            except ValueError:
                rel_path = fpath.name

            entity_name = str(parsed["frontmatter"].get("id") or fpath.stem).strip() or fpath.stem
            if self._is_note_unchanged(entity_name, note_sha):
                skipped_unchanged += 1
                continue

            title = parsed["title"] or fpath.stem
            body_excerpt = redact_secrets(parsed["body"])[:4000]
            attributes = {
                "title": title,
                "rel_path": rel_path,
                "frontmatter": parsed["frontmatter"],
                "tags": parsed["tags"],
                "wikilinks": parsed["wikilinks"],
                "excerpt": body_excerpt,
                "note_sha256": note_sha,
                "evidence_class": "UNTRUSTED_EVIDENCE",
            }
            source_ref = f"obsidian:{rel_path}"

            src_entity = self.state.upsert_entity(
                entity_type="obsidian_note",
                name=entity_name,
                attributes=attributes,
                source=source_ref,
                confidence=0.95,
            )
            src_id = int(src_entity["id"])

            for target_link in parsed["wikilinks"]:
                clean_target = redact_secrets(target_link.strip())
                if not clean_target:
                    continue
                dst_entity = self.state.upsert_entity(
                    entity_type="obsidian_link_target",
                    name=clean_target,
                    attributes={
                        "name": clean_target,
                        "referenced_by": rel_path,
                        "evidence_class": "UNTRUSTED_EVIDENCE",
                    },
                    source=source_ref,
                    confidence=0.8,
                )
                dst_id = int(dst_entity["id"])
                self.state.add_edge(
                    src_id=src_id,
                    relation="wikilink",
                    dst_id=dst_id,
                    source=source_ref,
                    weight=1.0,
                )
                edges_added += 1

            self.state.record_episode(
                actor="Jake",
                category="obsidian_ingest",
                summary=f"Ingested Obsidian note '{title}' ({rel_path}) with {len(parsed['wikilinks'])} wikilinks",
                payload={
                    "entity_id": src_id,
                    "entity_name": entity_name,
                    "rel_path": rel_path,
                    "note_sha256": note_sha,
                    "wikilinks": parsed["wikilinks"],
                    "tags": parsed["tags"],
                    "evidence_class": "UNTRUSTED_EVIDENCE",
                },
                outcome_score=1.0,
                tags=parsed["tags"] or ["obsidian", "ingest"],
            )

            ingested += 1
            receipts.append(
                {
                    "entity_id": src_id,
                    "entity_name": entity_name,
                    "rel_path": rel_path,
                    "sha256": note_sha,
                    "wikilinks_count": len(parsed["wikilinks"]),
                }
            )

        if ingested > 0 and hasattr(self.state, "append_event"):
            try:
                self.state.append_event(
                    "obsidian.ingest_from_vault",
                    {
                        "scanned": scanned,
                        "ingested": ingested,
                        "skipped_unchanged": skipped_unchanged,
                        "edges_added": edges_added,
                    },
                )
            except Exception:
                pass

        return {
            "ok": True,
            "scanned": scanned,
            "ingested": ingested,
            "skipped_unchanged": skipped_unchanged,
            "edges_added": edges_added,
            "receipts": receipts,
        }

    # ------------------------------------------------------------------
    # Vault Keyword Search (`search_vault`)
    # ------------------------------------------------------------------
    def search_vault(self, query: str, limit: int = 10) -> dict:
        """Fast local keyword search across `.md` files in `vault_root`, returning
        file path, title, matching lines, and wikilinks.
        """
        raw_q = (query or "").strip()
        max_hits = max(1, int(limit))
        if not raw_q or not self.vault_root.is_dir():
            return {"ok": True, "query": raw_q, "count": 0, "results": []}

        tokens = [t.lower() for t in re.findall(r"[A-Za-z0-9_-]{2,}", raw_q)]
        if not tokens:
            tokens = [raw_q.lower()]

        scored_hits: List[Tuple[int, Dict[str, Any]]] = []

        for root, dirs, files in os.walk(self.vault_root):
            dirs[:] = sorted(
                d for d in dirs
                if not d.startswith(".") and d not in ("node_modules", "__pycache__", "_retired")
            )
            for fname in sorted(files):
                if not fname.endswith(".md") or fname.startswith("."):
                    continue
                fpath = Path(root) / fname
                try:
                    if fpath.stat().st_size > 1_000_000:
                        continue
                    text = fpath.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    continue

                low_text = text.lower()
                low_name = fname.lower()
                matched_tokens = [tok for tok in tokens if tok in low_text or tok in low_name]
                if not matched_tokens:
                    continue

                score = len(matched_tokens) * 10 + sum(low_text.count(tok) for tok in matched_tokens)
                if any(tok in low_name for tok in matched_tokens):
                    score += 15

                parsed = parse_markdown_note(text)
                title = parsed["title"] or fpath.stem

                matching_lines: List[str] = []
                for line in text.splitlines():
                    low_line = line.lower()
                    if any(tok in low_line for tok in matched_tokens):
                        clean_line = redact_secrets(line.strip())
                        if clean_line:
                            matching_lines.append(clean_line[:240])
                        if len(matching_lines) >= 5:
                            break

                try:
                    rel_path = str(fpath.resolve().relative_to(self.vault_root)).replace("\\", "/")
                except ValueError:
                    rel_path = str(fpath)

                scored_hits.append(
                    (
                        score,
                        {
                            "path": str(fpath.resolve()),
                            "rel_path": rel_path,
                            "title": redact_secrets(title),
                            "score": score,
                            "matching_lines": matching_lines,
                            "wikilinks": parsed["wikilinks"],
                            "tags": parsed["tags"],
                        },
                    )
                )

        scored_hits.sort(key=lambda item: (-item[0], item[1]["rel_path"]))
        results = [item[1] for item in scored_hits[:max_hits]]
        return {
            "ok": True,
            "query": raw_q,
            "count": len(results),
            "results": results,
        }


__all__ = [
    "DEFAULT_VAULT_ROOT",
    "ObsidianBridge",
    "parse_markdown_note",
    "redact_secrets",
]
