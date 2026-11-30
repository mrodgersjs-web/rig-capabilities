#!/usr/bin/env python3
"""JakeBrain v60 Era 2: Commercial 7-State Offer Machine & Pre-Gate-D Reject Filter.

Implements the governed inward-only commercial pipeline (`commercial_deals`) for
RIG offers (default pilot `client-relay-247`):
  drafted -> approved -> sent -> replied -> met -> invoiced | dead

Hard floors enforced deterministically using Python 3 stdlib only:
1. Strict Gate-D: `approved` requires a non-empty `mike_exact_text_hash`;
   `sent` is refused unless current state is `approved` AND caller supplies a
   matching `mike_exact_text_hash`. Never dispatches emails or messages.
2. Strict No-Oracle / Matt Colmia floor (`doctrine/no-oracle.md`): hard-blocks
   any prospect, company, or draft targeting Oracle or Matt Colmia while
   carving out `oraclecloud` ATS hosts when the named employer is not Oracle.
3. SlopMonster Banned Words (`SOUL.md`): rejects drafts containing banned AI
   slop roots (`unlock, empower, synergy, leverage, disrupt, hustle, utilize,
   iterate, optimize`).
4. Graveyard & Gate-D Diff Pre-Filter: scans drafts against `graveyard_ledger`
   dead-ends and frequent `gate_d_diffs` rejection tags (gracefully degrading
   when optional sibling tables are absent).
5. 14-Day Outcome-or-Death Cycle Scorecard: computes funnel counts, reply and
   meeting rates, invoiced revenue, template reply yields, and `CONTINUE` /
   `KILL_REVIEW` / `SIGNED` verdict.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sqlite3
import sys
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

RUNTIME_DIR = Path(__file__).resolve().parent
if str(RUNTIME_DIR) not in sys.path:
    sys.path.insert(0, str(RUNTIME_DIR))

from state_engine import JakeBrainState, canonical_json, sha256_hex, utc_now_iso  # noqa: E402

VALID_STATES: Tuple[str, ...] = (
    "drafted",
    "approved",
    "sent",
    "replied",
    "met",
    "invoiced",
    "dead",
)

BANNED_WORDS: Tuple[str, ...] = (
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

DEFAULT_OFFER = "client-relay-247"

VALID_TRANSITIONS: Dict[str, Tuple[str, ...]] = {
    "drafted": ("approved", "dead"),
    "approved": ("sent", "dead"),
    "sent": ("replied", "dead"),
    "replied": ("met", "dead"),
    "met": ("invoiced", "dead"),
    "invoiced": (),
    "dead": (),
}

NEXT_GATE_BY_STATE: Dict[str, str] = {
    "drafted": "Gate-D Approval",
    "approved": "Authorized Dispatch",
    "sent": "Await Prospect Reply",
    "replied": "Book Discovery Meeting",
    "met": "Issue Invoice",
    "invoiced": "Signed & Invoiced",
    "dead": "Closed Dead",
}

_BANNED_PATTERNS: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    ("unlock", re.compile(r"\bunlock(?:s|ed|ing)?\b", re.IGNORECASE)),
    ("empower", re.compile(r"\bempower(?:s|ed|ing|ment)?\b", re.IGNORECASE)),
    ("synergy", re.compile(r"\bsynerg(?:y|ies|istic|ize|ized|izing)\b", re.IGNORECASE)),
    ("leverage", re.compile(r"\bleverag(?:e|es|ed|ing)\b", re.IGNORECASE)),
    ("disrupt", re.compile(r"\bdisrupt(?:s|ed|ing|ive|ion|or|ors)?\b", re.IGNORECASE)),
    ("hustle", re.compile(r"\bhustl(?:e|es|ed|ing|er|ers)\b", re.IGNORECASE)),
    ("utilize", re.compile(r"\butiliz(?:e|es|ed|ing|ation)\b", re.IGNORECASE)),
    ("iterate", re.compile(r"\biterat(?:e|es|ed|ing|ion|ions|ive)\b", re.IGNORECASE)),
    ("optimize", re.compile(r"\boptimiz(?:e|es|ed|ing|ation|ations|er)\b", re.IGNORECASE)),
)

_MATT_COLMIA_RE = re.compile(
    r"\bmatt(?:hew)?[\s._-]*colmia\b|\bcolmia[\s,._-]+matt(?:hew)?\b",
    re.IGNORECASE,
)
_ORACLE_EMAIL_OR_DOMAIN_RE = re.compile(
    r"@[a-z0-9.-]*\boracle\.(?:com|io|net|org)\b|(?:https?://)?(?:www\.)?oracle\.com\b",
    re.IGNORECASE,
)
_ORACLECLOUD_HOST_RE = re.compile(
    r"\b([a-z0-9_-]+(?:\.[a-z0-9_-]+)*)?[-.]?oraclecloud(?:\.com)?\b",
    re.IGNORECASE,
)
_ORACLE_WORD_RE = re.compile(r"\boracle\b", re.IGNORECASE)
_ORACLE_OWN_ATS_PREFIXES: Set[str] = {"oracle", "eeho", "oci", "netsuite", "cerner"}

_STOPWORDS: Set[str] = {
    "about", "after", "again", "against", "also", "always", "among", "another",
    "because", "been", "before", "being", "below", "between", "both", "build",
    "built", "call", "chat", "check", "client", "clients", "company", "contact",
    "could", "does", "doing", "done", "dont", "draft", "each", "email", "emails",
    "every", "first", "from", "good", "great", "have", "having", "hello", "help",
    "here", "high", "into", "just", "keep", "know", "last", "lead", "leads",
    "like", "line", "look", "looking", "make", "many", "message", "messages",
    "mike", "more", "most", "much", "must", "name", "need", "never", "next",
    "note", "notes", "only", "open", "other", "outbound", "outreach", "over",
    "part", "people", "quick", "reach", "reaching", "really", "relay", "reply",
    "right", "rule", "same", "send", "sending", "sent", "should", "some", "still",
    "such", "sure", "take", "talk", "team", "than", "thank", "thanks", "that",
    "their", "them", "then", "there", "these", "they", "this", "those", "through",
    "time", "today", "under", "until", "upon", "very", "want", "wanted", "week",
    "well", "were", "what", "when", "where", "which", "while", "with", "within",
    "without", "work", "working", "would", "your", "yours",
    "around", "instead", "rather", "whether", "before", "afterward",
}

COMMERCIAL_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS commercial_deals (
    deal_id TEXT PRIMARY KEY,
    prospect TEXT NOT NULL,
    company TEXT NOT NULL,
    offer TEXT NOT NULL DEFAULT 'client-relay-247',
    channel TEXT NOT NULL DEFAULT 'email',
    state TEXT NOT NULL DEFAULT 'drafted',
    draft_text TEXT NOT NULL DEFAULT '',
    draft_sha256 TEXT NOT NULL DEFAULT '',
    template_id TEXT NOT NULL DEFAULT 'default',
    decision_id TEXT,
    mike_exact_text_hash TEXT,
    amount_usd REAL NOT NULL DEFAULT 0.0,
    value_usd REAL NOT NULL DEFAULT 0.0,
    notes TEXT NOT NULL DEFAULT '',
    prefilter_verdict TEXT NOT NULL DEFAULT 'PASS',
    prefilter_json TEXT NOT NULL DEFAULT '{}',
    history_json TEXT NOT NULL DEFAULT '[]',
    next_gate TEXT NOT NULL DEFAULT 'Gate-D Approval',
    owner TEXT NOT NULL DEFAULT 'Jake',
    approved_at TEXT,
    sent_at TEXT,
    replied_at TEXT,
    met_at TEXT,
    invoiced_at TEXT,
    dead_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_commercial_offer_state ON commercial_deals(offer, state);
CREATE INDEX IF NOT EXISTS idx_commercial_updated ON commercial_deals(updated_at DESC);
"""


def _parse_iso_utc(value: Optional[str]) -> Optional[dt.datetime]:
    if not value:
        return None
    raw = str(value).strip()
    if not raw:
        return None
    try:
        parsed = dt.datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.astimezone(dt.timezone.utc)
    except ValueError:
        return None


def _meaningful_tokens(text: str) -> List[str]:
    tokens = re.findall(r"[A-Za-z0-9_]+", (text or "").lower())
    out: List[str] = []
    seen: Set[str] = set()
    for tok in tokens:
        if len(tok) < 4 or tok in _STOPWORDS or tok.isdigit():
            continue
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    return out


class CommercialLoop:
    """Governed 7-state commercial offer machine + pre-Gate-D reject filter."""

    def __init__(self, state: Any = None) -> None:
        self.state = state if state is not None else JakeBrainState()
        self._init_tables()

    def _conn(self) -> sqlite3.Connection:
        if isinstance(self.state, sqlite3.Connection):
            self.state.row_factory = sqlite3.Row
            return self.state
        conn = self.state.connect()
        conn.row_factory = sqlite3.Row
        return conn

    def _append_event(self, event_type: str, payload: Dict[str, Any]) -> None:
        if hasattr(self.state, "append_event") and callable(self.state.append_event):
            try:
                self.state.append_event(event_type, payload, actor="Jake")
            except Exception:
                pass

    def _table_exists(self, table_name: str) -> bool:
        row = self._conn().execute(
            "SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name = ?",
            (table_name,),
        ).fetchone()
        return row is not None

    def _table_columns(self, table_name: str) -> Set[str]:
        if not self._table_exists(table_name):
            return set()
        rows = self._conn().execute(f"PRAGMA table_info({table_name})").fetchall()
        return {str(r[1]) for r in rows}

    def _init_tables(self) -> None:
        conn = self._conn()
        conn.executescript(COMMERCIAL_SCHEMA_SQL)

    # ------------------------------------------------------------------
    # Pre-Gate-D Reject Filter
    # ------------------------------------------------------------------
    def _check_no_oracle_floor(self, draft_text: str, prospect: str, company: str) -> List[str]:
        """Enforce doctrine/no-oracle.md: block Oracle & Matt Colmia, allow non-Oracle oraclecloud ATS."""
        blocks: List[str] = []
        combined = f"{prospect}\n{company}\n{draft_text}"

        if _MATT_COLMIA_RE.search(combined):
            blocks.append("no_oracle:Matt Colmia is permanently blocked by name (doctrine/no-oracle.md)")

        if _ORACLE_EMAIL_OR_DOMAIN_RE.search(combined):
            blocks.append("no_oracle:Oracle domain/email contact is forbidden (doctrine/no-oracle.md)")

        # Evaluate company first: strip valid non-Oracle oraclecloud ATS tokens.
        company_clean = (company or "").strip()
        company_without_ats = company_clean
        oracle_owned_ats = False

        for match in _ORACLECLOUD_HOST_RE.finditer(combined):
            prefix = (match.group(1) or "").strip(".-_").lower()
            first_seg = prefix.split(".")[0].split("-")[0] if prefix else ""
            if first_seg in _ORACLE_OWN_ATS_PREFIXES:
                oracle_owned_ats = True

        if company_clean:
            company_without_ats = _ORACLECLOUD_HOST_RE.sub(" ", company_clean)
            # Also allow explicit ATS host annotations like "UCSF (Oracle Cloud ATS)" when non-Oracle company named
            company_without_ats = re.sub(
                r"\boracle\s+(?:cloud|hcm|recruiting\s+cloud|rc)\s+ats\b",
                " ",
                company_without_ats,
                flags=re.IGNORECASE,
            )

        is_oracle_employer = bool(_ORACLE_WORD_RE.search(company_without_ats)) or oracle_owned_ats
        if company_clean and re.fullmatch(r"oraclecloud(?:\.com)?", company_clean.lower()):
            is_oracle_employer = True

        if is_oracle_employer:
            blocks.append(f"no_oracle:Oracle employer target blocked ({company_clean or 'Oracle'})")
            return blocks

        # Check prospect field (allowing non-Oracle oraclecloud ATS tags if any)
        prospect_without_ats = _ORACLECLOUD_HOST_RE.sub(" ", prospect or "")
        if _ORACLE_WORD_RE.search(prospect_without_ats):
            blocks.append(f"no_oracle:Oracle prospect target blocked ({prospect.strip()})")

        # Check draft body after stripping non-Oracle oraclecloud ATS host URLs/tokens
        draft_without_ats = _ORACLECLOUD_HOST_RE.sub(" ", draft_text or "")
        draft_without_ats = re.sub(
            r"\boracle\s+(?:cloud|hcm|recruiting\s+cloud|rc)\s+ats\b",
            " ",
            draft_without_ats,
            flags=re.IGNORECASE,
        )
        if _ORACLE_WORD_RE.search(draft_without_ats):
            blocks.append("no_oracle:Draft references/targets Oracle (doctrine/no-oracle.md)")

        return blocks

    def _check_banned_words(self, draft_text: str) -> List[str]:
        found: List[str] = []
        text = draft_text or ""
        for canonical_word, pattern in _BANNED_PATTERNS:
            if pattern.search(text):
                found.append(canonical_word)
        return found

    def _check_graveyard(
        self, draft_text: str, prospect: str, company: str, channel: str
    ) -> Tuple[List[Dict[str, Any]], List[str], List[str]]:
        """Match draft against graveyard_ledger via FTS5 + meaningful token/phrase overlap."""
        hits: List[Dict[str, Any]] = []
        blocks: List[str] = []
        warnings: List[str] = []
        if not self._table_exists("graveyard_ledger"):
            return hits, blocks, warnings

        conn = self._conn()
        context_text = f"{prospect} {company} {channel} {draft_text}".strip()
        draft_low = context_text.lower()
        draft_tokens = set(_meaningful_tokens(context_text))
        if not draft_tokens and not draft_low:
            return hits, blocks, warnings

        candidate_rows: Dict[int, sqlite3.Row] = {}
        if self._table_exists("graveyard_fts") and draft_tokens:
            fts_terms = " OR ".join(f'"{tok}"*' for tok in list(draft_tokens)[:32])
            try:
                fts_rows = conn.execute(
                    """
                    SELECT g.*
                    FROM graveyard_fts
                    JOIN graveyard_ledger g ON g.id = graveyard_fts.rowid
                    WHERE graveyard_fts MATCH ?
                    ORDER BY g.hits DESC, g.id DESC
                    LIMIT 50
                    """,
                    (fts_terms,),
                ).fetchall()
                for r in fts_rows:
                    candidate_rows[int(r["id"])] = r
            except sqlite3.Error:
                pass

        for r in conn.execute(
            "SELECT * FROM graveyard_ledger ORDER BY hits DESC, id DESC LIMIT 100"
        ).fetchall():
            candidate_rows.setdefault(int(r["id"]), r)

        for row in candidate_rows.values():
            approach = str(row["approach"] or "")
            failure_reason = str(row["failure_reason"] or "")
            root_cause = str(row["root_cause"] or "")
            rule = str(row["never_repeat_rule"] or "")
            row_hits = int(row["hits"] or 1)

            primary_tokens = _meaningful_tokens(f"{approach} {rule}")
            all_gy_tokens = _meaningful_tokens(f"{approach} {rule} {failure_reason} {root_cause}")
            if not all_gy_tokens:
                continue

            matched = [t for t in all_gy_tokens if t in draft_tokens]
            primary_matched = [t for t in primary_tokens if t in draft_tokens]

            # Check consecutive 2-word meaningful phrase match from approach or rule
            phrase_match = False
            for src_text in (approach.lower(), rule.lower()):
                src_words = [w for w in re.findall(r"[a-z0-9_]+", src_text) if len(w) >= 3 and w not in _STOPWORDS]
                for idx in range(len(src_words) - 1):
                    bigram = f"{src_words[idx]} {src_words[idx + 1]}"
                    if bigram in draft_low:
                        phrase_match = True
                        break
                if app_clean := approach.strip().lower():
                    if len(app_clean) >= 6 and app_clean in draft_low:
                        phrase_match = True

            # Scope BLOCK to commercial/outreach/copy graveyard rules, or high-density
            # (>=35% primary token overlap with >=3 matched primary tokens) so generic
            # infra/ops rules sharing common 4-letter English words do not false-block outreach.
            gy_blob_low = f"{approach} {rule} {failure_reason} {root_cause}".lower()
            is_outreach_scoped = bool(
                re.search(
                    r"\b(?:calendly|cold\s+intro|first\s+touch|outreach|prospect|reply\s+rate|email\s+draft|linkedin\s+dm|booking\s+link|price\s+leak|cm3\s+profit)\b",
                    f"{approach} {rule}".lower(),
                )
            )
            min_primary_needed = (
                (1 if len(primary_tokens) == 1 else 2)
                if is_outreach_scoped
                else max(4, int(len(primary_tokens) * 0.35 + 0.999))
            )
            is_strong_hit = (phrase_match and is_outreach_scoped) or (
                len(primary_tokens) > 0 and len(primary_matched) >= min_primary_needed
            )
            is_weak_hit = not is_strong_hit and (phrase_match or len(matched) >= 3)

            if not (is_strong_hit or is_weak_hit):
                continue

            severity = "BLOCK" if is_strong_hit else "WARN"
            hit_entry = {
                "id": int(row["id"]),
                "fingerprint": str(row["fingerprint"]),
                "approach": approach,
                "never_repeat_rule": rule,
                "hits": row_hits,
                "matched_tokens": matched,
                "severity": severity,
            }
            hits.append(hit_entry)
            msg = f"graveyard:{row['fingerprint']}:{rule or approach}"
            if severity == "BLOCK":
                blocks.append(msg)
            else:
                warnings.append(msg)

        return hits, blocks, warnings

    @staticmethod
    def _tag_matches_draft(tag: str, draft_text: str, channel: str) -> Optional[str]:
        norm = tag.strip().lower().replace("-", "_").replace(" ", "_")
        text = draft_text or ""
        text_low = text.lower()
        word_count = len(text.split())

        if norm in ("too_long", "wall_of_text", "wordy", "length") and (word_count > 140 or len(text) > 900):
            return f"draft length ({word_count} words) triggers frequent rejection tag '{tag}'"
        if norm in ("em_dash", "emdash", "no_em_dash") and ("\u2014" in text or "--" in text):
            return f"draft contains em-dash triggering frequent rejection tag '{tag}'"
        if norm in ("emoji", "emojis", "no_emoji") and re.search(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", text):
            return f"draft contains emoji triggering frequent rejection tag '{tag}'"
        if norm in ("calendar_link", "calendly", "premature_link", "booking_link") and re.search(
            r"calendly\.com|cal\.com/|hubspot\.com/meetings", text_low
        ):
            return f"draft includes booking link triggering frequent rejection tag '{tag}'"
        if norm in ("generic_opener", "ai_opener", "hope_this_finds_you") and re.search(
            r"hope this (?:email |note |message )?finds you|hope you(?:'re| are) doing well",
            text_low,
        ):
            return f"draft uses generic opener triggering frequent rejection tag '{tag}'"
        if norm in ("exclamation_spam", "hype", "too_enthusiastic") and text.count("!") >= 2:
            return f"draft uses multiple exclamation marks triggering frequent rejection tag '{tag}'"
        if norm in ("fake_urgency", "act_now", "urgency") and re.search(
            r"\b(?:act now|limited time|spots? left|last chance)\b", text_low
        ):
            return f"draft uses urgency cliche triggering frequent rejection tag '{tag}'"
        if norm in ("unverified_claim", "guaranteed", "overclaim") and re.search(
            r"\b(?:100%\s+guaranteed|guaranteed\s+roi|10x\s+your)\b", text_low
        ):
            return f"draft contains unverified claim triggering frequent rejection tag '{tag}'"
        if norm in ("slop", "ai_slop") and any(p.search(text) for _, p in _BANNED_PATTERNS):
            return f"draft contains AI slop triggering frequent rejection tag '{tag}'"

        # Direct phrase match on normalized tag text (>= 4 chars)
        phrase = tag.strip().lower().replace("_", " ").replace("-", " ").strip()
        if len(phrase) >= 4 and phrase not in ("other", "none", "general", "rejected", "draft", channel.lower()):
            if phrase in text_low:
                return f"draft matches frequent rejection tag phrase '{tag}'"
        return None

    def _check_gate_d_diffs(
        self, draft_text: str, channel: str
    ) -> Tuple[List[Dict[str, Any]], List[str], List[str]]:
        """Check frequent rejection tags from gate_d_diffs when table is present."""
        hits: List[Dict[str, Any]] = []
        blocks: List[str] = []
        warnings: List[str] = []
        cols = self._table_columns("gate_d_diffs")
        if not cols:
            return hits, blocks, warnings

        tag_candidates = [
            c
            for c in (
                "rejection_reason_tag",
                "rejection_tags",
                "rejection_tags_json",
                "rejection_tag",
                "diff_tags",
                "tags",
                "tags_json",
                "rejection_reason",
                "reason",
            )
            if c in cols
        ]
        if not tag_candidates:
            return hits, blocks, warnings

        conn = self._conn()
        select_cols = list(tag_candidates)
        if "approved" in cols:
            select_cols.append("approved")
        if "verdict" in cols:
            select_cols.append("verdict")

        try:
            rows = conn.execute(f"SELECT {', '.join(select_cols)} FROM gate_d_diffs LIMIT 1000").fetchall()
        except sqlite3.Error:
            return hits, blocks, warnings

        tag_counts: Dict[str, int] = {}
        for row in rows:
            row_dict = dict(row)
            if "approved" in row_dict and row_dict["approved"] not in (None, 0, False, "0", "false"):
                continue
            if "verdict" in row_dict and str(row_dict["verdict"] or "").upper() in ("APPROVED", "PASS"):
                continue

            extracted: Set[str] = set()
            for col in tag_candidates:
                raw_val = row_dict.get(col)
                if raw_val is None:
                    continue
                raw_str = str(raw_val).strip()
                if not raw_str:
                    continue
                if raw_str.startswith("["):
                    try:
                        parsed = json.loads(raw_str)
                        if isinstance(parsed, list):
                            for item in parsed:
                                if str(item).strip():
                                    extracted.add(str(item).strip())
                            continue
                    except Exception:
                        pass
                for part in raw_str.split(","):
                    clean = part.strip()
                    if clean:
                        extracted.add(clean)

            for tag in extracted:
                tag_counts[tag] = tag_counts.get(tag, 0) + 1

        # Frequent rejection tags = appearing >= 2 times across rejected/edited Gate-D rows
        for tag, count in sorted(tag_counts.items(), key=lambda kv: (-kv[1], kv[0])):
            if count < 2:
                continue
            match_reason = self._tag_matches_draft(tag, draft_text, channel)
            if match_reason is None:
                continue
            severity = "BLOCK" if count >= 4 else "WARN"
            hits.append(
                {
                    "tag": tag,
                    "count": count,
                    "reason": match_reason,
                    "severity": severity,
                }
            )
            msg = f"gate_d_diff:{tag}(n={count}):{match_reason}"
            if severity == "BLOCK":
                blocks.append(msg)
            else:
                warnings.append(msg)

        return hits, blocks, warnings

    def prefilter_draft(
        self,
        draft_text: str,
        prospect: str = "",
        company: str = "",
        channel: str = "email",
    ) -> Dict[str, Any]:
        """Scan an outward draft before Gate-D queueing. Never sends anything."""
        blocks: List[str] = []
        warnings: List[str] = []

        # 1. Hard Floor: No-Oracle / Matt Colmia
        blocks.extend(self._check_no_oracle_floor(draft_text=draft_text, prospect=prospect, company=company))

        # 2. Banned AI Slop Words
        banned_found = self._check_banned_words(draft_text)
        for word in banned_found:
            blocks.append(f"banned_word:{word}")

        # 3. Graveyard Ledger FTS / Keyword Matches
        graveyard_hits, gy_blocks, gy_warnings = self._check_graveyard(
            draft_text=draft_text,
            prospect=prospect,
            company=company,
            channel=channel,
        )
        blocks.extend(gy_blocks)
        warnings.extend(gy_warnings)

        # 4. Gate-D Diffs Frequent Rejection Tags (if table exists)
        diff_pattern_hits, diff_blocks, diff_warnings = self._check_gate_d_diffs(
            draft_text=draft_text,
            channel=channel,
        )
        blocks.extend(diff_blocks)
        warnings.extend(diff_warnings)

        if blocks:
            verdict = "BLOCK"
            passed = False
        elif warnings:
            verdict = "WARN"
            passed = True
        else:
            verdict = "PASS"
            passed = True

        return {
            "ok": True,
            "passed": passed,
            "verdict": verdict,
            "blocks": blocks,
            "warnings": warnings,
            "graveyard_hits": graveyard_hits,
            "diff_pattern_hits": diff_pattern_hits,
            "banned_words_found": banned_found,
        }

    # ------------------------------------------------------------------
    # 7-State Commercial Machine
    # ------------------------------------------------------------------
    @staticmethod
    def _row_to_deal(row: sqlite3.Row) -> Dict[str, Any]:
        d = dict(row)
        try:
            d["prefilter"] = json.loads(d.get("prefilter_json") or "{}")
        except Exception:
            d["prefilter"] = {}
        try:
            d["history"] = json.loads(d.get("history_json") or "[]")
        except Exception:
            d["history"] = []
        return d

    def get_deal(self, deal_id: str) -> Optional[Dict[str, Any]]:
        row = self._conn().execute(
            "SELECT * FROM commercial_deals WHERE deal_id = ?",
            (deal_id,),
        ).fetchone()
        return self._row_to_deal(row) if row is not None else None

    def create_deal(
        self,
        prospect: str,
        company: str,
        offer: str = DEFAULT_OFFER,
        channel: str = "email",
        draft_text: str = "",
        template_id: str = "default",
        decision_id: str | None = None,
    ) -> Dict[str, Any]:
        """Create a commercial deal in `drafted` state after passing prefilter_draft."""
        prefilter = self.prefilter_draft(
            draft_text=draft_text,
            prospect=prospect,
            company=company,
            channel=channel,
        )
        if prefilter["verdict"] == "BLOCK":
            self._append_event(
                "commercial.deal.blocked",
                {
                    "prospect": prospect,
                    "company": company,
                    "offer": offer,
                    "channel": channel,
                    "blocks": prefilter["blocks"],
                },
            )
            return {
                "ok": False,
                "blocked": True,
                "prefilter": prefilter,
            }

        now = utc_now_iso()
        deal_id = f"deal-{uuid.uuid4().hex[:12]}"
        draft_hash = sha256_hex(draft_text or "")
        clean_offer = (offer or DEFAULT_OFFER).strip() or DEFAULT_OFFER
        clean_tpl = (template_id or "default").strip() or "default"
        history = [{"from": None, "to": "drafted", "ts": now, "notes": "deal drafted"}]

        conn = self._conn()
        conn.execute(
            """
            INSERT INTO commercial_deals (
                deal_id, prospect, company, offer, channel, state,
                draft_text, draft_sha256, template_id, decision_id,
                mike_exact_text_hash, amount_usd, value_usd, notes,
                prefilter_verdict, prefilter_json, history_json,
                next_gate, owner, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, 'drafted', ?, ?, ?, ?, NULL, 0.0, 0.0, '', ?, ?, ?, ?, 'Jake', ?, ?)
            """,
            (
                deal_id,
                (prospect or "").strip(),
                (company or "").strip(),
                clean_offer,
                (channel or "email").strip(),
                draft_text or "",
                draft_hash,
                clean_tpl,
                decision_id,
                prefilter["verdict"],
                canonical_json(prefilter),
                canonical_json(history),
                NEXT_GATE_BY_STATE["drafted"],
                now,
                now,
            ),
        )
        deal = self.get_deal(deal_id)
        self._append_event(
            "commercial.deal.created",
            {
                "deal_id": deal_id,
                "company": (company or "").strip(),
                "offer": clean_offer,
                "template_id": clean_tpl,
                "prefilter_verdict": prefilter["verdict"],
            },
        )
        return {
            "ok": True,
            "blocked": False,
            "deal_id": deal_id,
            "state": "drafted",
            "deal": deal,
            "prefilter": prefilter,
        }

    def _sync_outcome_ledger_if_present(
        self, decision_id: Optional[str], new_state: str, now: str
    ) -> None:
        """Best-effort inward status update when outcome_ledger exists and decision_id is linked."""
        if not decision_id or new_state not in ("replied", "met", "invoiced", "dead"):
            return
        cols = self._table_columns("outcome_ledger")
        if "decision_id" not in cols:
            return
        outcome_val = 1 if new_state in ("replied", "met", "invoiced") else 0
        sets: List[str] = []
        vals: List[Any] = []
        if "actual_outcome" in cols:
            sets.append("actual_outcome = ?")
            vals.append(outcome_val)
        elif "outcome" in cols:
            sets.append("outcome = ?")
            vals.append(outcome_val)
        if "resolved_at" in cols:
            sets.append("resolved_at = ?")
            vals.append(now)
        if not sets:
            return
        vals.append(decision_id)
        try:
            self._conn().execute(
                f"UPDATE outcome_ledger SET {', '.join(sets)} WHERE decision_id = ?",
                tuple(vals),
            )
        except sqlite3.Error:
            pass

    def transition(
        self,
        deal_id: str,
        new_state: str,
        mike_exact_text_hash: str | None = None,
        notes: str = "",
        amount_usd: float | None = None,
    ) -> Dict[str, Any]:
        """Advance a deal across valid states while enforcing strict Gate-D exact-text hashes."""
        target = (new_state or "").strip()
        if target not in VALID_STATES:
            return {
                "ok": False,
                "error": f"Invalid target state '{target}'; must be one of {VALID_STATES}",
            }

        deal = self.get_deal(deal_id)
        if deal is None:
            return {"ok": False, "error": f"Deal '{deal_id}' not found"}

        current = str(deal["state"])

        # Explicit Gate-D invariant checks before generic transition validation so error reasons are crystal-clear
        if target == "approved":
            clean_hash = (mike_exact_text_hash or "").strip()
            if not clean_hash:
                return {
                    "ok": False,
                    "gate_d_blocked": True,
                    "error": "Gate-D violation: transition to 'approved' requires a non-empty mike_exact_text_hash",
                }

        if target == "sent":
            stored_hash = str(deal.get("mike_exact_text_hash") or "").strip()
            supplied_hash = (mike_exact_text_hash or "").strip()
            if current != "approved":
                return {
                    "ok": False,
                    "gate_d_blocked": True,
                    "error": f"Gate-D violation: 'sent' requires state 'approved' first (current state: '{current}')",
                }
            if not stored_hash or not supplied_hash or supplied_hash != stored_hash:
                return {
                    "ok": False,
                    "gate_d_blocked": True,
                    "error": "Gate-D violation: 'sent' requires matching non-empty mike_exact_text_hash",
                }

        allowed = VALID_TRANSITIONS.get(current, ())
        if target not in allowed:
            return {
                "ok": False,
                "error": f"Invalid state transition '{current}' -> '{target}' (allowed: {allowed})",
            }

        if amount_usd is not None and float(amount_usd) < 0.0:
            return {"ok": False, "error": "amount_usd must be non-negative"}

        now = utc_now_iso()
        stored_hash_final = (
            (mike_exact_text_hash or "").strip()
            if target == "approved"
            else deal.get("mike_exact_text_hash")
        )
        new_amount = float(amount_usd) if amount_usd is not None else float(deal.get("amount_usd") or 0.0)
        new_notes = notes if notes else str(deal.get("notes") or "")

        history = list(deal.get("history") or [])
        history.append({"from": current, "to": target, "ts": now, "notes": notes or ""})

        milestone_col_map = {
            "approved": "approved_at",
            "sent": "sent_at",
            "replied": "replied_at",
            "met": "met_at",
            "invoiced": "invoiced_at",
            "dead": "dead_at",
        }
        milestone_col = milestone_col_map.get(target)
        milestone_clause = f", {milestone_col} = COALESCE({milestone_col}, ?)" if milestone_col else ""

        params: List[Any] = [
            target,
            stored_hash_final,
            new_amount,
            new_amount,
            new_notes,
            canonical_json(history),
            NEXT_GATE_BY_STATE[target],
            now,
        ]
        if milestone_col:
            params.append(now)
        params.append(deal_id)

        self._conn().execute(
            f"""
            UPDATE commercial_deals
            SET state = ?,
                mike_exact_text_hash = ?,
                amount_usd = ?,
                value_usd = ?,
                notes = ?,
                history_json = ?,
                next_gate = ?,
                updated_at = ?
                {milestone_clause}
            WHERE deal_id = ?
            """,
            tuple(params),
        )

        self._sync_outcome_ledger_if_present(deal.get("decision_id"), target, now)
        updated = self.get_deal(deal_id)
        self._append_event(
            "commercial.deal.transitioned",
            {
                "deal_id": deal_id,
                "from": current,
                "to": target,
                "amount_usd": new_amount,
            },
        )
        return {
            "ok": True,
            "deal_id": deal_id,
            "previous_state": current,
            "state": target,
            "deal": updated,
        }

    def list_deals(
        self,
        offer: str | None = None,
        state_filter: str | None = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """List commercial deals with optional offer and state filters."""
        clauses: List[str] = []
        params: List[Any] = []
        if offer is not None:
            clauses.append("offer = ?")
            params.append(offer)
        if state_filter is not None:
            clauses.append("state = ?")
            params.append(state_filter)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(max(1, int(limit)))
        rows = self._conn().execute(
            f"SELECT * FROM commercial_deals {where_sql} ORDER BY updated_at DESC, rowid DESC LIMIT ?",
            tuple(params),
        ).fetchall()
        return [self._row_to_deal(r) for r in rows]

    def cycle_scorecard(
        self,
        offer: str = DEFAULT_OFFER,
        cycle_days: int = 14,
    ) -> Dict[str, Any]:
        """Compute the 14-day Outcome-or-Death Cycle Scorecard for an offer."""
        days = max(1, int(cycle_days))
        now_dt = dt.datetime.now(dt.timezone.utc)
        cutoff_dt = now_dt - dt.timedelta(days=days)

        all_rows = self._conn().execute(
            "SELECT * FROM commercial_deals WHERE offer = ? ORDER BY created_at ASC, rowid ASC",
            (offer,),
        ).fetchall()
        all_deals = [self._row_to_deal(r) for r in all_rows]

        cycle_deals: List[Dict[str, Any]] = []
        oldest_created_dt: Optional[dt.datetime] = None
        for d in all_deals:
            c_dt = _parse_iso_utc(d.get("created_at"))
            u_dt = _parse_iso_utc(d.get("updated_at")) or c_dt
            if c_dt is not None and (oldest_created_dt is None or c_dt < oldest_created_dt):
                oldest_created_dt = c_dt
            if (c_dt and c_dt >= cutoff_dt) or (u_dt and u_dt >= cutoff_dt):
                cycle_deals.append(d)

        state_counts: Dict[str, int] = {st: 0 for st in VALID_STATES}
        sent_total = 0
        replied_total = 0
        met_total = 0
        invoiced_revenue = 0.0
        tpl_stats: Dict[str, Dict[str, Any]] = {}

        for d in cycle_deals:
            st = str(d.get("state") or "drafted")
            if st in state_counts:
                state_counts[st] += 1

            was_sent = bool(d.get("sent_at")) or st in ("sent", "replied", "met", "invoiced")
            was_replied = bool(d.get("replied_at")) or st in ("replied", "met", "invoiced")
            was_met = bool(d.get("met_at")) or st in ("met", "invoiced")

            if was_sent:
                sent_total += 1
            if was_replied:
                replied_total += 1
            if was_met:
                met_total += 1
            if st == "invoiced":
                invoiced_revenue += float(d.get("amount_usd") or 0.0)

            tpl = str(d.get("template_id") or "default")
            entry = tpl_stats.setdefault(
                tpl,
                {"template_id": tpl, "deals": 0, "sent": 0, "replied": 0, "met": 0, "invoiced": 0, "reply_yield": 0.0},
            )
            entry["deals"] += 1
            if was_sent:
                entry["sent"] += 1
            if was_replied:
                entry["replied"] += 1
            if was_met:
                entry["met"] += 1
            if st == "invoiced":
                entry["invoiced"] += 1

        for entry in tpl_stats.values():
            entry["reply_yield"] = round(entry["replied"] / entry["sent"], 4) if entry["sent"] > 0 else 0.0

        reply_rate = round(replied_total / sent_total, 4) if sent_total > 0 else 0.0
        meeting_rate = round(met_total / sent_total, 4) if sent_total > 0 else 0.0
        invoiced_revenue = round(invoiced_revenue, 2)
        dead_count = state_counts["dead"]

        sent_templates = [v for v in tpl_stats.values() if v["sent"] > 0]
        pool_templates = sent_templates if sent_templates else list(tpl_stats.values())
        top_template_id: Optional[str] = None
        bottom_template_id: Optional[str] = None
        if pool_templates:
            top_sorted = sorted(
                pool_templates,
                key=lambda x: (x["reply_yield"], x["replied"], x["sent"], x["template_id"]),
                reverse=True,
            )
            bottom_sorted = sorted(
                pool_templates,
                key=lambda x: (x["reply_yield"], x["replied"], -x["sent"], x["template_id"]),
            )
            top_template_id = str(top_sorted[0]["template_id"])
            bottom_template_id = str(bottom_sorted[0]["template_id"])

        # 14-day Outcome-or-Death evaluation: SIGNED | CONTINUE | KILL_REVIEW
        pilot_age_days = (
            (now_dt - oldest_created_dt).total_seconds() / 86400.0
            if oldest_created_dt is not None
            else 0.0
        )
        total_invoiced_all_time = sum(1 for d in all_deals if d.get("state") == "invoiced")
        active_non_dead_cycle = len(cycle_deals) - dead_count

        if state_counts["invoiced"] > 0 or total_invoiced_all_time > 0:
            status = "SIGNED"
        elif replied_total > 0 or met_total > 0:
            status = "CONTINUE"
        elif not all_deals:
            status = "KILL_REVIEW"
        elif pilot_age_days >= float(days):
            status = "KILL_REVIEW"
        elif len(cycle_deals) > 0 and active_non_dead_cycle == 0:
            status = "KILL_REVIEW"
        else:
            status = "CONTINUE"

        linked_outcomes = 0
        if self._table_exists("outcome_ledger") and "decision_id" in self._table_columns("outcome_ledger"):
            dec_ids = [str(d["decision_id"]) for d in cycle_deals if d.get("decision_id")]
            if dec_ids:
                placeholders = ",".join("?" for _ in dec_ids)
                try:
                    row = self._conn().execute(
                        f"SELECT COUNT(*) FROM outcome_ledger WHERE decision_id IN ({placeholders})",
                        tuple(dec_ids),
                    ).fetchone()
                    linked_outcomes = int(row[0]) if row else 0
                except sqlite3.Error:
                    linked_outcomes = 0

        return {
            "ok": True,
            "offer": offer,
            "cycle_days": days,
            "total_deals": len(cycle_deals),
            "state_counts": state_counts,
            "sent_count": sent_total,
            "replied_count": replied_total,
            "met_count": met_total,
            "reply_rate": reply_rate,
            "meeting_rate": meeting_rate,
            "invoiced_revenue": invoiced_revenue,
            "dead_count": dead_count,
            "top_template_id": top_template_id,
            "bottom_template_id": bottom_template_id,
            "top_template": top_template_id,
            "bottom_template": bottom_template_id,
            "template_yields": tpl_stats,
            "status": status,
            "outcome_or_death_status": status,
            "pilot_age_days": round(pilot_age_days, 2),
            "linked_outcomes_count": linked_outcomes,
        }


__all__ = [
    "VALID_STATES",
    "BANNED_WORDS",
    "DEFAULT_OFFER",
    "VALID_TRANSITIONS",
    "CommercialLoop",
]
