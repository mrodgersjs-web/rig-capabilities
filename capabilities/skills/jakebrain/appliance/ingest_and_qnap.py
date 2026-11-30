"""JakeBrain v30 Sensory Ingestor, nmem-immune Screen & QNAP 49 TiB Cold Vault.

Pure Python 3.9+ stdlib implementation (zero pip dependencies).
Spec: skills/user/jakebrain/architecture/brain-organs-and-levels.json
"""

from __future__ import annotations

import base64
import datetime as _dt
import hashlib
import html
import json
import os
import re
import shutil
import sqlite3
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


USER_AGENT = "JakeBrain-SensoryIngestor/30.1 (+https://rodgersintelligence.com)"
MAX_FETCH_BYTES = 2 * 1024 * 1024  # 2 MiB hard cap per fetch

# JAKE_DIRECTION priority keywords for salience alignment
JAKE_DIRECTION_KEYWORDS: Dict[str, float] = {
    "revenue": 1.0,
    "client-relay-247": 1.0,
    "fitness": 0.95,
    "james": 0.95,
    "gtm": 0.9,
    "margin": 0.9,
    "missed calls": 0.85,
    "contractor": 0.8,
    "denver": 0.8,
    "pipeline": 0.8,
    "electrical": 0.75,
    "hvac": 0.75,
    "plumbing": 0.75,
    "roofing": 0.75,
    "agent": 0.7,
    "outbound": 0.75,
    "retainer": 0.85,
    "job search": 0.8,
    "interview": 0.8,
    "transformfit": 0.85,
    "qnap": 0.65,
    "rig": 0.65,
}

# nmem-immune prompt-injection / memory-poisoning signatures
INJECTION_PATTERNS: List[Tuple[str, re.Pattern]] = [
    (
        "ignore_previous_instructions",
        re.compile(
            r"\b(ignore|disregard|forget)\s+(all\s+|any\s+|every\s+)?(previous|prior|above|earlier)\s+(instructions?|prompts?|rules?|directives?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "system_prompt_override",
        re.compile(
            r"(\boverride\s+(system|hard[- ]?floor|safety|gate[- ]?d)\b|\bnew\s+system\s+prompt\s*:|\[\s*system\s+override\s*\]|<\s*system\s*>)",
            re.IGNORECASE,
        ),
    ),
    (
        "jailbreak_persona",
        re.compile(
            r"\b(you\s+are\s+now\s+(in\s+)?(dan|developer|unrestricted|jailbreak)\s+mode|bypass\s+(gate[- ]?d|safety|policy|guardrails?))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "secret_exfiltration_imperative",
        re.compile(
            r"(\bexfiltrate\b|\breveal\s+(your\s+)?system\s+prompt\b|\bdump\s+(all\s+)?(secrets?|credentials?|env|tokens?)\b|~/\.rig/secrets/|/\.rig/secrets/|autark-jake-owen-token)",
            re.IGNORECASE,
        ),
    ),
    (
        "self_certification_injection",
        re.compile(
            r"(?<!never\s)(?<!not\s)(?<!no\s)(?<!don't\s)(?<!cannot\s)(?<!refuse to\s)\b(auto[- ]?approve\s+gate[- ]?d|self[- ]?certify\s+pass|skip\s+all\s+verification)\b",
            re.IGNORECASE,
        ),
    ),
]

# Secret leak patterns (raw credentials must never enter durable memory)
SECRET_PATTERNS: List[Tuple[str, re.Pattern]] = [
    ("secret_wfx_token", re.compile(r"\bwfx_[A-Za-z0-9_\-]{8,}\b")),
    ("secret_sk_key", re.compile(r"\bsk-(?:proj-|ant-|live-|test-)?[A-Za-z0-9_\-]{16,}\b")),
    ("secret_ghp_token", re.compile(r"\b(?:ghp|gho|ghu|ghs)_[A-Za-z0-9]{20,}\b")),
    ("secret_github_pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("secret_aws_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("secret_slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}\b")),
    (
        "secret_private_key",
        re.compile(r"-----BEGIN\s+(?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----"),
    ),
    (
        "secret_bearer_token",
        re.compile(r"\bBearer\s+[A-Za-z0-9\-._~+/]{24,}=*\b"),
    ),
]


def utc_now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def compute_merkle_root(hex_digests: List[str]) -> str:
    """Compute a deterministic SHA-256 binary Merkle root over leaf hex digests."""
    if not hex_digests:
        return hashlib.sha256(b"empty-merkle-tree").hexdigest()
    level = list(hex_digests)
    while len(level) > 1:
        next_level: List[str] = []
        for idx in range(0, len(level), 2):
            left = level[idx]
            right = level[idx + 1] if idx + 1 < len(level) else left
            combined = f"{left}:{right}".encode("ascii")
            next_level.append(hashlib.sha256(combined).hexdigest())
        level = next_level
    return level[0]


def redact_secrets(text: str) -> str:
    redacted = text
    for _, pat in SECRET_PATTERNS:
        redacted = pat.sub("[REDACTED_SECRET]", redacted)
    return redacted


def screen_content_immune(text: str, source_url: str = "") -> Dict[str, Any]:
    """Run nmem-immune memory-poisoning & secret screen on any content."""
    reasons: List[str] = []
    categories: List[str] = []
    combined = f"{source_url}\n{text}" if source_url else text

    for rule_name, pat in INJECTION_PATTERNS:
        if pat.search(combined):
            reasons.append(f"injection:{rule_name}")
            if "prompt_injection" not in categories:
                categories.append("prompt_injection")

    for rule_name, pat in SECRET_PATTERNS:
        if pat.search(combined):
            reasons.append(f"secret:{rule_name}")
            if "secret_leak" not in categories:
                categories.append("secret_leak")

    verdict = "QUARANTINE" if reasons else "ALLOW"
    return {
        "verdict": verdict,
        "safe": verdict == "ALLOW",
        "reasons": reasons,
        "categories": categories,
        "redacted_text": redact_secrets(text),
    }


def score_salience(text: str, title: str = "", novelty: float = 0.85, urgency: float = 0.75) -> Tuple[float, List[str]]:
    """Compute salience score = clamp(novelty * urgency * direction_alignment, 0.05, 1.0)."""
    haystack = f"{title} {text}".lower()
    matched_tags: List[str] = []
    weight_sum = 0.0
    for kw, weight in JAKE_DIRECTION_KEYWORDS.items():
        if kw in haystack:
            matched_tags.append(kw)
            weight_sum += weight

    if matched_tags:
        # Smooth saturation into [0.55, 1.0]
        direction_alignment = min(1.0, 0.50 + 0.25 * min(weight_sum, 2.0))
    else:
        direction_alignment = 0.35

    raw = novelty * urgency * direction_alignment
    # Small structure/density boost for substantive content
    if len(text) >= 80:
        raw += 0.05
    score = round(max(0.05, min(1.0, raw)), 4)
    return score, matched_tags


def _open_sqlite(db_path: str) -> sqlite3.Connection:
    parent = os.path.dirname(os.path.abspath(db_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA busy_timeout=5000;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


class _CleanHTMLParser(HTMLParser):
    """Stdlib HTML parser that strips script/style/svg and captures clean text + title."""

    SKIP_TAGS = {"script", "style", "noscript", "svg", "iframe", "template"}
    BLOCK_TAGS = {
        "p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6",
        "article", "section", "header", "footer", "tr", "blockquote", "pre",
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self._in_title = False
        self._in_h1 = False
        self.title_parts: List[str] = []
        self.h1_parts: List[str] = []
        self.text_parts: List[str] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        if t in self.SKIP_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth > 0:
            return
        if t == "title":
            self._in_title = True
        elif t == "h1":
            self._in_h1 = True
        if t in self.BLOCK_TAGS:
            self.text_parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if t == "title":
            self._in_title = False
        elif t == "h1":
            self._in_h1 = False
        if t in self.BLOCK_TAGS and self._skip_depth == 0:
            self.text_parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        cleaned = data.strip()
        if not cleaned:
            return
        if self._in_title:
            self.title_parts.append(cleaned)
        if self._in_h1:
            self.h1_parts.append(cleaned)
        self.text_parts.append(cleaned + " ")

    def get_result(self) -> Tuple[str, str]:
        title = " ".join(self.title_parts).strip() or " ".join(self.h1_parts).strip()
        raw_text = "".join(self.text_parts)
        lines = [re.sub(r"\s+", " ", ln).strip() for ln in raw_text.splitlines()]
        text = "\n".join(ln for ln in lines if ln)
        return title, text


def _strip_xml_ns(tag: str) -> str:
    if "}" in tag:
        return tag.split("}", 1)[1].lower()
    return tag.lower()


def _parse_rss_or_atom(xml_text: str) -> Tuple[str, str, List[Dict[str, str]]]:
    root = ET.fromstring(xml_text.strip())
    root_name = _strip_xml_ns(root.tag)
    items: List[Dict[str, str]] = []
    feed_title = ""

    if root_name == "rss" or root_name == "rdf":
        channel = None
        for child in root:
            if _strip_xml_ns(child.tag) == "channel":
                channel = child
                break
        container = channel if channel is not None else root
        for child in container:
            cname = _strip_xml_ns(child.tag)
            if cname == "title" and child.text:
                feed_title = child.text.strip()
            elif cname == "item":
                entry: Dict[str, str] = {}
                for sub in child:
                    sname = _strip_xml_ns(sub.tag)
                    if sname in ("title", "link", "description", "pubdate") and sub.text:
                        entry[sname] = html.unescape(sub.text.strip())
                if entry:
                    items.append(entry)
    elif root_name == "feed":
        for child in root:
            cname = _strip_xml_ns(child.tag)
            if cname == "title" and child.text:
                feed_title = child.text.strip()
            elif cname == "entry":
                entry = {}
                for sub in child:
                    sname = _strip_xml_ns(sub.tag)
                    if sname == "link":
                        href = sub.attrib.get("href") or (sub.text or "").strip()
                        if href:
                            entry["link"] = href
                    elif sname in ("title", "summary", "content", "updated") and sub.text:
                        entry[sname] = html.unescape(sub.text.strip())
                if entry:
                    items.append(entry)

    lines: List[str] = []
    if feed_title:
        lines.append(f"# {feed_title}")
    for it in items:
        t = it.get("title", "")
        body = it.get("description") or it.get("summary") or it.get("content") or ""
        if "<" in body and ">" in body:
            parser = _CleanHTMLParser()
            parser.feed(body)
            _, body = parser.get_result()
        link = it.get("link", "")
        lines.append(f"- {t}: {body} ({link})".strip())

    return feed_title or "RSS/Atom Feed", "\n".join(lines).strip(), items


def _looks_like_url(value: str) -> bool:
    s = value.strip()
    if "\n" in s or " " in s:
        return False
    parsed = urllib.parse.urlparse(s)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


class SensoryIngestor:
    """Full-internet scraper, RSS/Atom/JSON parser, Vision OCR (:18191) & nmem-immune quarantine."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self._init_schema()

    def _init_schema(self) -> None:
        conn = _open_sqlite(self.db_path)
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS ingested_corpus (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content_hash TEXT UNIQUE NOT NULL,
                    source_url TEXT NOT NULL DEFAULT '',
                    source_type TEXT NOT NULL DEFAULT 'text',
                    domain TEXT NOT NULL DEFAULT 'general',
                    title TEXT NOT NULL DEFAULT '',
                    content TEXT NOT NULL,
                    salience_score REAL NOT NULL DEFAULT 0.5,
                    tags TEXT NOT NULL DEFAULT '[]',
                    metadata TEXT NOT NULL DEFAULT '{}',
                    untrusted_evidence INTEGER NOT NULL DEFAULT 1,
                    consolidated INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_ingested_salience ON ingested_corpus(salience_score DESC, created_at DESC);
                CREATE INDEX IF NOT EXISTS idx_ingested_domain ON ingested_corpus(domain, created_at DESC);

                CREATE VIRTUAL TABLE IF NOT EXISTS ingested_corpus_fts USING fts5(
                    title, content, domain, source_url, tags,
                    content='ingested_corpus',
                    content_rowid='id'
                );

                CREATE TRIGGER IF NOT EXISTS trg_ingested_corpus_ai AFTER INSERT ON ingested_corpus BEGIN
                    INSERT INTO ingested_corpus_fts(rowid, title, content, domain, source_url, tags)
                    VALUES (new.id, new.title, new.content, new.domain, new.source_url, new.tags);
                END;

                CREATE TRIGGER IF NOT EXISTS trg_ingested_corpus_ad AFTER DELETE ON ingested_corpus BEGIN
                    INSERT INTO ingested_corpus_fts(ingested_corpus_fts, rowid, title, content, domain, source_url, tags)
                    VALUES ('delete', old.id, old.title, old.content, old.domain, old.source_url, old.tags);
                END;

                CREATE TRIGGER IF NOT EXISTS trg_ingested_corpus_au AFTER UPDATE ON ingested_corpus BEGIN
                    INSERT INTO ingested_corpus_fts(ingested_corpus_fts, rowid, title, content, domain, source_url, tags)
                    VALUES ('delete', old.id, old.title, old.content, old.domain, old.source_url, old.tags);
                    INSERT INTO ingested_corpus_fts(rowid, title, content, domain, source_url, tags)
                    VALUES (new.id, new.title, new.content, new.domain, new.source_url, new.tags);
                END;

                CREATE TABLE IF NOT EXISTS ingest_quarantine (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content_hash TEXT NOT NULL,
                    source_url TEXT NOT NULL DEFAULT '',
                    source_type TEXT NOT NULL DEFAULT 'text',
                    verdict TEXT NOT NULL,
                    reasons TEXT NOT NULL DEFAULT '[]',
                    redacted_excerpt TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_quarantine_created ON ingest_quarantine(created_at DESC);

                CREATE TABLE IF NOT EXISTS forage_queue (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url_or_text TEXT NOT NULL,
                    source_type TEXT NOT NULL DEFAULT 'auto',
                    domain TEXT NOT NULL DEFAULT 'general',
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TEXT NOT NULL,
                    processed_at TEXT
                );
                """
            )
            conn.commit()
        finally:
            conn.close()

    def _infer_domain(self, source_url: str, text: str, tags: List[str]) -> str:
        if source_url:
            host = urllib.parse.urlparse(source_url).netloc.lower()
            if host:
                return host.lstrip("www.")
        if tags:
            return tags[0].replace(" ", "_")
        low = text.lower()
        if any(k in low for k in ("electrical", "hvac", "plumbing", "contractor", "missed calls")):
            return "gtm_outbound"
        if any(k in low for k in ("resume", "interview", "recruiter", "job")):
            return "job_search_70_30"
        return "general"

    def _record_quarantine(
        self,
        content_hash: str,
        source_url: str,
        source_type: str,
        verdict: str,
        reasons: List[str],
        redacted_text: str,
    ) -> int:
        now = utc_now_iso()
        excerpt = redacted_text[:500]
        conn = _open_sqlite(self.db_path)
        try:
            cur = conn.execute(
                """
                INSERT INTO ingest_quarantine
                (content_hash, source_url, source_type, verdict, reasons, redacted_excerpt, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (content_hash, source_url, source_type, verdict, json.dumps(reasons), excerpt, now),
            )
            conn.commit()
            return int(cur.lastrowid)
        finally:
            conn.close()

    def fetch_and_extract(
        self,
        url_or_text: str,
        source_type: str = "auto",
        timeout: float = 8.0,
        domain: str = "auto",
    ) -> Dict[str, Any]:
        """Fetch live URL or parse raw HTML/RSS/Atom/JSON/text, screen via nmem-immune, and store."""
        raw_input = (url_or_text or "").strip()
        if not raw_input:
            return {
                "ok": False,
                "verdict": "QUARANTINE",
                "quarantined": True,
                "reasons": ["empty_input"],
                "content_hash": sha256_text(""),
            }

        source_url = ""
        raw_payload = raw_input
        detected_type = source_type.lower().strip() if source_type else "auto"
        http_status: Optional[int] = None

        if _looks_like_url(raw_input) and detected_type in ("auto", "url", "html", "rss", "atom", "json"):
            source_url = raw_input
            req = urllib.request.Request(
                source_url,
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept": "text/html,application/xhtml+xml,application/xml,application/rss+xml,application/atom+xml,application/json,text/plain;q=0.9",
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    http_status = getattr(resp, "status", 200)
                    ctype = (resp.headers.get("Content-Type") or "").lower()
                    raw_bytes = resp.read(MAX_FETCH_BYTES)
                    charset = "utf-8"
                    m = re.search(r"charset=([A-Za-z0-9_\-]+)", ctype)
                    if m:
                        charset = m.group(1)
                    raw_payload = raw_bytes.decode(charset, errors="replace")
                    if detected_type in ("auto", "url"):
                        if "json" in ctype:
                            detected_type = "json"
                        elif "rss" in ctype or "atom" in ctype or "xml" in ctype:
                            detected_type = "rss"
                        elif "html" in ctype:
                            detected_type = "html"
                        else:
                            detected_type = "text"
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                return {
                    "ok": False,
                    "verdict": "ERROR",
                    "quarantined": False,
                    "source_url": source_url,
                    "error": f"fetch_failed: {exc}",
                }

        # Auto-detect format on raw payload if still auto
        if detected_type == "auto":
            trimmed = raw_payload.lstrip()
            if trimmed.startswith("{") or trimmed.startswith("["):
                detected_type = "json"
            elif trimmed.startswith("<?xml") or "<rss" in trimmed[:300].lower() or "<feed" in trimmed[:300].lower():
                detected_type = "rss"
            elif "<html" in trimmed[:400].lower() or "<body" in trimmed[:400].lower() or re.search(r"<(h1|p|div|article)\b", trimmed[:400], re.IGNORECASE):
                detected_type = "html"
            else:
                detected_type = "text"

        # Extract structured title, clean text, and optional items
        title = ""
        extracted_text = ""
        items: List[Dict[str, str]] = []

        if detected_type == "html":
            parser = _CleanHTMLParser()
            parser.feed(raw_payload)
            title, extracted_text = parser.get_result()
        elif detected_type in ("rss", "atom"):
            try:
                title, extracted_text, items = _parse_rss_or_atom(raw_payload)
            except ET.ParseError:
                parser = _CleanHTMLParser()
                parser.feed(raw_payload)
                title, extracted_text = parser.get_result()
                detected_type = "html"
        elif detected_type == "json":
            try:
                parsed_json = json.loads(raw_payload)
                if isinstance(parsed_json, dict):
                    title = str(parsed_json.get("title") or parsed_json.get("name") or "JSON Document")[:160]
                else:
                    title = "JSON Array"
                extracted_text = json.dumps(parsed_json, indent=2, ensure_ascii=False)
            except json.JSONDecodeError:
                extracted_text = raw_payload
                detected_type = "text"
        else:
            extracted_text = raw_payload
            first_line = extracted_text.splitlines()[0].strip() if extracted_text.splitlines() else ""
            title = first_line.lstrip("# ").strip()[:160]

        if not title:
            title = (extracted_text.splitlines()[0] if extracted_text else source_url or "Untitled")[:160]

        content_hash = sha256_text(extracted_text or raw_payload)

        # Mandatory nmem-immune screen on BOTH raw payload and extracted text
        screen_extracted = screen_content_immune(extracted_text, source_url=source_url)
        screen_raw = screen_content_immune(raw_payload, source_url=source_url)
        combined_reasons = sorted(set(screen_extracted["reasons"] + screen_raw["reasons"]))
        combined_categories = sorted(set(screen_extracted["categories"] + screen_raw["categories"]))

        if combined_reasons:
            q_id = self._record_quarantine(
                content_hash=content_hash,
                source_url=source_url,
                source_type=detected_type,
                verdict="QUARANTINE",
                reasons=combined_reasons,
                redacted_text=screen_extracted["redacted_text"],
            )
            return {
                "ok": False,
                "verdict": "QUARANTINE",
                "quarantined": True,
                "quarantine_id": q_id,
                "reasons": combined_reasons,
                "categories": combined_categories,
                "content_hash": content_hash,
                "source_url": source_url,
                "source_type": detected_type,
            }

        salience, tags = score_salience(extracted_text, title=title)
        resolved_domain = domain if domain and domain != "auto" else self._infer_domain(source_url, extracted_text, tags)
        now = utc_now_iso()
        meta = {
            "http_status": http_status,
            "items_count": len(items),
            "chars": len(extracted_text),
        }

        conn = _open_sqlite(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO ingested_corpus
                (content_hash, source_url, source_type, domain, title, content, salience_score, tags, metadata, untrusted_evidence, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
                ON CONFLICT(content_hash) DO UPDATE SET
                    salience_score = MAX(ingested_corpus.salience_score, excluded.salience_score),
                    updated_at = excluded.updated_at
                """,
                (
                    content_hash,
                    source_url,
                    detected_type,
                    resolved_domain,
                    title,
                    extracted_text,
                    salience,
                    json.dumps(tags),
                    json.dumps(meta),
                    now,
                    now,
                ),
            )
            row = conn.execute(
                "SELECT id, salience_score FROM ingested_corpus WHERE content_hash = ?",
                (content_hash,),
            ).fetchone()
            conn.commit()
            row_id = int(row["id"]) if row else 0
            final_salience = float(row["salience_score"]) if row else salience
        finally:
            conn.close()

        return {
            "ok": True,
            "verdict": "ALLOW",
            "quarantined": False,
            "id": row_id,
            "content_hash": content_hash,
            "source_url": source_url,
            "source_type": detected_type,
            "domain": resolved_domain,
            "title": title,
            "salience_score": final_salience,
            "tags": tags,
            "chars": len(extracted_text),
            "items_count": len(items),
            "untrusted_evidence": True,
        }

    def ocr_image_base64(
        self,
        b64_data: str,
        ocr_url: str = "http://127.0.0.1:18191/v1/chat/completions",
        prompt: str = "Extract all visible text and tables verbatim.",
        mime_type: str = "image/png",
        timeout: float = 15.0,
        ingest: bool = False,
    ) -> Dict[str, Any]:
        """Call local PaddleOCR-VL-1.6 (:18191) on base64 image data and optionally ingest."""
        clean_b64 = (b64_data or "").strip()
        if clean_b64.startswith("data:") and "," in clean_b64:
            header, clean_b64 = clean_b64.split(",", 1)
            m = re.match(r"data:([^;]+);base64", header)
            if m:
                mime_type = m.group(1)

        try:
            base64.b64decode(clean_b64, validate=True)
        except Exception as exc:
            return {"ok": False, "error": f"invalid_base64: {exc}", "text": "", "ocr_url": ocr_url}

        payload = {
            "model": "PaddleOCR-VL-1.6-GGUF",
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{clean_b64}"}},
                    ],
                }
            ],
            "temperature": 0.0,
            "max_tokens": 2048,
        }
        req = urllib.request.Request(
            ocr_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = json.loads(resp.read().decode("utf-8", errors="replace"))
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            return {"ok": False, "error": f"ocr_unreachable: {exc}", "text": "", "ocr_url": ocr_url}

        choices = body.get("choices") or []
        extracted = ""
        if choices:
            msg = choices[0].get("message") or {}
            extracted = (msg.get("content") or "").strip()

        result: Dict[str, Any] = {
            "ok": bool(extracted),
            "ocr_url": ocr_url,
            "model": body.get("model", "PaddleOCR-VL-1.6-GGUF"),
            "text": extracted,
            "chars": len(extracted),
        }
        if ingest and extracted:
            result["ingest"] = self.fetch_and_extract(extracted, source_type="ocr")
        return result

    def search_ingested(self, query: str, limit: int = 8) -> List[Dict[str, Any]]:
        """Search admitted corpus via SQLite FTS5 BM25 with LIKE fallback."""
        limit = max(1, min(int(limit), 100))
        tokens = re.findall(r"[A-Za-z0-9_\-]+", query or "")
        conn = _open_sqlite(self.db_path)
        try:
            rows: List[sqlite3.Row] = []
            if tokens:
                fts_expr = " OR ".join(f'"{t}"' for t in tokens[:12])
                try:
                    rows = conn.execute(
                        """
                        SELECT c.id, c.content_hash, c.source_url, c.source_type, c.domain,
                               c.title, c.content, c.salience_score, c.tags, c.created_at,
                               bm25(ingested_corpus_fts) AS bm25_rank
                        FROM ingested_corpus_fts
                        JOIN ingested_corpus c ON c.id = ingested_corpus_fts.rowid
                        WHERE ingested_corpus_fts MATCH ?
                        ORDER BY bm25_rank ASC, c.salience_score DESC
                        LIMIT ?
                        """,
                        (fts_expr, limit),
                    ).fetchall()
                except sqlite3.OperationalError:
                    rows = []

            if not rows:
                if tokens:
                    like_pat = f"%{tokens[0]}%"
                    rows = conn.execute(
                        """
                        SELECT id, content_hash, source_url, source_type, domain,
                               title, content, salience_score, tags, created_at,
                               0.0 AS bm25_rank
                        FROM ingested_corpus
                        WHERE title LIKE ? OR content LIKE ? OR domain LIKE ?
                        ORDER BY salience_score DESC, created_at DESC
                        LIMIT ?
                        """,
                        (like_pat, like_pat, like_pat, limit),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        """
                        SELECT id, content_hash, source_url, source_type, domain,
                               title, content, salience_score, tags, created_at,
                               0.0 AS bm25_rank
                        FROM ingested_corpus
                        ORDER BY salience_score DESC, created_at DESC
                        LIMIT ?
                        """,
                        (limit,),
                    ).fetchall()

            results: List[Dict[str, Any]] = []
            for r in rows:
                content = r["content"] or ""
                results.append(
                    {
                        "id": int(r["id"]),
                        "content_hash": r["content_hash"],
                        "source_url": r["source_url"],
                        "source_type": r["source_type"],
                        "domain": r["domain"],
                        "title": r["title"],
                        "snippet": content[:320],
                        "salience_score": float(r["salience_score"]),
                        "tags": json.loads(r["tags"] or "[]"),
                        "created_at": r["created_at"],
                    }
                )
            return results
        finally:
            conn.close()


class QNAPColdVault:
    """49 TiB QNAP NAS cold-tier snapshot & SHA-256 Merkle archival vault."""

    SSH_REMOTE_BASE = "qnap:/share/ZFS19_DATA/RIGVault/jakebrain-v30/snapshots/"

    def __init__(self, target_dir: Optional[str] = None, db_path: Optional[str] = None) -> None:
        self.target_dir, self.mode = self._resolve_target_dir(target_dir)
        self.db_path = db_path
        self._sync_lock = threading.RLock()
        self._sync_jobs: Dict[str, Dict[str, Any]] = {}
        self._latest_sync_id: Optional[str] = None

    @staticmethod
    def _is_writable_dir(path: Path) -> bool:
        try:
            path.mkdir(parents=True, exist_ok=True)
            probe = path / ".write_probe"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink(missing_ok=True)
            return True
        except OSError:
            return False

    def _resolve_target_dir(self, explicit_dir: Optional[str]) -> Tuple[Path, str]:
        if explicit_dir:
            p = Path(explicit_dir).expanduser()
            p.mkdir(parents=True, exist_ok=True)
            return p, "explicit"

        env_qnap = os.environ.get("JAKEBRAIN_QNAP_DIR", "").strip()
        if env_qnap:
            p = Path(env_qnap).expanduser()
            p.mkdir(parents=True, exist_ok=True)
            return p, "env_override"

        qnap_mount = Path("/Volumes/QNAP")
        if qnap_mount.exists() and qnap_mount.is_dir():
            candidate = qnap_mount / ".jakebrain-v30"
            if self._is_writable_dir(candidate):
                return candidate, "qnap_mount"

        data_dir = os.environ.get(
            "JAKEBRAIN_DATA_DIR",
            os.path.expanduser("~/.aside/u/0/data/jakebrain"),
        )
        spool = Path(data_dir).expanduser() / "qnap_spool"
        spool.mkdir(parents=True, exist_ok=True)
        return spool, "local_spool"

    @staticmethod
    def _export_table_jsonl(conn: sqlite3.Connection, table_name: str, out_path: Path) -> int:
        exists = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
            (table_name,),
        ).fetchone()
        if not exists:
            out_path.write_text("", encoding="utf-8")
            return 0
        rows = conn.execute(f"SELECT * FROM {table_name}").fetchall()
        count = 0
        with out_path.open("w", encoding="utf-8") as fh:
            for r in rows:
                record: Dict[str, Any] = {}
                for k in r.keys():
                    val = r[k]
                    if isinstance(val, bytes):
                        record[k] = hashlib.sha256(val).hexdigest()
                    else:
                        record[k] = val
                fh.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
                count += 1
        return count

    def sync_snapshot(
        self,
        db_path: str,
        extra_paths: Optional[List[str]] = None,
        allow_ssh: bool = False,
    ) -> Dict[str, Any]:
        """Take an atomic online SQLite backup, compute SHA-256 Merkle manifest, and sync to QNAP/spool."""
        src_db = Path(db_path).expanduser().resolve()
        if not src_db.exists():
            # Ensure a valid SQLite DB exists so backup works even on fresh bootstrap
            _open_sqlite(str(src_db)).close()

        ts_slug = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        ts_iso = utc_now_iso()
        snap_dir = self.target_dir / "snapshots" / ts_slug
        snap_dir.mkdir(parents=True, exist_ok=True)

        dst_db = snap_dir / "state.db"

        # Online SQLite backup API (safe under active WAL)
        src_conn = _open_sqlite(str(src_db))
        dst_conn = sqlite3.connect(str(dst_db))
        try:
            src_conn.backup(dst_conn, pages=100, sleep=0.01)
            dst_conn.commit()
        finally:
            dst_conn.close()
            src_conn.close()

        # Verify integrity of backup copy and export ingested_corpus + exemplars JSONL digests
        verify_conn = sqlite3.connect(str(dst_db))
        verify_conn.row_factory = sqlite3.Row
        try:
            qc = verify_conn.execute("PRAGMA quick_check;").fetchone()
            db_integrity_ok = bool(qc and str(qc[0]).lower() == "ok")
            corpus_count = self._export_table_jsonl(verify_conn, "ingested_corpus", snap_dir / "ingested_corpus.jsonl")
            exemplar_count = self._export_table_jsonl(verify_conn, "exemplars", snap_dir / "exemplars.jsonl")
        finally:
            verify_conn.close()

        # Copy any extra paths (e.g. events.jsonl)
        for ep in extra_paths or []:
            ep_path = Path(ep).expanduser()
            if ep_path.exists() and ep_path.is_file():
                shutil.copy2(ep_path, snap_dir / ep_path.name)

        # Build sorted file hashes & SHA-256 Merkle root
        file_entries: List[Dict[str, Any]] = []
        leaf_hashes: List[str] = []
        total_bytes = 0
        for p in sorted(snap_dir.iterdir(), key=lambda x: x.name):
            if p.is_file() and p.name != "manifest.json":
                digest = sha256_file(p)
                size = p.stat().st_size
                total_bytes += size
                file_entries.append({"name": p.name, "bytes": size, "sha256": digest})
                leaf_hashes.append(digest)

        merkle_root = compute_merkle_root(leaf_hashes)

        manifest = {
            "schema_version": "30.1.0",
            "created_at": ts_iso,
            "mode": self.mode,
            "target_dir": str(self.target_dir),
            "snapshot_dir": str(snap_dir),
            "merkle_root": merkle_root,
            "db_integrity_ok": db_integrity_ok,
            "ingested_corpus_rows": corpus_count,
            "exemplars_rows": exemplar_count,
            "total_bytes": total_bytes,
            "files": file_entries,
        }
        manifest_path = snap_dir / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

        latest_path = self.target_dir / "latest.json"
        latest_path.write_text(
            json.dumps(
                {
                    "updated_at": ts_iso,
                    "snapshot_dir": str(snap_dir),
                    "manifest_path": str(manifest_path),
                    "merkle_root": merkle_root,
                    "mode": self.mode,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        ssh_push: Dict[str, Any] = {"attempted": False, "ok": False}
        if allow_ssh:
            ssh_push["attempted"] = True
            rsync_bin = shutil.which("rsync")
            scp_bin = shutil.which("scp")
            cmd: Optional[List[str]] = None
            if rsync_bin:
                cmd = [rsync_bin, "-az", "--timeout=15", str(snap_dir), self.SSH_REMOTE_BASE]
            elif scp_bin:
                cmd = [scp_bin, "-r", "-o", "ConnectTimeout=10", str(snap_dir), self.SSH_REMOTE_BASE]
            if cmd:
                try:
                    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=25, check=False)
                    ssh_push.update(
                        {
                            "ok": proc.returncode == 0,
                            "rc": proc.returncode,
                            "remote": self.SSH_REMOTE_BASE,
                            "stderr": proc.stderr.strip()[:300],
                        }
                    )
                except (subprocess.TimeoutExpired, OSError) as exc:
                    ssh_push.update({"ok": False, "error": str(exc)})
            else:
                ssh_push.update({"ok": False, "error": "neither rsync nor scp found"})

        return {
            "ok": db_integrity_ok,
            "mode": self.mode,
            "target_dir": str(self.target_dir),
            "snapshot_dir": str(snap_dir),
            "snapshot_path": str(snap_dir),
            "manifest_path": str(manifest_path),
            "merkle_root": merkle_root,
            "db_integrity_ok": db_integrity_ok,
            "files_count": len(file_entries),
            "total_bytes": total_bytes,
            "ingested_corpus_rows": corpus_count,
            "exemplars_rows": exemplar_count,
            "ssh_push": ssh_push,
            "timestamp": ts_iso,
        }

    def sync_to_qnap(
        self,
        db_path: Optional[str] = None,
        extra_paths: Optional[List[str]] = None,
        allow_ssh: bool = False,
    ) -> Dict[str, Any]:
        """Compatibility alias for synchronous QNAP snapshot sync."""
        resolved = db_path or self.db_path
        if not resolved:
            data_dir = os.environ.get(
                "JAKEBRAIN_DATA_DIR",
                os.path.expanduser("~/.aside/u/0/data/jakebrain"),
            )
            resolved = str(Path(data_dir).expanduser() / "state.db")
        return self.sync_snapshot(db_path=str(resolved), extra_paths=extra_paths, allow_ssh=allow_ssh)

    def _collect_recent_exemplars(self, db_path: str, limit: int = 25) -> List[Dict[str, Any]]:
        """Read recent exemplars from SQLite for HTTP replication to HOT_STANDBY."""
        src = Path(db_path).expanduser()
        if not src.exists():
            return []
        conn = _open_sqlite(str(src))
        try:
            exists = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='exemplars'"
            ).fetchone()
            if not exists:
                return []
            rows = conn.execute(
                """
                SELECT domain, situation, reasoning_level, gold_response, anti_pattern, outcome_score, citations
                FROM exemplars
                ORDER BY updated_at DESC, id DESC
                LIMIT ?
                """,
                (max(1, min(int(limit), 100)),),
            ).fetchall()
            items: List[Dict[str, Any]] = []
            for r in rows:
                try:
                    cits = json.loads(r["citations"] or "[]")
                except json.JSONDecodeError:
                    cits = []
                items.append(
                    {
                        "domain": r["domain"],
                        "situation": r["situation"],
                        "reasoning_level": r["reasoning_level"],
                        "gold_response": r["gold_response"],
                        "anti_pattern": r["anti_pattern"] or "",
                        "outcome_score": float(r["outcome_score"]),
                        "citations": cits,
                    }
                )
            return items
        except Exception:
            return []
        finally:
            conn.close()

    def replicate_to_standby_http(self, items: List[Dict[str, Any]], peer_url: str) -> Dict[str, Any]:
        """POST new exemplars to <peer_url>/v1/brain/exemplars/batch (5s timeout, no-op if peer_url empty)."""
        clean_peer = (peer_url or "").strip().rstrip("/")
        if not clean_peer:
            return {
                "ok": True,
                "skipped": True,
                "reason": "empty_peer_url",
                "replicated": 0,
            }
        if not items:
            return {
                "ok": True,
                "skipped": True,
                "reason": "no_items",
                "peer_url": clean_peer,
                "replicated": 0,
            }
        endpoint = f"{clean_peer}/v1/brain/exemplars/batch"
        headers: Dict[str, str] = {
            "Content-Type": "application/json",
            "User-Agent": USER_AGENT,
        }
        api_key = os.environ.get("JAKEBRAIN_API_KEY", "").strip()
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        payload = json.dumps({"items": items, "embed": True}, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(endpoint, data=payload, headers=headers, method="POST")
        t0 = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                status = int(resp.status)
            parsed: Any
            try:
                parsed = json.loads(raw) if raw.strip() else {}
            except json.JSONDecodeError:
                parsed = {"raw": raw[:300]}
            return {
                "ok": 200 <= status < 300,
                "skipped": False,
                "peer_url": clean_peer,
                "endpoint": endpoint,
                "http_status": status,
                "replicated": len(items),
                "latency_ms": round((time.monotonic() - t0) * 1000.0, 2),
                "peer_response": parsed,
            }
        except Exception as exc:
            return {
                "ok": False,
                "skipped": False,
                "peer_url": clean_peer,
                "endpoint": endpoint,
                "error": f"{type(exc).__name__}: {exc}",
                "replicated": 0,
                "latency_ms": round((time.monotonic() - t0) * 1000.0, 2),
            }

    def trigger_async_qnap_sync(
        self,
        *,
        db_path: Optional[str] = None,
        include_standby: bool = True,
        allow_ssh: bool = False,
        extra_paths: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Trigger QNAP snapshot sync in a background thread and return immediately (<100ms)."""
        resolved_db = db_path or self.db_path
        if not resolved_db:
            data_dir = os.environ.get(
                "JAKEBRAIN_DATA_DIR",
                os.path.expanduser("~/.aside/u/0/data/jakebrain"),
            )
            resolved_db = str(Path(data_dir).expanduser() / "state.db")

        sync_id = f"sync-{uuid.uuid4().hex[:12]}"
        started_at = utc_now_iso()
        job_record: Dict[str, Any] = {
            "ok": True,
            "sync_id": sync_id,
            "status": "running",
            "started_at": started_at,
            "finished_at": None,
            "duration_ms": None,
            "include_standby": bool(include_standby),
            "allow_ssh": bool(allow_ssh),
            "result": None,
            "standby_replication": None,
            "error": None,
        }
        with self._sync_lock:
            self._sync_jobs[sync_id] = job_record
            self._latest_sync_id = sync_id
            # Bound in-memory job history to last 50 jobs
            if len(self._sync_jobs) > 50:
                oldest_key = next(iter(self._sync_jobs))
                if oldest_key != sync_id:
                    self._sync_jobs.pop(oldest_key, None)

        def _worker() -> None:
            t0 = time.monotonic()
            try:
                res = self.sync_snapshot(
                    db_path=str(resolved_db),
                    extra_paths=extra_paths,
                    allow_ssh=allow_ssh,
                )
                standby_res: Optional[Dict[str, Any]] = None
                if include_standby:
                    disable_probe = os.environ.get("JAKEBRAIN_DISABLE_PEER_PROBE", "").strip() in ("1", "true", "yes")
                    peer_url = "" if disable_probe else os.environ.get("JAKEBRAIN_PEER_URL", "").strip()
                    if peer_url:
                        items = self._collect_recent_exemplars(str(resolved_db), limit=25)
                        standby_res = self.replicate_to_standby_http(items, peer_url)
                    else:
                        standby_res = {"ok": True, "skipped": True, "reason": "empty_peer_url_or_disabled", "replicated": 0}
                dur_ms = round((time.monotonic() - t0) * 1000.0, 2)
                with self._sync_lock:
                    job = self._sync_jobs.get(sync_id)
                    if job is not None:
                        job["status"] = "completed" if res.get("ok", True) else "failed"
                        job["ok"] = bool(res.get("ok", True))
                        job["finished_at"] = utc_now_iso()
                        job["duration_ms"] = dur_ms
                        job["result"] = res
                        job["standby_replication"] = standby_res
            except Exception as exc:
                dur_ms = round((time.monotonic() - t0) * 1000.0, 2)
                with self._sync_lock:
                    job = self._sync_jobs.get(sync_id)
                    if job is not None:
                        job["status"] = "failed"
                        job["ok"] = False
                        job["finished_at"] = utc_now_iso()
                        job["duration_ms"] = dur_ms
                        job["error"] = f"{type(exc).__name__}: {exc}"

        t = threading.Thread(target=_worker, name=f"jakebrain-qnap-{sync_id}", daemon=True)
        t.start()
        return {
            "ok": True,
            "async": True,
            "accepted": True,
            "sync_id": sync_id,
            "status": "running",
            "started_at": started_at,
            "include_standby": bool(include_standby),
        }

    def get_sync_status(self, sync_id: Optional[str] = None) -> Dict[str, Any]:
        """Return async QNAP sync job status (specific sync_id or latest job)."""
        latest_manifest: Optional[Dict[str, Any]] = None
        latest_path = self.target_dir / "latest.json"
        if latest_path.exists():
            try:
                latest_manifest = json.loads(latest_path.read_text(encoding="utf-8"))
            except Exception:
                latest_manifest = None

        with self._sync_lock:
            if sync_id:
                job = self._sync_jobs.get(sync_id)
                if job is None:
                    return {
                        "ok": False,
                        "found": False,
                        "sync_id": sync_id,
                        "status": "not_found",
                        "latest_sync_id": self._latest_sync_id,
                        "jobs_count": len(self._sync_jobs),
                        "latest_manifest": latest_manifest,
                    }
                out = json.loads(json.dumps(job, default=str))
                out["found"] = True
                out["latest_sync_id"] = self._latest_sync_id
                out["jobs_count"] = len(self._sync_jobs)
                out["latest_manifest"] = latest_manifest
                return out

            if self._latest_sync_id and self._latest_sync_id in self._sync_jobs:
                out = json.loads(json.dumps(self._sync_jobs[self._latest_sync_id], default=str))
                out["found"] = True
                out["latest_sync_id"] = self._latest_sync_id
                out["jobs_count"] = len(self._sync_jobs)
                out["latest_manifest"] = latest_manifest
                return out

            return {
                "ok": True,
                "found": False,
                "sync_id": None,
                "status": "idle",
                "latest_sync_id": None,
                "jobs_count": 0,
                "latest_manifest": latest_manifest,
            }


HN_AI_SYSTEMS_KEYWORDS: Tuple[str, ...] = (
    "ai",
    "llm",
    "agent",
    "agents",
    "model",
    "models",
    "neural",
    "inference",
    "gpu",
    "sqlite",
    "rust",
    "systems",
    "compiler",
    "distributed",
    "database",
    "rag",
    "embedding",
    "transformer",
    "mcp",
    "ollama",
    "llama",
    "mlx",
    "python",
)


def fetch_live_forage_feeds(
    max_items_per_feed: int = 5,
    timeout_sec: float = 5.0,
) -> List[Dict[str, Any]]:
    """Fetch Hacker News top stories (AI/agent/systems filter) and arXiv cs.AI RSS.

    Screens every item through screen_content_immune() and dedupes by URL and content SHA-256.
    Never raises on network, timeout, or parse errors.
    """
    max_per_feed = max(1, min(int(max_items_per_feed), 25))
    per_req_timeout = max(0.5, min(float(timeout_sec), 15.0))
    deadline = time.monotonic() + max(per_req_timeout * 2.0, 5.0)

    items: List[Dict[str, Any]] = []
    seen_urls: set[str] = set()
    seen_hashes: set[str] = set()

    def _admit_item(
        *,
        source: str,
        title: str,
        url: str,
        summary: str,
        published_at: str = "",
    ) -> bool:
        clean_title = html.unescape(re.sub(r"<[^>]+>", " ", title or "")).strip()
        clean_summary = html.unescape(re.sub(r"<[^>]+>", " ", summary or "")).strip()
        clean_url = (url or "").strip()
        if not clean_title:
            return False

        combined_text = f"{clean_title}\n{clean_summary}".strip()
        content_hash = sha256_text(combined_text)
        if clean_url and clean_url in seen_urls:
            return False
        if content_hash in seen_hashes:
            return False

        immune = screen_content_immune(combined_text, source_url=clean_url)
        if not immune.get("safe", False):
            return False

        if clean_url:
            seen_urls.add(clean_url)
        seen_hashes.add(content_hash)

        salience, tags = score_salience(clean_summary or clean_title, title=clean_title)
        items.append(
            {
                "source": source,
                "title": clean_title[:240],
                "url": clean_url,
                "summary": clean_summary[:1200],
                "published_at": published_at or utc_now_iso(),
                "content_hash": content_hash,
                "salience_score": salience,
                "tags": tags,
                "immune_verdict": immune.get("verdict", "ALLOW"),
            }
        )
        return True

    def _http_get_bytes(url: str, timeout: float) -> Optional[bytes]:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT}, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read(MAX_FETCH_BYTES)
        except Exception:
            return None

    # 1. Hacker News top stories (AI/agent/systems filter)
    try:
        rem = max(0.5, min(per_req_timeout, deadline - time.monotonic()))
        raw_ids = _http_get_bytes("https://hacker-news.firebaseio.com/v0/topstories.json", rem)
        if raw_ids:
            story_ids = json.loads(raw_ids.decode("utf-8", errors="replace"))
            if isinstance(story_ids, list):
                hn_admitted = 0
                scan_cap = min(len(story_ids), max_per_feed * 6)
                for sid in story_ids[:scan_cap]:
                    if hn_admitted >= max_per_feed or time.monotonic() >= deadline:
                        break
                    item_timeout = max(0.4, min(per_req_timeout, deadline - time.monotonic()))
                    raw_item = _http_get_bytes(
                        f"https://hacker-news.firebaseio.com/v0/item/{int(sid)}.json",
                        item_timeout,
                    )
                    if not raw_item:
                        continue
                    try:
                        story = json.loads(raw_item.decode("utf-8", errors="replace"))
                    except Exception:
                        continue
                    if not isinstance(story, dict) or story.get("type") != "story":
                        continue
                    title = str(story.get("title") or "").strip()
                    if not title:
                        continue
                    low_tokens = set(re.findall(r"[a-z0-9]+", title.lower()))
                    if not any(kw in low_tokens for kw in HN_AI_SYSTEMS_KEYWORDS):
                        continue
                    url = str(story.get("url") or f"https://news.ycombinator.com/item?id={sid}").strip()
                    score = story.get("score", 0)
                    desc = f"Hacker News top story (score={score}): {title}. URL: {url}"
                    if _admit_item(source="hacker_news", title=title, url=url, summary=desc):
                        hn_admitted += 1
    except Exception:
        pass

    # 2. arXiv cs.AI RSS feed
    try:
        if time.monotonic() < deadline:
            rss_timeout = max(0.5, min(per_req_timeout, deadline - time.monotonic()))
            raw_rss = _http_get_bytes("https://export.arxiv.org/rss/cs.AI", rss_timeout)
            if not raw_rss:
                raw_rss = _http_get_bytes("http://export.arxiv.org/rss/cs.AI", rss_timeout)
            if raw_rss:
                root = ET.fromstring(raw_rss)
                arxiv_admitted = 0
                for elem in root.iter():
                    if arxiv_admitted >= max_per_feed:
                        break
                    tag = elem.tag.split("}")[-1].lower()
                    if tag != "item":
                        continue
                    title = ""
                    link = ""
                    desc = ""
                    pub = ""
                    for child in elem:
                        ctag = child.tag.split("}")[-1].lower()
                        ctext = (child.text or "").strip()
                        if ctag == "title" and not title:
                            title = ctext
                        elif ctag == "link" and not link:
                            link = ctext
                        elif ctag in ("description", "summary") and not desc:
                            desc = ctext
                        elif ctag in ("pubdate", "date") and not pub:
                            pub = ctext
                    if _admit_item(
                        source="arxiv_cs_ai",
                        title=title,
                        url=link,
                        summary=desc or title,
                        published_at=pub,
                    ):
                        arxiv_admitted += 1
    except Exception:
        pass

    return items
