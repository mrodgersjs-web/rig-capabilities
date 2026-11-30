#!/usr/bin/env python3
"""Universal Content Scraping & Ingestion Engine for JakeBrain.

Inward read-only web scraping across articles, HTML pages, RSS/Atom feeds,
sitemaps, PDF/text documents, and YouTube metadata/transcripts with
multi-backend escalation, provenance hashing, robots.txt awareness, and
SQLite WAL state_engine ingestion.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from html import unescape
from html.parser import HTMLParser
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit, urlunsplit
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET
import zlib

VALID_BACKENDS = ("auto", "stdlib", "firecrawl", "decodo", "ytdlp", "rss")
DEFAULT_USER_AGENT = "JakeBrainScraper/1.0 (+https://rodgersintelligence.com)"

FIRECRAWL_DEFAULT_BIN = "/Users/rig128gb/.hermes/node/bin/firecrawl"
DECODO_DEFAULT_BIN = "/Users/rig128gb/.local/bin/decodo"
YTDLP_DEFAULT_BIN = "/Users/rig128gb/bin/yt-dlp"

_SECRET_RE = re.compile(
    r"(?i)(\b(?:api[_-]?key|token|secret|authorization|bearer|password)\s*[:=]\s*)([^\s\"',;]+)"
    r"|(\b(?:fc|sk|rk|pk|ghp|xox[baprs])-[A-Za-z0-9_-]{10,})"
)

_SKIP_TAGS = frozenset(
    {"script", "style", "noscript", "svg", "canvas", "iframe", "nav", "footer", "aside", "template"}
)

_JS_SHELL_PATTERNS = (
    re.compile(r"enable javascript", re.IGNORECASE),
    re.compile(r"you need to enable javascript", re.IGNORECASE),
    re.compile(r"just a moment\.{0,3}", re.IGNORECASE),
    re.compile(r"checking your browser", re.IGNORECASE),
    re.compile(r"attention required!\s*\|\s*cloudflare", re.IGNORECASE),
    re.compile(r"cf-browser-verification", re.IGNORECASE),
)

_YOUTUBE_HOST_RE = re.compile(r"(^|\.)((youtube\.com)|(youtu\.be)|(youtube-nocookie\.com))$", re.IGNORECASE)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()


def _redact_secrets(text: str) -> str:
    if not text:
        return ""

    def _repl(match: re.Match[str]) -> str:
        if match.group(1):
            return f"{match.group(1)}[REDACTED]"
        return "[REDACTED]"

    return _SECRET_RE.sub(_repl, text)


def _clean_whitespace(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _word_count(text: str) -> int:
    if not text:
        return 0
    return len(re.findall(r"\S+", text))


def _excerpt(text: str, max_len: int = 360) -> str:
    flat = re.sub(r"\s+", " ", text or "").strip()
    if len(flat) <= max_len:
        return flat
    return flat[: max_len - 1].rstrip() + "…"


def _strip_ns(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def _is_youtube_url(url: str) -> bool:
    host = urlsplit(url).hostname or ""
    return bool(_YOUTUBE_HOST_RE.search(host))


def _looks_like_feed_or_sitemap_url(url: str) -> bool:
    path = (urlsplit(url).path or "").lower()
    return path.endswith((".rss", ".atom", ".xml")) or path.endswith(("/feed", "/feed/", "/rss", "/rss/", "/atom"))


def _xml_root_kind(xml_text: str) -> str | None:
    stripped = xml_text.lstrip("\ufeff \t\r\n")
    if not stripped.startswith("<"):
        return None
    head = stripped[:2048].lower()
    if not any(tok in head for tok in ("<?xml", "<rss", "<feed", "<rdf:rdf", "<urlset", "<sitemapindex")):
        return None
    try:
        root = ET.fromstring(stripped)
    except ET.ParseError:
        return None
    local = _strip_ns(root.tag).lower()
    if local in ("rss", "feed", "rdf"):
        return "feed"
    if local in ("urlset", "sitemapindex"):
        return "sitemap"
    return None


class _StdlibMarkdownHTMLParser(HTMLParser):
    """Pure stdlib HTML-to-Markdown converter with metadata and link extraction."""

    def __init__(self, base_url: str = "") -> None:
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.skip_depth = 0
        self.in_title = False
        self.title_parts: list[str] = []
        self.meta: dict[str, str] = {}
        self.canonical_url: str = ""
        self.links: list[dict[str, str]] = []
        self._seen_links: set[str] = set()

        self.out: list[str] = []
        self.in_pre = 0
        self.in_code = 0
        self.list_stack: list[dict[str, Any]] = []
        self._link_stack: list[dict[str, Any]] = []

    def _emit(self, piece: str) -> None:
        if self._link_stack:
            self._link_stack[-1]["text"].append(piece)
        else:
            self.out.append(piece)

    def _block_break(self, newlines: int = 2) -> None:
        if self._link_stack:
            return
        self.out.append("\n" * newlines)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs if k}

        if t in _SKIP_TAGS:
            self.skip_depth += 1
            return

        if t == "title" and self.skip_depth == 0:
            self.in_title = True
            return

        if t == "meta":
            name = (attr_map.get("name") or attr_map.get("property") or attr_map.get("itemprop") or "").strip().lower()
            content = (attr_map.get("content") or "").strip()
            if name and content and name not in self.meta:
                self.meta[name] = content
            return

        if t == "link":
            rel = (attr_map.get("rel") or "").lower()
            href = (attr_map.get("href") or "").strip()
            if "canonical" in rel.split() and href and not self.canonical_url:
                self.canonical_url = urljoin(self.base_url, href) if self.base_url else href
            return

        if self.skip_depth > 0:
            return

        if t in ("h1", "h2", "h3", "h4", "h5", "h6"):
            level = int(t[1])
            self._block_break(2)
            self._emit("#" * level + " ")
        elif t in ("p", "article", "section", "main", "header", "div", "figure", "figcaption"):
            self._block_break(2 if t in ("p", "article", "section", "main") else 1)
        elif t == "br":
            self._emit("  \n")
        elif t == "hr":
            self._block_break(2)
            self._emit("---\n\n")
        elif t == "blockquote":
            self._block_break(2)
            self._emit("> ")
        elif t == "pre":
            self._block_break(2)
            self.in_pre += 1
            self._emit("```\n")
        elif t == "code":
            self.in_code += 1
            if self.in_pre == 0:
                self._emit("`")
        elif t in ("strong", "b"):
            self._emit("**")
        elif t in ("em", "i"):
            self._emit("*")
        elif t == "ul":
            self._block_break(1 if self.list_stack else 2)
            self.list_stack.append({"ordered": False, "idx": 0})
        elif t == "ol":
            self._block_break(1 if self.list_stack else 2)
            start_raw = attr_map.get("start", "1")
            start_idx = int(start_raw) - 1 if start_raw.isdigit() else 0
            self.list_stack.append({"ordered": True, "idx": start_idx})
        elif t == "li":
            self._block_break(1)
            indent = "  " * max(0, len(self.list_stack) - 1)
            if self.list_stack and self.list_stack[-1]["ordered"]:
                self.list_stack[-1]["idx"] += 1
                bullet = f"{self.list_stack[-1]['idx']}. "
            else:
                bullet = "- "
            self._emit(indent + bullet)
        elif t in ("tr",):
            self._block_break(1)
        elif t in ("td", "th"):
            self._emit(" | ")
        elif t == "a":
            href = (attr_map.get("href") or "").strip()
            resolved = urljoin(self.base_url, href) if (self.base_url and href) else href
            self._link_stack.append({"href": resolved, "text": []})
        elif t == "img":
            alt = (attr_map.get("alt") or "").strip()
            src = (attr_map.get("src") or "").strip()
            if src:
                resolved_src = urljoin(self.base_url, src) if self.base_url else src
                if alt:
                    self._emit(f"![{alt}]({resolved_src})")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in _SKIP_TAGS:
            if self.skip_depth > 0:
                self.skip_depth -= 1
            return

        if t == "title":
            self.in_title = False
            return

        if self.skip_depth > 0:
            return

        if t in ("h1", "h2", "h3", "h4", "h5", "h6", "p", "blockquote"):
            self._block_break(2)
        elif t in ("div", "section", "article", "main", "header", "li", "tr"):
            self._block_break(1)
        elif t == "pre":
            if self.in_pre > 0:
                self.in_pre -= 1
            self._emit("\n```\n\n")
        elif t == "code":
            if self.in_pre == 0 and self.in_code > 0:
                self._emit("`")
            if self.in_code > 0:
                self.in_code -= 1
        elif t in ("strong", "b"):
            self._emit("**")
        elif t in ("em", "i"):
            self._emit("*")
        elif t in ("ul", "ol"):
            if self.list_stack:
                self.list_stack.pop()
            self._block_break(2)
        elif t == "a":
            if self._link_stack:
                item = self._link_stack.pop()
                raw_label = "".join(item["text"])
                label = re.sub(r"\s+", " ", raw_label).strip()
                href = item["href"]
                if href and not href.lower().startswith(("javascript:", "mailto:", "tel:", "#")):
                    if href not in self._seen_links:
                        self._seen_links.add(href)
                        self.links.append({"url": href, "text": label})
                    if label:
                        self._emit(f"[{label}]({href})")
                    else:
                        self._emit(href)
                elif label:
                    self._emit(label)

    def handle_data(self, data: str) -> None:
        if self.in_title and self.skip_depth == 0:
            self.title_parts.append(data)
            return
        if self.skip_depth > 0 or not data:
            return
        if self.in_pre > 0:
            self._emit(data)
        else:
            collapsed = re.sub(r"[ \t\r\n]+", " ", data)
            if collapsed == " " and self.out and not self._link_stack:
                last = self.out[-1]
                if last.endswith((" ", "\n", "(", "[")):
                    return
            self._emit(collapsed)


def _extract_pdf_text_bytes(pdf_bytes: bytes) -> tuple[str, dict[str, Any]]:
    """Extract text from PDF bytes via pypdf if installed, else stdlib stream parser."""
    meta: dict[str, Any] = {"content_type": "application/pdf"}
    try:
        import pypdf  # type: ignore

        reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
        pages: list[str] = []
        for idx, page in enumerate(reader.pages):
            txt = (page.extract_text() or "").strip()
            if txt:
                pages.append(f"## Page {idx + 1}\n\n{txt}")
        doc_info = reader.metadata or {}
        title = str(getattr(doc_info, "title", "") or doc_info.get("/Title", "") or "").strip()
        author = str(getattr(doc_info, "author", "") or doc_info.get("/Author", "") or "").strip()
        if title:
            meta["title"] = title
        if author:
            meta["author"] = author
        meta["page_count"] = len(reader.pages)
        meta["pdf_extractor"] = "pypdf"
        return "\n\n".join(pages), meta
    except Exception:
        pass

    chunks: list[str] = []
    for stream_match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf_bytes, re.DOTALL):
        raw_stream = stream_match.group(1)
        decoded = raw_stream
        try:
            decoded = zlib.decompress(raw_stream)
        except Exception:
            pass
        for tj in re.finditer(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)\s*Tj", decoded):
            chunks.append(tj.group(1).decode("latin-1", errors="ignore"))
        for tj_arr in re.finditer(rb"\[(.*?)\]\s*TJ", decoded, re.DOTALL):
            for lit in re.finditer(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)", tj_arr.group(1)):
                chunks.append(lit.group(1).decode("latin-1", errors="ignore"))
    meta["pdf_extractor"] = "stdlib_fallback"
    return " ".join(chunks).strip(), meta


def _parse_vtt_or_srt_to_text(raw: str) -> str:
    lines: list[str] = []
    last_line = ""
    for line in raw.splitlines():
        s = line.strip()
        if not s or s.startswith("WEBVTT") or s.startswith("Kind:") or s.startswith("Language:") or s.startswith("NOTE"):
            continue
        if re.match(r"^\d+$", s):
            continue
        if "-->" in s:
            continue
        cleaned = re.sub(r"<[^>]+>", "", s)
        cleaned = unescape(cleaned).strip()
        if cleaned and cleaned != last_line:
            lines.append(cleaned)
            last_line = cleaned
    return " ".join(lines)


class ContentScraper:
    """Universal read-only content scraper & JakeBrain state ingester."""

    def __init__(
        self,
        timeout: int = 20,
        user_agent: str = DEFAULT_USER_AGENT,
        firecrawl_bin: str | None = None,
        decodo_bin: str | None = None,
        ytdlp_bin: str | None = None,
    ) -> None:
        self.timeout = max(1, int(timeout))
        self.user_agent = user_agent or DEFAULT_USER_AGENT
        self.firecrawl_bin = firecrawl_bin or shutil.which("firecrawl") or FIRECRAWL_DEFAULT_BIN
        self.decodo_bin = decodo_bin or shutil.which("decodo") or DECODO_DEFAULT_BIN
        self.ytdlp_bin = ytdlp_bin or shutil.which("yt-dlp") or YTDLP_DEFAULT_BIN
        self._robots_cache: dict[str, urllib.robotparser.RobotFileParser | None] = {}

    def _base_record(
        self,
        url: str,
        *,
        canonical_url: str = "",
        backend_used: str = "stdlib",
        http_status: int | None = None,
        title: str = "",
        markdown: str = "",
        links: list[dict[str, str]] | None = None,
        metadata: dict[str, Any] | None = None,
        robots_allowed: bool = True,
        error: str | None = None,
        max_chars: int = 50000,
    ) -> dict[str, Any]:
        clean_md = _clean_whitespace(markdown)
        truncated = False
        if max_chars and max_chars > 0 and len(clean_md) > max_chars:
            clean_md = clean_md[:max_chars].rstrip()
            truncated = True
        meta = dict(metadata or {})
        if truncated:
            meta["truncated_to_max_chars"] = max_chars
        err_clean = _redact_secrets(error) if error else None
        return {
            "url": url,
            "canonical_url": canonical_url or url,
            "fetched_at": _utc_now_iso(),
            "backend_used": backend_used,
            "http_status": http_status,
            "content_sha256": _sha256_hex(clean_md),
            "title": (title or "").strip(),
            "markdown": clean_md,
            "text_excerpt": _excerpt(clean_md),
            "word_count": _word_count(clean_md),
            "links": list(links or []),
            "metadata": meta,
            "robots_allowed": bool(robots_allowed),
            "error": err_clean,
        }

    def _check_robots(self, url: str) -> bool:
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.netloc:
            return True
        origin = urlunsplit((parts.scheme, parts.netloc, "", "", ""))
        if origin not in self._robots_cache:
            robots_url = f"{origin}/robots.txt"
            rp = urllib.robotparser.RobotFileParser()
            rp.set_url(robots_url)
            try:
                req = urllib.request.Request(robots_url, headers={"User-Agent": self.user_agent}, method="GET")
                with urllib.request.urlopen(req, timeout=min(self.timeout, 8)) as resp:
                    status = getattr(resp, "status", 200)
                    if 200 <= status < 300:
                        raw = resp.read(262144).decode("utf-8", errors="replace")
                        rp.parse(raw.splitlines())
                        self._robots_cache[origin] = rp
                    else:
                        self._robots_cache[origin] = None
            except HTTPError as exc:
                if exc.code in (401, 403):
                    rp.disallow_all = True
                    self._robots_cache[origin] = rp
                else:
                    self._robots_cache[origin] = None
            except Exception:
                self._robots_cache[origin] = None
        cached = self._robots_cache.get(origin)
        if cached is None:
            return True
        agent_token = self.user_agent.split("/", 1)[0].strip() or "*"
        return bool(cached.can_fetch(self.user_agent, url) and cached.can_fetch(agent_token, url))

    def _http_get(self, url: str, accept: str = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8") -> dict[str, Any]:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": self.user_agent,
                "Accept": accept,
                "Accept-Language": "en-US,en;q=0.9",
            },
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            final_url = resp.geturl() or url
            status = int(getattr(resp, "status", 200))
            headers = {k.lower(): v for k, v in resp.headers.items()}
            body = resp.read(10 * 1024 * 1024)
            charset = resp.headers.get_content_charset() or "utf-8"
            return {
                "final_url": final_url,
                "status": status,
                "headers": headers,
                "body": body,
                "charset": charset,
            }

    def extract_html_to_markdown(self, html_text: str, base_url: str = "") -> dict[str, Any]:
        """Convert HTML to clean Markdown using pure Python stdlib."""
        parser = _StdlibMarkdownHTMLParser(base_url=base_url)
        parser.feed(html_text or "")
        parser.close()

        raw_md = "".join(parser.out)
        raw_md = re.sub(r"[ \t]+\n", "\n", raw_md)
        raw_md = re.sub(r"\n[ \t]+\n", "\n\n", raw_md)
        markdown = _clean_whitespace(raw_md)

        meta = parser.meta
        title = (
            re.sub(r"\s+", " ", "".join(parser.title_parts)).strip()
            or meta.get("og:title", "")
            or meta.get("twitter:title", "")
        )
        description = (
            meta.get("description")
            or meta.get("og:description")
            or meta.get("twitter:description")
            or ""
        )
        author = meta.get("author") or meta.get("article:author") or meta.get("parsely-author") or ""
        published = (
            meta.get("article:published_time")
            or meta.get("pubdate")
            or meta.get("date")
            or meta.get("dc.date")
            or ""
        )

        metadata: dict[str, Any] = {}
        if description:
            metadata["description"] = description
        if author:
            metadata["author"] = author
        if published:
            metadata["published_at"] = published
        if meta.get("og:site_name"):
            metadata["site_name"] = meta["og:site_name"]

        return {
            "title": title,
            "canonical_url": parser.canonical_url or base_url,
            "markdown": markdown,
            "text_excerpt": _excerpt(markdown or description),
            "word_count": _word_count(markdown),
            "links": parser.links,
            "metadata": metadata,
        }

    def _looks_js_empty(self, html_text: str, extracted_md: str) -> bool:
        words = _word_count(extracted_md)
        if words >= 35:
            return False
        for pat in _JS_SHELL_PATTERNS:
            if pat.search(html_text or ""):
                return True
        script_count = len(re.findall(r"<script\b", html_text or "", flags=re.IGNORECASE))
        if words < 8 and script_count >= 5 and re.search(
            r'id=["\'](__next|root|app|__nuxt)["\']', html_text or "", flags=re.IGNORECASE
        ):
            return True
        return False

    def parse_feed(self, feed_url: str, limit: int = 20) -> dict[str, Any]:
        """Fetch or parse an RSS 2.0, RDF, or Atom XML feed."""
        limit = max(1, int(limit))
        xml_text = ""
        final_url = feed_url
        http_status: int | None = None

        stripped = (feed_url or "").lstrip()
        if stripped.startswith("<"):
            xml_text = feed_url
            final_url = "inline://feed.xml"
            http_status = 200
        else:
            try:
                resp = self._http_get(
                    feed_url,
                    accept="application/atom+xml,application/rss+xml,application/xml,text/xml;q=0.9,*/*;q=0.8",
                )
                final_url = resp["final_url"]
                http_status = resp["status"]
                xml_text = resp["body"].decode(resp["charset"], errors="replace")
            except HTTPError as exc:
                return {
                    "ok": False,
                    "feed_url": feed_url,
                    "http_status": int(exc.code),
                    "feed_type": None,
                    "title": "",
                    "description": "",
                    "link": "",
                    "items": [],
                    "error": f"HTTP {exc.code}: {exc.reason}",
                }
            except Exception as exc:
                return {
                    "ok": False,
                    "feed_url": feed_url,
                    "http_status": None,
                    "feed_type": None,
                    "title": "",
                    "description": "",
                    "link": "",
                    "items": [],
                    "error": _redact_secrets(str(exc)),
                }

        return self._parse_feed_xml(xml_text, feed_url=final_url, http_status=http_status, limit=limit)

    def _parse_feed_xml(
        self,
        xml_text: str,
        *,
        feed_url: str,
        http_status: int | None = 200,
        limit: int = 20,
    ) -> dict[str, Any]:
        try:
            root = ET.fromstring(xml_text.lstrip("\ufeff \t\r\n"))
        except ET.ParseError as exc:
            return {
                "ok": False,
                "feed_url": feed_url,
                "http_status": http_status,
                "feed_type": None,
                "title": "",
                "description": "",
                "link": "",
                "items": [],
                "error": f"XML parse error: {exc}",
            }

        root_tag = _strip_ns(root.tag).lower()
        items: list[dict[str, Any]] = []
        feed_title = ""
        feed_desc = ""
        feed_link = ""
        feed_type = "unknown"

        def _child_text(elem: ET.Element, names: tuple[str, ...]) -> str:
            for ch in elem:
                if _strip_ns(ch.tag).lower() in names:
                    txt = "".join(ch.itertext()).strip()
                    if txt:
                        return txt
            return ""

        if root_tag in ("rss", "rdf"):
            feed_type = "rss"
            channel = next((c for c in root if _strip_ns(c.tag).lower() == "channel"), root)
            feed_title = _child_text(channel, ("title",))
            feed_desc = _child_text(channel, ("description", "subtitle"))
            feed_link = _child_text(channel, ("link",))
            raw_items = [c for c in channel if _strip_ns(c.tag).lower() == "item"]
            if not raw_items and root_tag == "rdf":
                raw_items = [c for c in root if _strip_ns(c.tag).lower() == "item"]

            for entry in raw_items[:limit]:
                title = _child_text(entry, ("title",))
                link = _child_text(entry, ("link",))
                guid = _child_text(entry, ("guid", "id"))
                pub = _child_text(entry, ("pubdate", "date", "published", "updated"))
                author = _child_text(entry, ("creator", "author"))
                raw_summary = _child_text(entry, ("encoded", "description", "summary"))
                summary_md = (
                    self.extract_html_to_markdown(raw_summary, base_url=link or feed_url)["markdown"]
                    if "<" in raw_summary and ">" in raw_summary
                    else _clean_whitespace(raw_summary)
                )
                resolved_link = urljoin(feed_url, link) if (link and not feed_url.startswith("inline://")) else (link or guid)
                items.append(
                    {
                        "title": title,
                        "url": resolved_link,
                        "id": guid or resolved_link,
                        "published_at": pub,
                        "author": author,
                        "summary": summary_md,
                    }
                )
        elif root_tag == "feed":
            feed_type = "atom"
            feed_title = _child_text(root, ("title",))
            feed_desc = _child_text(root, ("subtitle", "tagline"))
            for ch in root:
                if _strip_ns(ch.tag).lower() == "link":
                    rel = (ch.attrib.get("rel") or "alternate").lower()
                    href = (ch.attrib.get("href") or "").strip()
                    if href and rel in ("alternate", "self") and not feed_link:
                        feed_link = href

            entries = [c for c in root if _strip_ns(c.tag).lower() == "entry"]
            for entry in entries[:limit]:
                title = _child_text(entry, ("title",))
                entry_id = _child_text(entry, ("id",))
                pub = _child_text(entry, ("published", "updated"))
                author = ""
                link = ""
                for ch in entry:
                    cname = _strip_ns(ch.tag).lower()
                    if cname == "link":
                        rel = (ch.attrib.get("rel") or "alternate").lower()
                        href = (ch.attrib.get("href") or "").strip()
                        if href and (rel == "alternate" or not link):
                            link = href
                    elif cname == "author" and not author:
                        author = _child_text(ch, ("name", "email")) or "".join(ch.itertext()).strip()
                raw_body = _child_text(entry, ("content", "summary"))
                summary_md = (
                    self.extract_html_to_markdown(raw_body, base_url=link or feed_url)["markdown"]
                    if "<" in raw_body and ">" in raw_body
                    else _clean_whitespace(raw_body)
                )
                resolved_link = urljoin(feed_url, link) if (link and not feed_url.startswith("inline://")) else (link or entry_id)
                items.append(
                    {
                        "title": title,
                        "url": resolved_link,
                        "id": entry_id or resolved_link,
                        "published_at": pub,
                        "author": author,
                        "summary": summary_md,
                    }
                )
        else:
            return {
                "ok": False,
                "feed_url": feed_url,
                "http_status": http_status,
                "feed_type": None,
                "title": "",
                "description": "",
                "link": "",
                "items": [],
                "error": f"Unsupported feed root element: {root_tag}",
            }

        return {
            "ok": True,
            "feed_url": feed_url,
            "http_status": http_status,
            "feed_type": feed_type,
            "title": feed_title,
            "description": feed_desc,
            "link": feed_link,
            "items": items,
            "error": None,
        }

    def _parse_sitemap_xml(self, xml_text: str, base_url: str) -> dict[str, Any]:
        root = ET.fromstring(xml_text.lstrip("\ufeff \t\r\n"))
        root_tag = _strip_ns(root.tag).lower()
        entries: list[dict[str, str]] = []
        for child in root:
            ctag = _strip_ns(child.tag).lower()
            if ctag in ("url", "sitemap"):
                loc = ""
                lastmod = ""
                for sub in child:
                    stag = _strip_ns(sub.tag).lower()
                    if stag == "loc":
                        loc = "".join(sub.itertext()).strip()
                    elif stag == "lastmod":
                        lastmod = "".join(sub.itertext()).strip()
                if loc:
                    entries.append({"url": loc, "lastmod": lastmod, "kind": ctag})
        lines = [f"# Sitemap ({root_tag})", ""]
        links: list[dict[str, str]] = []
        for entry in entries:
            suffix = f" ({entry['lastmod']})" if entry["lastmod"] else ""
            lines.append(f"- [{entry['url']}]({entry['url']}){suffix}")
            links.append({"url": entry["url"], "text": entry["kind"]})
        return {
            "title": f"Sitemap: {base_url}",
            "markdown": "\n".join(lines),
            "links": links,
            "metadata": {"sitemap_type": root_tag, "url_count": len(entries)},
        }

    def _feed_to_scrape_record(
        self,
        url: str,
        feed_data: dict[str, Any],
        *,
        robots_allowed: bool,
        max_chars: int,
    ) -> dict[str, Any]:
        if not feed_data.get("ok"):
            return self._base_record(
                url,
                backend_used="rss",
                http_status=feed_data.get("http_status"),
                robots_allowed=robots_allowed,
                error=feed_data.get("error") or "Feed parse failed",
                max_chars=max_chars,
            )
        lines: list[str] = []
        title = feed_data.get("title") or url
        lines.append(f"# {title}")
        if feed_data.get("description"):
            lines.extend(["", str(feed_data["description"])])
        links: list[dict[str, str]] = []
        for item in feed_data.get("items", []):
            it_title = item.get("title") or item.get("url") or "Untitled"
            it_url = item.get("url") or ""
            pub = item.get("published_at") or ""
            lines.append("")
            lines.append(f"## [{it_title}]({it_url})" if it_url else f"## {it_title}")
            if pub:
                lines.append(f"*Published: {pub}*")
            if item.get("summary"):
                lines.append("")
                lines.append(str(item["summary"]))
            if it_url:
                links.append({"url": it_url, "text": it_title})

        return self._base_record(
            url,
            canonical_url=feed_data.get("link") or feed_data.get("feed_url") or url,
            backend_used="rss",
            http_status=feed_data.get("http_status"),
            title=title,
            markdown="\n".join(lines),
            links=links,
            metadata={
                "feed_type": feed_data.get("feed_type"),
                "item_count": len(feed_data.get("items", [])),
                "items": feed_data.get("items", []),
            },
            robots_allowed=robots_allowed,
            max_chars=max_chars,
        )

    def _scrape_with_stdlib(
        self,
        url: str,
        *,
        robots_allowed: bool,
        max_chars: int,
    ) -> tuple[dict[str, Any], str]:
        try:
            resp = self._http_get(url)
        except HTTPError as exc:
            err_body = ""
            try:
                err_body = exc.read(65536).decode("utf-8", errors="replace")
            except Exception:
                pass
            rec = self._base_record(
                url,
                backend_used="stdlib",
                http_status=int(exc.code),
                robots_allowed=robots_allowed,
                error=f"HTTP {exc.code}: {exc.reason}",
                max_chars=max_chars,
            )
            return rec, err_body
        except (URLError, TimeoutError, OSError) as exc:
            rec = self._base_record(
                url,
                backend_used="stdlib",
                http_status=None,
                robots_allowed=robots_allowed,
                error=_redact_secrets(str(exc)),
                max_chars=max_chars,
            )
            return rec, ""

        final_url = resp["final_url"]
        status = resp["status"]
        ctype = (resp["headers"].get("content-type") or "").lower()
        body: bytes = resp["body"]

        if "application/pdf" in ctype or urlsplit(final_url).path.lower().endswith(".pdf") or body.startswith(b"%PDF-"):
            pdf_text, pdf_meta = _extract_pdf_text_bytes(body)
            title = pdf_meta.get("title") or Path(urlsplit(final_url).path).name or final_url
            return (
                self._base_record(
                    url,
                    canonical_url=final_url,
                    backend_used="stdlib",
                    http_status=status,
                    title=title,
                    markdown=pdf_text,
                    metadata=pdf_meta,
                    robots_allowed=robots_allowed,
                    error=None if pdf_text else "PDF contained no extractable text",
                    max_chars=max_chars,
                ),
                "",
            )

        text = body.decode(resp["charset"], errors="replace")

        xml_kind = _xml_root_kind(text)
        if xml_kind == "feed":
            feed_data = self._parse_feed_xml(text, feed_url=final_url, http_status=status, limit=20)
            rec = self._feed_to_scrape_record(url, feed_data, robots_allowed=robots_allowed, max_chars=max_chars)
            return rec, text
        if xml_kind == "sitemap":
            sm = self._parse_sitemap_xml(text, base_url=final_url)
            return (
                self._base_record(
                    url,
                    canonical_url=final_url,
                    backend_used="stdlib",
                    http_status=status,
                    title=sm["title"],
                    markdown=sm["markdown"],
                    links=sm["links"],
                    metadata=sm["metadata"],
                    robots_allowed=robots_allowed,
                    max_chars=max_chars,
                ),
                text,
            )

        if "application/json" in ctype or ctype.endswith("+json"):
            try:
                parsed_json = json.loads(text)
                pretty = "```json\n" + json.dumps(parsed_json, indent=2, ensure_ascii=False) + "\n```"
            except Exception:
                pretty = text
            return (
                self._base_record(
                    url,
                    canonical_url=final_url,
                    backend_used="stdlib",
                    http_status=status,
                    title=final_url,
                    markdown=pretty,
                    metadata={"content_type": ctype},
                    robots_allowed=robots_allowed,
                    max_chars=max_chars,
                ),
                text,
            )

        if ctype.startswith("text/plain") or ctype.startswith("text/markdown") or urlsplit(final_url).path.lower().endswith((".txt", ".md")):
            return (
                self._base_record(
                    url,
                    canonical_url=final_url,
                    backend_used="stdlib",
                    http_status=status,
                    title=Path(urlsplit(final_url).path).name or final_url,
                    markdown=text,
                    metadata={"content_type": ctype or "text/plain"},
                    robots_allowed=robots_allowed,
                    max_chars=max_chars,
                ),
                text,
            )

        extracted = self.extract_html_to_markdown(text, base_url=final_url)
        meta = dict(extracted["metadata"])
        if ctype:
            meta["content_type"] = ctype
        return (
            self._base_record(
                url,
                canonical_url=extracted["canonical_url"] or final_url,
                backend_used="stdlib",
                http_status=status,
                title=extracted["title"],
                markdown=extracted["markdown"],
                links=extracted["links"],
                metadata=meta,
                robots_allowed=robots_allowed,
                max_chars=max_chars,
            ),
            text,
        )

    def _run_subprocess(self, cmd: list[str], timeout: int | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout or self.timeout,
            stdin=subprocess.DEVNULL,
            check=False,
        )

    def _scrape_with_firecrawl(self, url: str, *, robots_allowed: bool, max_chars: int) -> dict[str, Any]:
        if not self.firecrawl_bin or not os.path.exists(self.firecrawl_bin):
            return self._base_record(
                url,
                backend_used="firecrawl",
                robots_allowed=robots_allowed,
                error="firecrawl binary not available",
                max_chars=max_chars,
            )
        try:
            proc = self._run_subprocess(
                [self.firecrawl_bin, "scrape", "--only-main-content", "-f", "markdown", url],
                timeout=max(self.timeout, 25),
            )
        except Exception as exc:
            return self._base_record(
                url,
                backend_used="firecrawl",
                robots_allowed=robots_allowed,
                error=f"firecrawl error: {_redact_secrets(str(exc))}",
                max_chars=max_chars,
            )
        out = (proc.stdout or "").strip()
        err = (proc.stderr or "").strip()
        if proc.returncode != 0 or not out:
            return self._base_record(
                url,
                backend_used="firecrawl",
                robots_allowed=robots_allowed,
                error=f"firecrawl failed (exit {proc.returncode}): {_redact_secrets(err or out or 'empty output')}",
                max_chars=max_chars,
            )
        title = ""
        m = re.search(r"^#\s+(.+)$", out, flags=re.MULTILINE)
        if m:
            title = m.group(1).strip()
        return self._base_record(
            url,
            canonical_url=url,
            backend_used="firecrawl",
            http_status=200,
            title=title,
            markdown=out,
            robots_allowed=robots_allowed,
            max_chars=max_chars,
        )

    def _scrape_with_decodo(self, url: str, *, robots_allowed: bool, max_chars: int) -> dict[str, Any]:
        if not self.decodo_bin or not os.path.exists(self.decodo_bin):
            return self._base_record(
                url,
                backend_used="decodo",
                robots_allowed=robots_allowed,
                error="decodo binary not available",
                max_chars=max_chars,
            )
        try:
            proc = self._run_subprocess([self.decodo_bin, "scrape", url], timeout=max(self.timeout, 25))
        except Exception as exc:
            return self._base_record(
                url,
                backend_used="decodo",
                robots_allowed=robots_allowed,
                error=f"decodo error: {_redact_secrets(str(exc))}",
                max_chars=max_chars,
            )
        out = (proc.stdout or "").strip()
        err = (proc.stderr or "").strip()
        if proc.returncode != 0 or not out:
            return self._base_record(
                url,
                backend_used="decodo",
                robots_allowed=robots_allowed,
                error=f"decodo failed (exit {proc.returncode}): {_redact_secrets(err or out or 'empty output')}",
                max_chars=max_chars,
            )
        title = ""
        m = re.search(r"^#\s+(.+)$", out, flags=re.MULTILINE)
        if m:
            title = m.group(1).strip()
        return self._base_record(
            url,
            canonical_url=url,
            backend_used="decodo",
            http_status=200,
            title=title,
            markdown=out,
            robots_allowed=robots_allowed,
            max_chars=max_chars,
        )

    def _scrape_with_ytdlp(self, url: str, *, robots_allowed: bool, max_chars: int) -> dict[str, Any]:
        if not self.ytdlp_bin or not os.path.exists(self.ytdlp_bin):
            return self._base_record(
                url,
                backend_used="ytdlp",
                robots_allowed=robots_allowed,
                error="yt-dlp binary not available",
                max_chars=max_chars,
            )
        try:
            with tempfile.TemporaryDirectory(prefix="jb_ytdlp_") as tmpdir:
                out_tpl = os.path.join(tmpdir, "video")
                proc = self._run_subprocess(
                    [
                        self.ytdlp_bin,
                        "--skip-download",
                        "--no-playlist",
                        "--no-warnings",
                        "--write-info-json",
                        "--write-subs",
                        "--write-auto-subs",
                        "--sub-langs",
                        "en.*,en",
                        "--sub-format",
                        "vtt/srt/best",
                        "-o",
                        out_tpl,
                        url,
                    ],
                    timeout=max(self.timeout, 35),
                )
                info_files = list(Path(tmpdir).glob("*.info.json"))
                if proc.returncode != 0 and not info_files:
                    err = (proc.stderr or proc.stdout or "").strip()
                    return self._base_record(
                        url,
                        backend_used="ytdlp",
                        robots_allowed=robots_allowed,
                        error=f"yt-dlp failed (exit {proc.returncode}): {_redact_secrets(err)}",
                        max_chars=max_chars,
                    )
                info: dict[str, Any] = {}
                if info_files:
                    info = json.loads(info_files[0].read_text(encoding="utf-8", errors="replace"))
                transcript = ""
                sub_files = sorted(list(Path(tmpdir).glob("*.vtt")) + list(Path(tmpdir).glob("*.srt")))
                if sub_files:
                    transcript = _parse_vtt_or_srt_to_text(
                        sub_files[0].read_text(encoding="utf-8", errors="replace")
                    )

                title = str(info.get("title") or "").strip()
                webpage_url = str(info.get("webpage_url") or url).strip()
                uploader = str(info.get("uploader") or info.get("channel") or "").strip()
                upload_date = str(info.get("upload_date") or "").strip()
                duration = info.get("duration")
                description = str(info.get("description") or "").strip()

                md_parts = [f"# {title or webpage_url}"]
                meta_lines = []
                if uploader:
                    meta_lines.append(f"- Channel: {uploader}")
                if upload_date:
                    meta_lines.append(f"- Upload date: {upload_date}")
                if duration is not None:
                    meta_lines.append(f"- Duration: {duration}s")
                if meta_lines:
                    md_parts.extend(["", *meta_lines])
                if description:
                    md_parts.extend(["", "## Description", "", description])
                if transcript:
                    md_parts.extend(["", "## Transcript", "", transcript])

                return self._base_record(
                    url,
                    canonical_url=webpage_url,
                    backend_used="ytdlp",
                    http_status=200,
                    title=title,
                    markdown="\n".join(md_parts),
                    metadata={
                        "video_id": info.get("id"),
                        "channel": uploader,
                        "upload_date": upload_date,
                        "duration": duration,
                        "view_count": info.get("view_count"),
                        "has_transcript": bool(transcript),
                    },
                    robots_allowed=robots_allowed,
                    max_chars=max_chars,
                )
        except Exception as exc:
            return self._base_record(
                url,
                backend_used="ytdlp",
                robots_allowed=robots_allowed,
                error=f"yt-dlp exception: {_redact_secrets(str(exc))}",
                max_chars=max_chars,
            )

    def scrape_url(
        self,
        url: str,
        backend: str = "auto",
        respect_robots: bool = True,
        max_chars: int = 50000,
    ) -> dict[str, Any]:
        """Scrape a single URL with multi-backend escalation and provenance."""
        clean_url = (url or "").strip()
        if backend not in VALID_BACKENDS:
            return self._base_record(
                clean_url,
                backend_used=str(backend),
                error=f"Invalid backend '{backend}'; expected one of {VALID_BACKENDS}",
                max_chars=max_chars,
            )
        parsed = urlsplit(clean_url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            return self._base_record(
                clean_url,
                backend_used=backend,
                error=f"Unsupported or invalid URL: {clean_url!r}",
                max_chars=max_chars,
            )

        robots_allowed = True
        if respect_robots:
            robots_allowed = self._check_robots(clean_url)
            if not robots_allowed:
                return self._base_record(
                    clean_url,
                    backend_used="none",
                    robots_allowed=False,
                    error="Blocked by robots.txt",
                    max_chars=max_chars,
                )

        if backend == "stdlib":
            rec, _ = self._scrape_with_stdlib(clean_url, robots_allowed=robots_allowed, max_chars=max_chars)
            return rec
        if backend == "rss":
            feed_data = self.parse_feed(clean_url)
            return self._feed_to_scrape_record(clean_url, feed_data, robots_allowed=robots_allowed, max_chars=max_chars)
        if backend == "firecrawl":
            return self._scrape_with_firecrawl(clean_url, robots_allowed=robots_allowed, max_chars=max_chars)
        if backend == "decodo":
            return self._scrape_with_decodo(clean_url, robots_allowed=robots_allowed, max_chars=max_chars)
        if backend == "ytdlp":
            return self._scrape_with_ytdlp(clean_url, robots_allowed=robots_allowed, max_chars=max_chars)

        # backend == "auto"
        if _is_youtube_url(clean_url):
            yt_rec = self._scrape_with_ytdlp(clean_url, robots_allowed=robots_allowed, max_chars=max_chars)
            if not yt_rec["error"] and yt_rec["word_count"] > 0:
                return yt_rec
            std_rec, _ = self._scrape_with_stdlib(clean_url, robots_allowed=robots_allowed, max_chars=max_chars)
            if not std_rec["error"]:
                std_rec["metadata"]["ytdlp_fallback_reason"] = yt_rec["error"] or "empty ytdlp output"
                return std_rec
            return yt_rec

        if _looks_like_feed_or_sitemap_url(clean_url):
            std_rec, _ = self._scrape_with_stdlib(clean_url, robots_allowed=robots_allowed, max_chars=max_chars)
            if not std_rec["error"]:
                return std_rec

        std_rec, raw_html = self._scrape_with_stdlib(clean_url, robots_allowed=robots_allowed, max_chars=max_chars)
        needs_escalation = False
        escalation_reason = ""
        if std_rec["http_status"] in (403, 429):
            needs_escalation = True
            escalation_reason = f"http_{std_rec['http_status']}"
        elif not std_rec["error"] and raw_html and self._looks_js_empty(raw_html, std_rec["markdown"]):
            needs_escalation = True
            escalation_reason = "js_empty_shell"

        if not needs_escalation:
            return std_rec

        attempts: list[str] = [f"stdlib:{escalation_reason}"]
        for alt_name, alt_fn in (("firecrawl", self._scrape_with_firecrawl), ("decodo", self._scrape_with_decodo)):
            alt_rec = alt_fn(clean_url, robots_allowed=robots_allowed, max_chars=max_chars)
            if not alt_rec["error"] and alt_rec["word_count"] > std_rec["word_count"]:
                alt_rec["metadata"]["escalated_from"] = attempts
                return alt_rec
            attempts.append(f"{alt_name}:{alt_rec['error'] or 'insufficient_content'}")

        std_rec["metadata"]["escalation_attempts"] = attempts
        return std_rec

    def scrape_batch(
        self,
        urls: list[str],
        backend: str = "auto",
        respect_robots: bool = True,
        max_workers: int = 4,
    ) -> dict[str, Any]:
        """Scrape multiple URLs concurrently, preserving input order."""
        url_list = list(urls or [])
        total = len(url_list)
        if total == 0:
            return {"ok": True, "total": 0, "succeeded": 0, "failed": 0, "items": []}

        workers = max(1, min(int(max_workers or 1), total, 16))
        results: list[dict[str, Any] | None] = [None] * total

        with ThreadPoolExecutor(max_workers=workers) as pool:
            future_map = {
                pool.submit(self.scrape_url, u, backend=backend, respect_robots=respect_robots): idx
                for idx, u in enumerate(url_list)
            }
            for fut in as_completed(future_map):
                idx = future_map[fut]
                try:
                    results[idx] = fut.result()
                except Exception as exc:
                    results[idx] = self._base_record(
                        url_list[idx],
                        backend_used=backend,
                        error=_redact_secrets(str(exc)),
                    )

        items = [r for r in results if r is not None]
        succeeded = sum(1 for r in items if not r.get("error"))
        failed = total - succeeded
        return {
            "ok": failed == 0,
            "total": total,
            "succeeded": succeeded,
            "failed": failed,
            "items": items,
        }

    def probe_backends(self) -> dict[str, Any]:
        """Check availability of stdlib, firecrawl, decodo, and yt-dlp without leaking secrets."""
        httpx_available = False
        pypdf_available = False
        try:
            import httpx  # noqa: F401

            httpx_available = True
        except Exception:
            pass
        try:
            import pypdf  # noqa: F401

            pypdf_available = True
        except Exception:
            pass

        def _probe_cli(path: str | None, version_args: list[str], env_keys: tuple[str, ...]) -> dict[str, Any]:
            if not path or not os.path.exists(path) or not os.access(path, os.X_OK):
                return {"available": False, "binary": path, "version": None, "configured": False}
            ver = None
            try:
                proc = self._run_subprocess([path, *version_args], timeout=5)
                raw = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip().splitlines()
                if raw:
                    ver = _redact_secrets(raw[0].strip())[:120]
            except Exception:
                ver = None
            env_present = any(bool(os.environ.get(k)) for k in env_keys)
            return {
                "available": True,
                "binary": path,
                "version": ver,
                "configured": env_present if env_keys else True,
            }

        firecrawl_info = _probe_cli(self.firecrawl_bin, ["--version"], ("FIRECRAWL_API_KEY",))
        if firecrawl_info["available"] and not firecrawl_info["configured"]:
            fc_cfg = Path.home() / ".firecrawl"
            firecrawl_info["configured"] = fc_cfg.exists()

        decodo_info = _probe_cli(self.decodo_bin, ["--version"], ("DECODO_AUTH_TOKEN", "DECODO_API_KEY"))
        if decodo_info["available"] and not decodo_info["configured"]:
            try:
                who = self._run_subprocess([self.decodo_bin, "whoami"], timeout=5)
                decodo_info["configured"] = who.returncode == 0 and "not configured" not in (who.stdout + who.stderr).lower()
            except Exception:
                pass

        ytdlp_info = _probe_cli(self.ytdlp_bin, ["--version"], ())

        return {
            "checked_at": _utc_now_iso(),
            "backends": {
                "stdlib": {
                    "available": True,
                    "configured": True,
                    "httpx_available": httpx_available,
                    "pypdf_available": pypdf_available,
                },
                "rss": {"available": True, "configured": True},
                "firecrawl": firecrawl_info,
                "decodo": decodo_info,
                "ytdlp": ytdlp_info,
            },
        }

    def ingest_into_state(
        self,
        scrape_result: dict[str, Any],
        state: Any,
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        """Ingest a scrape_url record into JakeBrainState with content_sha256 deduplication."""
        if not isinstance(scrape_result, dict):
            return {"ok": False, "error": "scrape_result must be a dict"}
        if scrape_result.get("error"):
            return {
                "ok": False,
                "error": f"Cannot ingest errored scrape: {scrape_result.get('error')}",
                "url": scrape_result.get("url"),
            }

        canonical = str(scrape_result.get("canonical_url") or scrape_result.get("url") or "").strip()
        if not canonical:
            return {"ok": False, "error": "scrape_result missing url/canonical_url"}

        content_sha = str(scrape_result.get("content_sha256") or _sha256_hex(scrape_result.get("markdown", "")))
        tag_list = [str(t).strip() for t in (tags or []) if str(t).strip()]
        if "scraped_content" not in tag_list:
            tag_list.append("scraped_content")

        existing_row = None
        if hasattr(state, "connect"):
            conn = state.connect()
            rows = conn.execute(
                """
                SELECT id, attributes_json FROM semantic_entities
                WHERE entity_type = ? AND valid_to IS NULL
                ORDER BY id DESC
                """,
                ("web_document",),
            ).fetchall()
            for r in rows:
                try:
                    attrs = json.loads(r["attributes_json"])
                except Exception:
                    continue
                if attrs.get("content_sha256") == content_sha:
                    existing_row = {"id": int(r["id"]), "attributes": attrs}
                    break

        if existing_row is not None:
            return {
                "ok": True,
                "deduplicated": True,
                "action": "unchanged",
                "entity_id": existing_row["id"],
                "episode_id": None,
                "content_sha256": content_sha,
                "canonical_url": canonical,
            }

        attributes = {
            "url": scrape_result.get("url") or canonical,
            "canonical_url": canonical,
            "title": scrape_result.get("title") or canonical,
            "content_sha256": content_sha,
            "backend_used": scrape_result.get("backend_used") or "stdlib",
            "http_status": scrape_result.get("http_status"),
            "fetched_at": scrape_result.get("fetched_at") or _utc_now_iso(),
            "word_count": int(scrape_result.get("word_count") or 0),
            "text_excerpt": scrape_result.get("text_excerpt") or "",
            "markdown": scrape_result.get("markdown") or "",
            "links_count": len(scrape_result.get("links") or []),
            "metadata": scrape_result.get("metadata") or {},
            "robots_allowed": bool(scrape_result.get("robots_allowed", True)),
            "tags": tag_list,
        }
        source = f"content_scraper:{attributes['backend_used']}"
        entity_res = state.upsert_entity(
            entity_type="web_document",
            name=canonical,
            attributes=attributes,
            source=source,
            confidence=1.0,
            valid_from=attributes["fetched_at"],
        )

        summary = f"Scraped '{attributes['title']}' ({canonical}) [{attributes['word_count']} words, sha256={content_sha[:12]}]"
        episode_res = state.record_episode(
            actor="JakeBrainScraper",
            category="content.ingest",
            summary=summary,
            payload={
                "entity_id": entity_res.get("id"),
                "url": attributes["url"],
                "canonical_url": canonical,
                "content_sha256": content_sha,
                "backend_used": attributes["backend_used"],
                "http_status": attributes["http_status"],
                "fetched_at": attributes["fetched_at"],
                "word_count": attributes["word_count"],
            },
            outcome_score=1.0,
            tags=tag_list,
        )
        if hasattr(state, "connect"):
            try:
                state.connect().commit()
            except Exception:
                pass

        return {
            "ok": True,
            "deduplicated": False,
            "action": entity_res.get("action", "created"),
            "entity_id": entity_res.get("id"),
            "episode_id": episode_res.get("id"),
            "content_sha256": content_sha,
            "canonical_url": canonical,
        }


def scrape(url: str, **kwargs: Any) -> dict[str, Any]:
    """Convenience helper to scrape a single URL with ContentScraper."""
    timeout = kwargs.pop("timeout", 20)
    user_agent = kwargs.pop("user_agent", DEFAULT_USER_AGENT)
    scraper = ContentScraper(timeout=timeout, user_agent=user_agent)
    return scraper.scrape_url(url, **kwargs)
