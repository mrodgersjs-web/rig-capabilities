"""Read-only public library search and explicitly requested JakeBrain ingestion."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
from html import unescape
from html.parser import HTMLParser
from http.client import HTTPException
import json
import math
import re
from typing import Any
from unicodedata import normalize
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlencode, urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET


SUPPORTED_LIBRARIES = (
    "openlibrary", "gutenberg", "arxiv", "openalex", "semanticscholar",
    "pubmed", "crossref", "wikipedia",
)
USER_AGENT = "JakeBrainWorldLibraries/1.0 (mailto:mike@rodgersintelligence.com)"
_ENDPOINTS = {
    "openlibrary": ("Open Library", "https://openlibrary.org/search.json"),
    "gutenberg": ("Project Gutenberg via Gutendex", "https://gutendex.com/books/"),
    "arxiv": ("arXiv", "https://export.arxiv.org/api/query"),
    "openalex": ("OpenAlex", "https://api.openalex.org/works"),
    "semanticscholar": ("Semantic Scholar", "https://api.semanticscholar.org/graph/v1/paper/search"),
    "pubmed": ("PubMed", "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"),
    "crossref": ("Crossref", "https://api.crossref.org/works"),
    "wikipedia": ("Wikipedia", "https://en.wikipedia.org/w/api.php"),
}
_PUBMED_SUMMARY = _ENDPOINTS["pubmed"][1].replace("esearch.fcgi", "esummary.fcgi")
_WIKI_SUMMARY = "https://en.wikipedia.org/api/rest_v1/page/summary/"
_MAIL = "mike@rodgersintelligence.com"
_MAX_BYTES = 8 * 1024 * 1024


class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        if tag.rsplit(":", 1)[-1] in {"p", "br", "div", "title", "li", "sec"}:
            self.parts.append(" ")


def _clean(value):
    return " ".join(str(value or "").split())


def _plain(value):
    text = _clean(value)
    if re.search(r"</?[A-Za-z][^>]*>", text):
        parser = _Text()
        parser.feed(text)
        parser.close()
        text = "".join(parser.parts)
    else:
        text = unescape(text)
    return _clean(text)


def _strings(values):
    if isinstance(values, str):
        values = [values]
    return list(dict.fromkeys(text for v in (values or []) if (text := _clean(v))))


def _count(value):
    try:
        return max(0, int(value or 0))
    except (ValueError, TypeError, OverflowError):
        return 0


def _year(value):
    match = re.match(r"^\d{4}\b", str(value or ""))
    return int(match[0]) if match else None


def _doi(value):
    text = unquote(_clean(value)).lower()
    text = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", text)
    return text if re.fullmatch(r"10\.\d{4,9}/[^\s]+", text) else None


def _url(value):
    value = _clean(value)
    try:
        parsed = urlsplit(value)
        return value if parsed.scheme in {"http", "https"} and parsed.hostname else None
    except ValueError:
        return None


def _item(source, ident, title, *, authors=None, year=None, summary=None,
          url=None, doi=None, citation_count=None, open_access_url=None, tags=None):
    """Hash canonical normalized content, including source identity but not fetch time."""
    record = {
        "source": source, "id": _clean(ident), "title": _plain(title),
        "authors": _strings(authors), "year": _year(year), "summary": _plain(summary),
        "url": _url(url), "doi": _doi(doi), "citation_count": _count(citation_count),
        "open_access_url": _url(open_access_url), "tags": _strings(tags),
    }
    encoded = json.dumps(record, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return {**record, "content_sha256": sha256(encoded).hexdigest(),
            "fetched_at": datetime.now(timezone.utc).isoformat()}


def _openlibrary(data):
    for row in data["docs"]:
        key = row.get("key") or ""
        if key.startswith("/works/"):
            url = "https://openlibrary.org" + key
        elif key.startswith("OL") and key.endswith("W"):
            url = "https://openlibrary.org/works/" + key
        else:
            url = None
        ia = row.get("ia") or []
        yield _item("openlibrary", key, row.get("title"), authors=row.get("author_name"),
                    year=row.get("first_publish_year"), summary=row.get("subtitle"), url=url,
                    open_access_url=("https://archive.org/details/" + quote(ia[0], safe="")
                                     if ia and row.get("ebook_access") == "public" else None),
                    tags=(row.get("subject") or [])[:20])


def _gutenberg(data):
    for row in data["results"]:
        formats = row.get("formats") or {}
        full_text = next((url for mime, url in formats.items()
                          if mime.split(";", 1)[0] in {"text/html", "text/plain", "application/epub+zip"}
                          and _url(url)), None)
        ident = row.get("id")
        yield _item("gutenberg", ident, row.get("title"),
                    authors=[a.get("name") for a in row.get("authors", [])],
                    summary=" ".join(row.get("summaries") or []),
                    url=f"https://www.gutenberg.org/ebooks/{ident}" if ident else None,
                    open_access_url=full_text if row.get("copyright") is False else None,
                    tags=(row.get("subjects") or [])[:20])


def _arxiv(data):
    atom = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
    root = ET.fromstring(data)
    if root.tag != "{http://www.w3.org/2005/Atom}feed":
        raise ValueError("unexpected arXiv response type")
    for row in root.findall("a:entry", atom):
        ident = row.findtext("a:id", namespaces=atom)
        if ident and ident.rstrip("/").rsplit("/", 1)[-1] == "Error":
            raise ValueError("arXiv reported a query error")
        links = row.findall("a:link", atom)
        pdf = next((link.get("href") for link in links if link.get("type") == "application/pdf"), None)
        yield _item("arxiv", ident, row.findtext("a:title", namespaces=atom),
                    authors=[a.text for a in row.findall("a:author/a:name", atom)],
                    year=row.findtext("a:published", namespaces=atom),
                    summary=row.findtext("a:summary", namespaces=atom), url=ident,
                    doi=row.findtext("arxiv:doi", namespaces=atom), open_access_url=pdf,
                    tags=[c.get("term") for c in row.findall("a:category", atom)])


def _openalex(data):
    for row in data["results"]:
        inv = row.get("abstract_inverted_index") or {}
        summary = " ".join(word for _, word in sorted((p, w) for w, pos in inv.items() for p in pos))
        ids = row.get("ids") or {}
        oa = row.get("open_access") or {}
        location = row.get("best_oa_location") or {}
        yield _item("openalex", row.get("id"), row.get("title") or row.get("display_name"),
                    authors=[(a.get("author") or {}).get("display_name") for a in row.get("authorships", [])],
                    year=row.get("publication_year"), summary=summary,
                    url=_url(row.get("doi")) or row.get("id"), doi=row.get("doi") or ids.get("doi"),
                    citation_count=row.get("cited_by_count"),
                    open_access_url=location.get("pdf_url") or oa.get("oa_url"),
                    tags=[t.get("display_name") for t in (row.get("topics") or row.get("concepts") or [])][:20])


def _semanticscholar(data):
    rows = data.get("data", []) if data.get("total") == 0 else data["data"]
    if not isinstance(rows, list):
        raise ValueError("expected a Semantic Scholar results list")
    for row in rows:
        pdf = row.get("openAccessPdf") or {}
        ids = row.get("externalIds") or {}
        yield _item("semanticscholar", row.get("paperId"), row.get("title"),
                    authors=[a.get("name") for a in row.get("authors", [])], year=row.get("year"),
                    summary=row.get("abstract"), url=row.get("url"), doi=ids.get("DOI"),
                    citation_count=row.get("citationCount"), open_access_url=pdf.get("url"),
                    tags=row.get("fieldsOfStudy"))


def _pubmed(data):
    result = data["result"]
    for ident in result["uids"]:
        row = result[ident]
        if row.get("error"):
            continue
        ids = {a.get("idtype"): a.get("value") for a in row.get("articleids", [])}
        pmc = ids.get("pmc")
        yield _item("pubmed", ident, row.get("title"),
                    authors=[a.get("name") for a in row.get("authors", [])],
                    year=_year(row.get("pubdate")) or _year(row.get("sortpubdate")),
                    url=f"https://pubmed.ncbi.nlm.nih.gov/{ident}/", doi=ids.get("doi"),
                    open_access_url=f"https://pmc.ncbi.nlm.nih.gov/articles/{pmc}/" if pmc else None,
                    tags=row.get("pubtype"))


def _crossref(data):
    for row in data["message"]["items"]:
        date = next((d for key in ("published", "published-print", "published-online", "issued")
                     if (d := (row.get(key) or {}).get("date-parts"))), [[None]])
        authors = [_clean(" ".join(filter(None, (a.get("given"), a.get("family"))))) or a.get("name")
                   for a in row.get("author", [])]
        doi = _doi(row.get("DOI"))
        yield _item("crossref", doi or row.get("URL"), (row.get("title") or [None])[0],
                    authors=authors, year=(date[0] or [None])[0], summary=row.get("abstract"),
                    url=row.get("URL") or (f"https://doi.org/{doi}" if doi else None), doi=doi,
                    citation_count=row.get("is-referenced-by-count"), tags=row.get("subject"))


def _wikipedia(data):
    query = data.get("query") or {}
    for row in query.get("search", []):
        ident, title = row.get("pageid"), row.get("title")
        summary = row.get("_summary") or {}
        content_urls = summary.get("content_urls") or {}
        url = (content_urls.get("desktop") or {}).get("page")
        url = url or (f"https://en.wikipedia.org/?curid={ident}" if ident else None)
        yield _item("wikipedia", ident, title, summary=summary.get("extract") or row.get("snippet"),
                    url=url, open_access_url=url, tags=[summary.get("description")])


_PARSERS = dict(zip(SUPPORTED_LIBRARIES, (
    _openlibrary, _gutenberg, _arxiv, _openalex, _semanticscholar, _pubmed, _crossref, _wikipedia,
)))


def _words(text):
    return re.findall(r"[^\W_]+", normalize("NFKC", text or "").casefold())


def _title_key(text):
    return " ".join(_words(text))


def _score(record, terms):
    title = set(_words(record["title"]))
    meta = set(_words(" ".join([record["summary"], *record["tags"]])))
    match = (4 * len(terms & title) + len(terms & meta)) / max(1, len(terms))
    citations = min(1.5, math.log1p(record["citation_count"]) / 8)
    return match + citations


def _deduplicate(ranked):
    """Order groups by their strongest hit and retain an explicit DOI when found."""
    titled = [(record, _title_key(record["title"])) for record in ranked]
    dois_by_title = {}
    for record, title in titled:
        if title and record["doi"]:
            dois_by_title.setdefault(title, set()).add(record["doi"])
    chosen = {}
    for record, title in titled:
        if record["doi"]:
            group = ("doi", record["doi"])
        elif title:
            matches = dois_by_title.get(title, set())
            if len(matches) > 1:
                # The exact same title maps to conflicting DOIs. Keep the
                # identified records rather than inventing a third match.
                continue
            group = ("doi", next(iter(matches))) if matches else ("title", title)
        else:
            group = ("id", record["source"], record["id"])
        incumbent = chosen.setdefault(group, record)
        if record["doi"] and not incumbent["doi"]:
            # Preserve the group's position without inventing hybrid provenance.
            chosen[group] = record
    return list(chosen.values())


class WorldLibrariesClient:
    """Fetch HTTPS metadata without API keys and separate failures by source."""

    def __init__(self, timeout: float = 8.0):
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("timeout must be finite and positive")
        self.timeout = timeout

    def list_sources(self) -> list[dict]:
        return [{"source": source, "name": name, "url": url, "requires_api_key": False}
                for source, (name, url) in _ENDPOINTS.items()]

    def _get(self, base, params=None, *, xml=False):
        url = f"{base}?{urlencode(params)}" if params else base
        req = Request(url, headers={"User-Agent": USER_AGENT,
                                    "Accept": "application/atom+xml" if xml else "application/json"})
        with urlopen(req, timeout=self.timeout) as response:
            raw = response.read(_MAX_BYTES + 1)
        if len(raw) > _MAX_BYTES:
            raise ValueError("response exceeds size limit")
        if xml:
            if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
                raise ValueError("DTD declarations are not supported")
            return raw
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("expected a JSON object")
        if data.get("error") or data.get("errors"):
            raise ValueError("API returned an error object")
        return data

    def _fetch(self, source, query, limit):
        url = _ENDPOINTS[source][1]
        if source == "openlibrary":
            fields = "key,title,subtitle,author_name,first_publish_year,subject,ebook_access,ia"
            return self._get(url, {"q": query, "limit": limit, "fields": fields})
        if source == "gutenberg":
            return self._get(url, {"search": query})
        if source == "arxiv":
            phrase = query.replace('"', ' ').replace('\\', ' ')
            return self._get(url, {"search_query": f'all:"{phrase}"', "start": 0, "max_results": limit}, xml=True)
        if source == "openalex":
            return self._get(url, {"search": query, "per-page": limit, "mailto": _MAIL})
        if source == "semanticscholar":
            fields = "paperId,title,authors,year,abstract,url,externalIds,citationCount,openAccessPdf,fieldsOfStudy"
            return self._get(url, {"query": query, "limit": limit, "fields": fields})
        if source == "pubmed":
            common = {"db": "pubmed", "retmode": "json", "tool": "JakeBrainWorldLibraries", "email": _MAIL}
            ids = self._get(url, {**common, "term": query, "retmax": limit, "sort": "relevance"})["esearchresult"]["idlist"]
            return self._get(_PUBMED_SUMMARY, {**common, "id": ",".join(ids)}) if ids else {"result": {"uids": []}}
        if source == "crossref":
            return self._get(url, {"query.bibliographic": query, "rows": limit, "mailto": _MAIL})
        if source == "wikipedia":
            data = self._get(url, {"action": "query", "list": "search", "srsearch": query,
                                   "srlimit": limit, "format": "json", "formatversion": 2})
            rows = data["query"]["search"]
            # One optional REST enrichment call, avoiding a cascade of requests or
            # losing usable Action API results when REST is unavailable.
            if rows and rows[0].get("title"):
                try:
                    rows[0]["_summary"] = self._get(_WIKI_SUMMARY + quote(rows[0]["title"].replace(" ", "_"), safe=""))
                except HTTPError as exc:
                    exc.close()
                except (OSError, HTTPException, ValueError):
                    pass
            return data
        raise ValueError("unknown source")

    def search_source(self, source: str, query: str, limit: int = 5) -> dict:
        empty = {"source": source, "ok": False, "error": None, "items": []}
        if not isinstance(source, str) or source not in _PARSERS:
            return {**empty, "error": "unsupported source"}
        if not isinstance(query, str) or not query.strip():
            return {**empty, "error": "query must not be empty"}
        if type(limit) is not int or not 1 <= limit <= 100:
            return {**empty, "error": "limit must be an integer from 1 to 100"}
        try:
            items = []
            for item in _PARSERS[source](self._fetch(source, query.strip(), limit)):
                if item["id"] and item["title"]:
                    items.append(item)
                    if len(items) == limit:
                        break
            return {**empty, "ok": True, "items": items}
        except HTTPError as exc:
            reason = f"HTTP {exc.code}"
            retry = exc.headers.get("Retry-After") if exc.headers else None
            if exc.code == 429 and retry:
                reason += f" (Retry-After: {retry})"
            exc.close()
        except (TimeoutError, URLError, HTTPException) as exc:
            reason = f"network error: {exc}"
        except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError, ET.ParseError) as exc:
            reason = f"{type(exc).__name__}: {exc}"
        return {**empty, "error": reason}

    def federated_search(self, query: str, sources: list[str] | None = None,
                         limit_per_source: int = 3, max_workers: int = 6) -> dict:
        if type(max_workers) is not int or max_workers < 1:
            raise ValueError("max_workers must be a positive integer")
        selected = list(dict.fromkeys(SUPPORTED_LIBRARIES if sources is None else sources))
        per_source = {}
        if selected:
            def run(source):
                return self.search_source(source, query, limit_per_source)

            with ThreadPoolExecutor(max_workers=min(max_workers, len(selected))) as pool:
                per_source = dict(zip(selected, pool.map(run, selected)))
        terms = set(_words(query)) if isinstance(query, str) else set()
        ranked = sorted((record for status in per_source.values() for record in status["items"]),
                        key=lambda record: _score(record, terms), reverse=True)
        items = _deduplicate(ranked)
        return {"ok": any(s["ok"] for s in per_source.values()), "query": query,
                "sources_queried": selected, "total_results": len(items),
                "per_source": per_source, "items": items}

    def ingest_into_state(self, search_result: dict, state: Any, max_items: int = 15) -> dict:
        """Write records and an episode to the caller's state, never the default state."""
        if type(max_items) is not int or max_items < 0:
            raise ValueError("max_items must be a nonnegative integer")
        if not search_result.get("ok"):
            return {"ok": False, "ingested": 0, "entity_ids": [], "episode_id": None}
        records = search_result["items"][:max_items]
        entity_ids = []
        evidence = []
        for record in records:
            source = record["source"]
            name = f"doi:{record['doi']}" if record["doi"] else f"{source}:{record['id']}"
            # Fetch time is an observation, not a semantic change. It goes in
            # the episode and initial/revision valid_from via the state API.
            attributes = {key: value for key, value in record.items() if key != "fetched_at"}
            entity = state.upsert_entity("library_record", name, attributes, source=source,
                                         valid_from=record["fetched_at"])
            entity_ids.append(entity["id"])
            evidence.append({key: record[key] for key in ("source", "id", "content_sha256", "fetched_at")})
        query = search_result.get("query", "")
        episode = state.record_episode(actor="Jake", category="world_libraries",
                                       summary=f"World Libraries: {query} ({len(entity_ids)} records)",
                                       payload={"query": query, "entity_ids": entity_ids, "evidence": evidence,
                                                "sources_queried": search_result.get("sources_queried", [])},
                                       tags=["world_libraries"])
        return {"ok": True, "ingested": len(entity_ids), "entity_ids": entity_ids,
                "episode_id": episode["id"]}
