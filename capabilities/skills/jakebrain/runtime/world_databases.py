#!/usr/bin/env python3
"""JakeBrain World Databases & Structured Public Intel Connector.

Provides live, read-only query access to 7 major global structured databases:
1. Wikidata (`wikidata`) — structured global entity graph
2. World Bank Indicators (`worldbank`) — global macroeconomic & demographic indicators
3. SEC EDGAR (`sec_edgar`) — US public company filings & ticker metadata
4. GitHub Public Search (`github`) — open-source repositories, stars, topics, languages
5. Hacker News Algolia (`hackernews`) — real-time tech/founder/engineering signal
6. FRED Public CSV / St. Louis Fed (`fred`) — keyless US macroeconomic series
7. Data.gov / CKAN Catalog (`datagov`) — US federal open datasets

All results are normalized into a uniform record schema with SHA-256 content
provenance hashes, graceful per-database error isolation, and direct ingestion
into `JakeBrainState` (Semantic Tier 3 + Episodic Tier 2 + Hash-Chained Event Log).
"""
from __future__ import annotations

import concurrent.futures
import csv
import datetime as dt
import hashlib
import io
import json
import os
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

SUPPORTED_DATABASES: Tuple[str, ...] = (
    "wikidata",
    "worldbank",
    "sec_edgar",
    "github",
    "hackernews",
    "fred",
    "datagov",
)

DEFAULT_USER_AGENT = "JakeBrainWorldDB/1.0 (mike@rodgersintelligence.com)"

DATABASE_CATALOG: Tuple[Dict[str, Any], ...] = (
    {
        "id": "wikidata",
        "name": "Wikidata Global Entity Graph",
        "category": "knowledge_graph",
        "endpoint": "https://www.wikidata.org/w/api.php",
        "auth": "keyless",
        "description": "Structured global entity graph (100M+ entities, Q-IDs, labels, descriptions).",
    },
    {
        "id": "worldbank",
        "name": "World Bank Indicators API",
        "category": "macroeconomics",
        "endpoint": "https://api.worldbank.org/v2",
        "auth": "keyless",
        "description": "Global GDP, inflation, labor, trade, and demographic time-series & indicator catalog.",
    },
    {
        "id": "sec_edgar",
        "name": "SEC EDGAR Public Filings & Company Index",
        "category": "corporate_filings",
        "endpoint": "https://efts.sec.gov/LATEST/search-index",
        "auth": "keyless (polite User-Agent required)",
        "description": "US public company 10-K/10-Q/8-K filings search and CIK/ticker directory.",
    },
    {
        "id": "github",
        "name": "GitHub Public Repository Search",
        "category": "code_tech",
        "endpoint": "https://api.github.com/search/repositories",
        "auth": "keyless (optional GITHUB_TOKEN env)",
        "description": "Open-source repositories, stars, forks, topics, and primary languages.",
    },
    {
        "id": "hackernews",
        "name": "Hacker News Algolia Search",
        "category": "community_intelligence",
        "endpoint": "https://hn.algolia.com/api/v1/search",
        "auth": "keyless",
        "description": "Real-time tech, founder, and engineering stories and discussions.",
    },
    {
        "id": "fred",
        "name": "FRED St. Louis Fed Macroeconomic Series",
        "category": "macroeconomics",
        "endpoint": "https://fred.stlouisfed.org/graph/fredgraph.csv",
        "auth": "keyless",
        "description": "US Federal Reserve economic time-series (GDP, UNRATE, CPIAUCSL, FEDFUNDS, DGS10, etc.).",
    },
    {
        "id": "datagov",
        "name": "Data.gov Federal CKAN Catalog",
        "category": "public_datasets",
        "endpoint": "https://catalog.data.gov/api/3/action/package_search",
        "auth": "keyless",
        "description": "300,000+ US federal open datasets, publishers, and resource links.",
    },
)

FRED_SERIES_DIRECTORY: Dict[str, Dict[str, str]] = {
    "GDP": {
        "title": "Gross Domestic Product (GDP)",
        "units": "Billions of Dollars, Seasonally Adjusted Annual Rate",
        "frequency": "Quarterly",
        "keywords": "gdp gross domestic product output economy growth us",
    },
    "GDPC1": {
        "title": "Real Gross Domestic Product (GDPC1)",
        "units": "Billions of Chained 2017 Dollars",
        "frequency": "Quarterly",
        "keywords": "real gdp output economic growth inflation adjusted",
    },
    "UNRATE": {
        "title": "Unemployment Rate (UNRATE)",
        "units": "Percent, Seasonally Adjusted",
        "frequency": "Monthly",
        "keywords": "unemployment jobless labor employment jobs rate",
    },
    "CPIAUCSL": {
        "title": "Consumer Price Index for All Urban Consumers: All Items (CPIAUCSL)",
        "units": "Index 1982-1984=100, Seasonally Adjusted",
        "frequency": "Monthly",
        "keywords": "cpi inflation consumer price index prices cost of living",
    },
    "FEDFUNDS": {
        "title": "Federal Funds Effective Rate (FEDFUNDS)",
        "units": "Percent",
        "frequency": "Monthly",
        "keywords": "fed funds interest rate monetary policy federal reserve fomc",
    },
    "DGS10": {
        "title": "Market Yield on U.S. Treasury Securities at 10-Year Constant Maturity (DGS10)",
        "units": "Percent",
        "frequency": "Daily",
        "keywords": "10 year treasury yield bonds rates debt dgs10",
    },
    "PAYEMS": {
        "title": "All Employees, Total Nonfarm (PAYEMS)",
        "units": "Thousands of Persons, Seasonally Adjusted",
        "frequency": "Monthly",
        "keywords": "nonfarm payrolls employment jobs workforce labor",
    },
    "M2SL": {
        "title": "M2 Money Supply (M2SL)",
        "units": "Billions of Dollars, Seasonally Adjusted",
        "frequency": "Monthly",
        "keywords": "m2 money supply liquidity monetary",
    },
}

WORLDBANK_KEYWORD_INDICATORS: Tuple[Tuple[Tuple[str, ...], str, str], ...] = (
    (("inflation", "cpi", "price", "prices"), "FP.CPI.TOTL.ZG", "Inflation, consumer prices (annual %)"),
    (("unemployment", "jobless", "labor", "jobs"), "SL.UEM.TOTL.ZS", "Unemployment, total (% of total labor force)"),
    (("population", "demographics", "people"), "SP.POP.TOTL", "Population, total"),
    (("gdp per capita", "income", "per capita"), "NY.GDP.PCAP.CD", "GDP per capita (current US$)"),
    (("gdp growth", "growth"), "NY.GDP.MKTP.KD.ZG", "GDP growth (annual %)"),
    (("exports", "trade"), "NE.EXP.GNFS.ZS", "Exports of goods and services (% of GDP)"),
    (("internet", "broadband", "digital"), "IT.NET.USER.ZS", "Individuals using the Internet (% of population)"),
    (("gdp", "economy", "output", "macro"), "NY.GDP.MKTP.CD", "GDP (current US$)"),
)


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format with Z suffix."""
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def canonical_json(obj: Any) -> str:
    """Deterministic compact JSON serialization for hashing."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def sha256_hex(text: str) -> str:
    """Compute SHA-256 hex digest of UTF-8 text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize_record(
    *,
    database: str,
    record_id: str,
    title: str,
    summary: str,
    url: str,
    metrics: Optional[Dict[str, Any]] = None,
    updated_at: Optional[str] = None,
    fetched_at: Optional[str] = None,
) -> Dict[str, Any]:
    """Build a normalized world database record with deterministic SHA-256 provenance hash."""
    now = fetched_at or utc_now_iso()
    db_name = str(database).strip().lower()
    rid = str(record_id or "").strip() or sha256_hex(f"{db_name}:{title}:{url}")[:16]
    clean_title = str(title or "").strip() or rid
    clean_summary = re.sub(r"\s+", " ", str(summary or "").strip())
    clean_url = str(url or "").strip()
    clean_metrics = dict(metrics or {})
    clean_updated = str(updated_at or "").strip() or now

    core_for_hash = {
        "database": db_name,
        "id": rid,
        "title": clean_title,
        "summary": clean_summary,
        "url": clean_url,
        "metrics": clean_metrics,
        "updated_at": clean_updated,
    }
    content_hash = sha256_hex(canonical_json(core_for_hash))
    return {
        "database": db_name,
        "id": rid,
        "title": clean_title,
        "summary": clean_summary,
        "url": clean_url,
        "metrics": clean_metrics,
        "updated_at": clean_updated,
        "content_sha256": content_hash,
        "fetched_at": now,
    }


# ----------------------------------------------------------------------
# Pure Payload Parsers (Unit-testable without network)
# ----------------------------------------------------------------------
def parse_wikidata_payload(payload: Any, limit: int = 5, fetched_at: Optional[str] = None) -> List[Dict[str, Any]]:
    """Parse Wikidata wbsearchentities JSON response into normalized records."""
    if not isinstance(payload, dict):
        return []
    items = payload.get("search")
    if not isinstance(items, list):
        return []
    now = fetched_at or utc_now_iso()
    records: List[Dict[str, Any]] = []
    for idx, item in enumerate(items[: max(1, int(limit))], start=1):
        if not isinstance(item, dict):
            continue
        qid = str(item.get("id") or item.get("title") or f"Q_UNKNOWN_{idx}").strip()
        label = str(item.get("label") or qid).strip()
        desc = str(item.get("description") or "Wikidata structured entity").strip()
        concept_uri = str(item.get("concepturi") or item.get("url") or f"https://www.wikidata.org/wiki/{qid}").strip()
        if concept_uri.startswith("//"):
            concept_uri = "https:" + concept_uri
        aliases = item.get("aliases") if isinstance(item.get("aliases"), list) else []
        match_info = item.get("match") if isinstance(item.get("match"), dict) else {}
        records.append(
            normalize_record(
                database="wikidata",
                record_id=qid,
                title=f"{label} ({qid})",
                summary=desc,
                url=concept_uri,
                metrics={
                    "qid": qid,
                    "label": label,
                    "rank": idx,
                    "aliases": [str(a) for a in aliases[:5]],
                    "match_type": str(match_info.get("type") or ""),
                },
                updated_at=now,
                fetched_at=now,
            )
        )
    return records


def parse_worldbank_series_payload(
    payload: Any,
    country: str = "USA",
    indicator: str = "NY.GDP.MKTP.CD",
    limit: int = 5,
    fetched_at: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Parse World Bank v2 country indicator JSON array `[meta, entries]` into normalized records."""
    if not isinstance(payload, list) or len(payload) < 2 or not isinstance(payload[1], list):
        return []
    entries = [e for e in payload[1] if isinstance(e, dict) and e.get("value") is not None]
    if not entries:
        return []
    now = fetched_at or utc_now_iso()
    meta = payload[0] if isinstance(payload[0], dict) else {}
    last_updated = str(meta.get("lastupdated") or now).strip()

    records: List[Dict[str, Any]] = []
    for entry in entries[: max(1, int(limit))]:
        ind_obj = entry.get("indicator") if isinstance(entry.get("indicator"), dict) else {}
        cnt_obj = entry.get("country") if isinstance(entry.get("country"), dict) else {}
        ind_id = str(ind_obj.get("id") or indicator).strip()
        ind_name = str(ind_obj.get("value") or ind_id).strip()
        cnt_id = str(entry.get("countryiso3code") or cnt_obj.get("id") or country).strip()
        cnt_name = str(cnt_obj.get("value") or cnt_id).strip()
        date_str = str(entry.get("date") or "").strip()
        val = entry.get("value")
        unit = str(entry.get("unit") or "").strip()
        obs_status = str(entry.get("obs_status") or "").strip()

        rec_id = f"{cnt_id}:{ind_id}:{date_str}"
        title = f"{cnt_name} — {ind_name} ({date_str})"
        val_fmt = f"{val:,.2f}" if isinstance(val, (int, float)) else str(val)
        summary = f"World Bank {ind_name} for {cnt_name} in {date_str}: {val_fmt} {unit}".strip()
        url = f"https://data.worldbank.org/indicator/{urllib.parse.quote(ind_id)}?locations={urllib.parse.quote(cnt_id)}"
        records.append(
            normalize_record(
                database="worldbank",
                record_id=rec_id,
                title=title,
                summary=summary,
                url=url,
                metrics={
                    "country_code": cnt_id,
                    "country_name": cnt_name,
                    "indicator_id": ind_id,
                    "indicator_name": ind_name,
                    "period": date_str,
                    "value": val,
                    "unit": unit,
                    "obs_status": obs_status,
                },
                updated_at=last_updated if last_updated else date_str,
                fetched_at=now,
            )
        )
    return records


def parse_worldbank_indicators_payload(
    payload: Any,
    query: str = "",
    limit: int = 5,
    fetched_at: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Parse World Bank v2 indicator directory payload `[meta, indicators]` filtered by keyword."""
    if not isinstance(payload, list) or len(payload) < 2 or not isinstance(payload[1], list):
        return []
    now = fetched_at or utc_now_iso()
    tokens = [t.lower() for t in re.findall(r"[A-Za-z0-9_]+", query or "") if len(t) >= 2]
    candidates = [e for e in payload[1] if isinstance(e, dict)]
    scored: List[Tuple[int, Dict[str, Any]]] = []
    for item in candidates:
        ind_id = str(item.get("id") or "")
        name = str(item.get("name") or "")
        note = str(item.get("sourceNote") or "")
        haystack = f"{ind_id} {name} {note}".lower()
        score = sum(3 if tok in name.lower() else (1 if tok in haystack else 0) for tok in tokens) if tokens else 1
        if score > 0:
            scored.append((score, item))
    scored.sort(key=lambda pair: (-pair[0], str(pair[1].get("id") or "")))
    selected = [item for _, item in scored[: max(1, int(limit))]]
    if not selected:
        selected = candidates[: max(1, int(limit))]

    records: List[Dict[str, Any]] = []
    for item in selected:
        ind_id = str(item.get("id") or "WB_IND").strip()
        name = str(item.get("name") or ind_id).strip()
        note = str(item.get("sourceNote") or "World Bank macroeconomic indicator").strip()
        src_obj = item.get("source") if isinstance(item.get("source"), dict) else {}
        source_name = str(src_obj.get("value") or "World Bank").strip()
        url = f"https://data.worldbank.org/indicator/{urllib.parse.quote(ind_id)}"
        records.append(
            normalize_record(
                database="worldbank",
                record_id=ind_id,
                title=f"{name} ({ind_id})",
                summary=note[:360],
                url=url,
                metrics={
                    "indicator_id": ind_id,
                    "source": source_name,
                },
                updated_at=now,
                fetched_at=now,
            )
        )
    return records


def parse_sec_edgar_efts_payload(payload: Any, limit: int = 5, fetched_at: Optional[str] = None) -> List[Dict[str, Any]]:
    """Parse SEC EDGAR EFTS `search-index` JSON payload into normalized records."""
    if not isinstance(payload, dict):
        return []
    hits_outer = payload.get("hits")
    if not isinstance(hits_outer, dict):
        return []
    hits = hits_outer.get("hits")
    if not isinstance(hits, list):
        return []
    now = fetched_at or utc_now_iso()
    total_obj = hits_outer.get("total")
    total_hits = total_obj.get("value", 0) if isinstance(total_obj, dict) else (total_obj if isinstance(total_obj, int) else len(hits))

    records: List[Dict[str, Any]] = []
    for hit in hits[: max(1, int(limit))]:
        if not isinstance(hit, dict):
            continue
        doc_id = str(hit.get("_id") or "").strip()
        src = hit.get("_source") if isinstance(hit.get("_source"), dict) else {}
        form = str(src.get("form") or src.get("root_form") or "FILING").strip()
        file_date = str(src.get("file_date") or src.get("period_ending") or now).strip()
        display_names = src.get("display_names") if isinstance(src.get("display_names"), list) else []
        entity_name = str(display_names[0] if display_names else (src.get("entity") or "SEC Filer")).strip()
        ciks = src.get("ciks") if isinstance(src.get("ciks"), list) else []
        cik = str(ciks[0] if ciks else (src.get("cik") or "")).strip()
        adsh = str(src.get("adsh") or doc_id.split(":")[0] or doc_id).strip()
        file_desc = str(src.get("file_description") or src.get("form") or "SEC EDGAR Filing").strip()

        cik_num = cik.lstrip("0") or "0"
        adsh_clean = adsh.replace("-", "")
        if cik and adsh_clean:
            url = f"https://www.sec.gov/Archives/edgar/data/{cik_num}/{adsh_clean}/{adsh}-index.htm"
        elif cik:
            url = f"https://www.sec.gov/edgar/browse/?CIK={urllib.parse.quote(cik)}"
        else:
            url = "https://www.sec.gov/edgar/searchedgar/companysearch"

        records.append(
            normalize_record(
                database="sec_edgar",
                record_id=doc_id or f"{cik}:{form}:{file_date}",
                title=f"{entity_name} — Form {form} ({file_date})",
                summary=f"SEC EDGAR Form {form} filed by {entity_name} on {file_date}. {file_desc}".strip(),
                url=url,
                metrics={
                    "cik": cik,
                    "form": form,
                    "file_date": file_date,
                    "accession_number": adsh,
                    "total_search_hits": total_hits,
                    "score": hit.get("_score"),
                },
                updated_at=file_date,
                fetched_at=now,
            )
        )
    return records


def parse_sec_company_tickers_payload(
    payload: Any,
    query: str = "",
    limit: int = 5,
    fetched_at: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Parse SEC `company_tickers.json` directory matching query by ticker, name, or CIK."""
    if not isinstance(payload, dict):
        return []
    now = fetched_at or utc_now_iso()
    q_clean = (query or "").strip().lower()
    tokens = [t.lower() for t in re.findall(r"[A-Za-z0-9]+", q_clean)]
    scored: List[Tuple[int, Dict[str, Any]]] = []

    for val in payload.values():
        if not isinstance(val, dict):
            continue
        ticker = str(val.get("ticker") or "").strip()
        title = str(val.get("title") or "").strip()
        cik_raw = val.get("cik_str")
        cik_padded = str(cik_raw or "").zfill(10)
        t_low = ticker.lower()
        name_low = title.lower()

        score = 0
        if not q_clean:
            score = 1
        elif q_clean == t_low or q_clean == str(cik_raw).lower() or q_clean == cik_padded:
            score = 100
        elif q_clean in name_low:
            score = 50
        elif tokens:
            for tok in tokens:
                if tok == t_low:
                    score += 40
                elif tok in name_low:
                    score += 15
        if score > 0:
            scored.append((score, val))

    scored.sort(key=lambda pair: (-pair[0], str(pair[1].get("ticker") or "")))
    records: List[Dict[str, Any]] = []
    for _, item in scored[: max(1, int(limit))]:
        ticker = str(item.get("ticker") or "").strip().upper()
        title = str(item.get("title") or ticker).strip()
        cik_raw = str(item.get("cik_str") or "").strip()
        cik_padded = cik_raw.zfill(10)
        url = f"https://www.sec.gov/edgar/browse/?CIK={cik_padded}"
        records.append(
            normalize_record(
                database="sec_edgar",
                record_id=f"CIK{cik_padded}",
                title=f"{title} ({ticker}) — CIK {cik_padded}",
                summary=f"SEC EDGAR registered issuer {title} (Ticker: {ticker}, CIK: {cik_padded}).",
                url=url,
                metrics={
                    "cik": cik_padded,
                    "ticker": ticker,
                    "company_name": title,
                },
                updated_at=now,
                fetched_at=now,
            )
        )
    return records


def parse_github_repos_payload(payload: Any, limit: int = 5, fetched_at: Optional[str] = None) -> List[Dict[str, Any]]:
    """Parse GitHub `/search/repositories` JSON payload into normalized records."""
    if not isinstance(payload, dict):
        return []
    items = payload.get("items")
    if not isinstance(items, list):
        return []
    now = fetched_at or utc_now_iso()
    total_count = int(payload.get("total_count") or len(items))
    records: List[Dict[str, Any]] = []
    for repo in items[: max(1, int(limit))]:
        if not isinstance(repo, dict):
            continue
        full_name = str(repo.get("full_name") or repo.get("name") or "unknown/repo").strip()
        repo_id = str(repo.get("id") or full_name).strip()
        desc = str(repo.get("description") or "GitHub public repository").strip()
        html_url = str(repo.get("html_url") or f"https://github.com/{full_name}").strip()
        stars = int(repo.get("stargazers_count") or 0)
        forks = int(repo.get("forks_count") or 0)
        issues = int(repo.get("open_issues_count") or 0)
        language = str(repo.get("language") or "").strip()
        topics = repo.get("topics") if isinstance(repo.get("topics"), list) else []
        updated_at = str(repo.get("updated_at") or repo.get("pushed_at") or now).strip()

        records.append(
            normalize_record(
                database="github",
                record_id=full_name,
                title=full_name,
                summary=desc,
                url=html_url,
                metrics={
                    "repo_id": repo_id,
                    "stars": stars,
                    "forks": forks,
                    "open_issues": issues,
                    "language": language,
                    "topics": [str(t) for t in topics[:8]],
                    "total_search_count": total_count,
                },
                updated_at=updated_at,
                fetched_at=now,
            )
        )
    return records


def parse_hackernews_payload(payload: Any, limit: int = 5, fetched_at: Optional[str] = None) -> List[Dict[str, Any]]:
    """Parse Hacker News Algolia `/api/v1/search` JSON payload into normalized records."""
    if not isinstance(payload, dict):
        return []
    hits = payload.get("hits")
    if not isinstance(hits, list):
        return []
    now = fetched_at or utc_now_iso()
    nb_hits = int(payload.get("nbHits") or len(hits))
    records: List[Dict[str, Any]] = []
    for hit in hits[: max(1, int(limit))]:
        if not isinstance(hit, dict):
            continue
        object_id = str(hit.get("objectID") or "").strip()
        title = str(hit.get("title") or hit.get("story_title") or f"HN Item {object_id}").strip()
        author = str(hit.get("author") or "unknown").strip()
        points = int(hit.get("points") or 0)
        num_comments = int(hit.get("num_comments") or 0)
        created_at = str(hit.get("created_at") or now).strip()
        hn_url = f"https://news.ycombinator.com/item?id={object_id}" if object_id else "https://news.ycombinator.com"
        ext_url = str(hit.get("url") or hn_url).strip()
        story_text = str(hit.get("story_text") or hit.get("comment_text") or "").strip()
        clean_snippet = re.sub(r"<[^>]+>", " ", story_text)
        summary = f"HN story by {author} ({points} pts, {num_comments} comments)."
        if clean_snippet:
            summary = f"{summary} {clean_snippet[:240]}"

        records.append(
            normalize_record(
                database="hackernews",
                record_id=object_id or sha256_hex(title)[:12],
                title=title,
                summary=summary,
                url=ext_url,
                metrics={
                    "object_id": object_id,
                    "points": points,
                    "num_comments": num_comments,
                    "author": author,
                    "hn_discussion_url": hn_url,
                    "total_search_hits": nb_hits,
                },
                updated_at=created_at,
                fetched_at=now,
            )
        )
    return records


def resolve_fred_series_id(query_or_series: str) -> str:
    """Resolve a user query or series code to a valid FRED series ID."""
    raw = (query_or_series or "").strip()
    if not raw:
        return "GDP"
    upper = raw.upper()
    if upper in FRED_SERIES_DIRECTORY:
        return upper
    if re.fullmatch(r"[A-Z0-9_]{2,20}", raw) and any(c.isupper() or c.isdigit() for c in raw):
        return upper
    low = raw.lower()
    best_series = "GDP"
    best_score = 0
    for series_id, meta in FRED_SERIES_DIRECTORY.items():
        kw = f"{series_id.lower()} {meta['title'].lower()} {meta['keywords'].lower()}"
        score = 0
        for tok in re.findall(r"[a-z0-9]+", low):
            if tok == series_id.lower():
                score += 50
            elif tok in kw:
                score += 10
        if score > best_score:
            best_score = score
            best_series = series_id
    return best_series


def parse_fred_csv_payload(
    csv_text: str,
    series_id: str = "GDP",
    limit: int = 5,
    fetched_at: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Parse FRED `fredgraph.csv` text into normalized records (latest observations first)."""
    if not isinstance(csv_text, str) or not csv_text.strip():
        return []
    now = fetched_at or utc_now_iso()
    sid = str(series_id or "GDP").strip().upper()
    meta = FRED_SERIES_DIRECTORY.get(
        sid,
        {
            "title": f"FRED Economic Series {sid}",
            "units": "Index / Rate / Value",
            "frequency": "Periodic",
        },
    )
    reader = csv.reader(io.StringIO(csv_text.strip()))
    rows = list(reader)
    if len(rows) <= 1:
        return []

    valid_obs: List[Tuple[str, float, str]] = []
    for row in rows[1:]:
        if len(row) < 2:
            continue
        date_str = str(row[0]).strip()
        val_str = str(row[1]).strip()
        if not date_str or not val_str or val_str == ".":
            continue
        try:
            num_val = float(val_str)
        except ValueError:
            continue
        valid_obs.append((date_str, num_val, val_str))

    if not valid_obs:
        return []

    latest_obs = list(reversed(valid_obs))[: max(1, int(limit))]
    records: List[Dict[str, Any]] = []
    for idx, (date_str, num_val, raw_str) in enumerate(latest_obs):
        prev_val: Optional[float] = None
        if idx + 1 < len(latest_obs):
            prev_val = latest_obs[idx + 1][1]
        delta = round(num_val - prev_val, 6) if prev_val is not None else None
        url = f"https://fred.stlouisfed.org/series/{urllib.parse.quote(sid)}"
        records.append(
            normalize_record(
                database="fred",
                record_id=f"{sid}:{date_str}",
                title=f"{meta['title']} — {date_str}",
                summary=f"FRED {sid} ({meta['title']}) on {date_str}: {raw_str} ({meta['units']}).",
                url=url,
                metrics={
                    "series_id": sid,
                    "series_title": meta["title"],
                    "observation_date": date_str,
                    "value": num_val,
                    "previous_value": prev_val,
                    "change": delta,
                    "units": meta["units"],
                    "frequency": meta["frequency"],
                    "total_observations": len(valid_obs),
                },
                updated_at=date_str,
                fetched_at=now,
            )
        )
    return records


def parse_datagov_payload(payload: Any, limit: int = 5, fetched_at: Optional[str] = None) -> List[Dict[str, Any]]:
    """Parse Data.gov CKAN `package_search` JSON payload into normalized records."""
    if not isinstance(payload, dict):
        return []
    result = payload.get("result")
    if not isinstance(result, dict):
        return []
    results = result.get("results")
    if not isinstance(results, list):
        return []
    now = fetched_at or utc_now_iso()
    total_count = int(result.get("count") or len(results))
    records: List[Dict[str, Any]] = []
    for pkg in results[: max(1, int(limit))]:
        if not isinstance(pkg, dict):
            continue
        pkg_id = str(pkg.get("id") or pkg.get("name") or "datagov_pkg").strip()
        slug = str(pkg.get("name") or pkg_id).strip()
        title = str(pkg.get("title") or slug).strip()
        notes = str(pkg.get("notes") or "US Federal Open Dataset on Data.gov").strip()
        org = pkg.get("organization") if isinstance(pkg.get("organization"), dict) else {}
        org_title = str(org.get("title") or org.get("name") or "US Federal Agency").strip()
        resources = pkg.get("resources") if isinstance(pkg.get("resources"), list) else []
        formats = sorted({str(r.get("format") or "").upper() for r in resources if isinstance(r, dict) and r.get("format")})
        modified = str(pkg.get("metadata_modified") or pkg.get("metadata_created") or now).strip()
        url = f"https://catalog.data.gov/dataset/{urllib.parse.quote(slug)}"

        records.append(
            normalize_record(
                database="datagov",
                record_id=pkg_id,
                title=title,
                summary=f"[{org_title}] {notes[:320]}",
                url=url,
                metrics={
                    "dataset_slug": slug,
                    "organization": org_title,
                    "num_resources": len(resources),
                    "formats": formats[:8],
                    "total_catalog_matches": total_count,
                },
                updated_at=modified,
                fetched_at=now,
            )
        )
    return records


# ----------------------------------------------------------------------
# Main Client
# ----------------------------------------------------------------------
class WorldDatabasesClient:
    """Read-only multi-database client with normalized schema, hashing, and JakeBrainState ingestion."""

    def __init__(
        self,
        timeout_sec: float = 12.0,
        user_agent: str = DEFAULT_USER_AGENT,
        http_get_fn: Optional[Callable[[str, Dict[str, str], float], Tuple[int, str, Dict[str, str]]]] = None,
    ) -> None:
        self.timeout_sec = float(timeout_sec)
        self.user_agent = str(user_agent or DEFAULT_USER_AGENT).strip()
        self._http_get_fn = http_get_fn
        self._sec_tickers_cache: Optional[Dict[str, Any]] = None

    def list_databases(self) -> List[Dict[str, Any]]:
        """Return metadata for all 7 supported global structured databases."""
        return [dict(item) for item in DATABASE_CATALOG]

    def _http_get(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        timeout_sec: Optional[float] = None,
    ) -> Tuple[int, str, Dict[str, str]]:
        """Perform a read-only HTTP GET request using urllib.request (or injected test transport)."""
        req_headers: Dict[str, str] = {
            "User-Agent": self.user_agent,
            "Accept": "application/json, text/csv, text/plain;q=0.9, */*;q=0.8",
        }
        if headers:
            req_headers.update(headers)
        timeout = float(timeout_sec if timeout_sec is not None else self.timeout_sec)

        if self._http_get_fn is not None:
            return self._http_get_fn(url, req_headers, timeout)

        req = urllib.request.Request(url, headers=req_headers, method="GET")
        ctx = ssl.create_default_context()
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            status = int(getattr(resp, "status", 200))
            raw_bytes = resp.read()
            body = raw_bytes.decode("utf-8", errors="replace")
            resp_headers = {k.lower(): v for k, v in resp.headers.items()} if resp.headers else {}
            return status, body, resp_headers

    def _http_get_json(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        timeout_sec: Optional[float] = None,
    ) -> Tuple[int, Any]:
        status, body, _ = self._http_get(url, headers=headers, timeout_sec=timeout_sec)
        return status, json.loads(body)

    # ------------------------------------------------------------------
    # Per-Database Query Implementations
    # ------------------------------------------------------------------
    def _query_wikidata(self, query: str, limit: int = 5, **kwargs: Any) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        lang = str(kwargs.get("language") or "en").strip()
        params = urllib.parse.urlencode(
            {
                "action": "wbsearchentities",
                "search": query or "Artificial intelligence",
                "language": lang,
                "format": "json",
                "limit": max(1, min(int(limit), 50)),
            }
        )
        url = f"https://www.wikidata.org/w/api.php?{params}"
        status, payload = self._http_get_json(url)
        records = parse_wikidata_payload(payload, limit=limit)
        return records, {"endpoint": url, "http_status": status}

    def _resolve_worldbank_indicator(self, query: str, explicit_indicator: Optional[str] = None) -> str:
        if explicit_indicator and explicit_indicator.strip():
            return explicit_indicator.strip()
        q = (query or "").strip()
        if re.fullmatch(r"[A-Z0-9]{2,6}(\.[A-Z0-9_]{1,12}){2,5}", q.upper()):
            return q.upper()
        low = q.lower()
        for keywords, ind_code, _ in WORLDBANK_KEYWORD_INDICATORS:
            if any(kw in low for kw in keywords):
                return ind_code
        return "NY.GDP.MKTP.CD"

    def _query_worldbank(self, query: str, limit: int = 5, **kwargs: Any) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        mode = str(kwargs.get("mode") or "series").strip().lower()
        country = str(kwargs.get("country") or "USA").strip().upper()
        explicit_ind = kwargs.get("indicator")

        if mode == "indicators":
            params = urllib.parse.urlencode({"format": "json", "per_page": max(20, int(limit) * 10)})
            url = f"https://api.worldbank.org/v2/indicator?{params}"
            status, payload = self._http_get_json(url)
            records = parse_worldbank_indicators_payload(payload, query=query, limit=limit)
            return records, {"endpoint": url, "http_status": status, "mode": "indicators"}

        indicator = self._resolve_worldbank_indicator(query, explicit_ind)
        params = urllib.parse.urlencode({"format": "json", "per_page": max(10, int(limit) * 3)})
        url = (
            f"https://api.worldbank.org/v2/country/{urllib.parse.quote(country)}"
            f"/indicator/{urllib.parse.quote(indicator)}?{params}"
        )
        status, payload = self._http_get_json(url)
        records = parse_worldbank_series_payload(payload, country=country, indicator=indicator, limit=limit)
        return records, {
            "endpoint": url,
            "http_status": status,
            "country": country,
            "indicator": indicator,
        }

    def _query_sec_edgar(self, query: str, limit: int = 5, **kwargs: Any) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        q_str = (query or "AI").strip()
        forms = kwargs.get("forms")
        params_dict: Dict[str, Any] = {"q": q_str}
        if forms:
            params_dict["forms"] = ",".join(forms) if isinstance(forms, (list, tuple)) else str(forms)
        efts_url = f"https://efts.sec.gov/LATEST/search-index?{urllib.parse.urlencode(params_dict)}"
        sec_headers = {"User-Agent": self.user_agent, "Accept": "application/json"}

        try:
            status, payload = self._http_get_json(efts_url, headers=sec_headers)
            records = parse_sec_edgar_efts_payload(payload, limit=limit)
            if records:
                return records, {"endpoint": efts_url, "http_status": status, "source": "efts_search_index"}
        except Exception as efts_exc:
            efts_err = str(efts_exc)
        else:
            efts_err = ""

        # Fallback or ticker lookup via SEC company_tickers.json
        tickers_url = "https://www.sec.gov/files/company_tickers.json"
        if self._sec_tickers_cache is None:
            status, payload = self._http_get_json(tickers_url, headers=sec_headers)
            if isinstance(payload, dict):
                self._sec_tickers_cache = payload
        else:
            status = 200
            payload = self._sec_tickers_cache

        records = parse_sec_company_tickers_payload(payload, query=q_str, limit=limit)
        meta: Dict[str, Any] = {"endpoint": tickers_url, "http_status": status, "source": "company_tickers"}
        if efts_err:
            meta["efts_fallback_reason"] = efts_err
        return records, meta

    def _query_github(self, query: str, limit: int = 5, **kwargs: Any) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        sort = str(kwargs.get("sort") or "stars").strip()
        order = str(kwargs.get("order") or "desc").strip()
        params = urllib.parse.urlencode(
            {
                "q": query or "agentic workflow",
                "sort": sort,
                "order": order,
                "per_page": max(1, min(int(limit), 50)),
            }
        )
        url = f"https://api.github.com/search/repositories?{params}"
        headers: Dict[str, str] = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        # Optional GITHUB_TOKEN support without ever logging or returning the secret
        token = os.environ.get("GITHUB_TOKEN", "").strip()
        if token:
            headers["Authorization"] = f"Bearer {token}"

        status, payload = self._http_get_json(url, headers=headers)
        records = parse_github_repos_payload(payload, limit=limit)
        return records, {"endpoint": url, "http_status": status, "authenticated": bool(token)}

    def _query_hackernews(self, query: str, limit: int = 5, **kwargs: Any) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        tags = str(kwargs.get("tags") or "story").strip()
        params = urllib.parse.urlencode(
            {
                "query": query or "AI",
                "tags": tags,
                "hitsPerPage": max(1, min(int(limit), 50)),
            }
        )
        url = f"https://hn.algolia.com/api/v1/search?{params}"
        status, payload = self._http_get_json(url)
        records = parse_hackernews_payload(payload, limit=limit)
        return records, {"endpoint": url, "http_status": status, "tags": tags}

    def _query_fred(self, query: str, limit: int = 5, **kwargs: Any) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        explicit_series = kwargs.get("series_id")
        series_id = resolve_fred_series_id(str(explicit_series or query or "GDP"))
        params = urllib.parse.urlencode({"id": series_id})
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?{params}"
        status, csv_text, _ = self._http_get(url)
        records = parse_fred_csv_payload(csv_text, series_id=series_id, limit=limit)
        return records, {"endpoint": url, "http_status": status, "series_id": series_id}

    def _query_datagov(self, query: str, limit: int = 5, **kwargs: Any) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        params = urllib.parse.urlencode(
            {
                "q": query or "climate",
                "rows": max(1, min(int(limit), 50)),
            }
        )
        url = f"https://catalog.data.gov/api/3/action/package_search?{params}"
        status, payload = self._http_get_json(url)
        records = parse_datagov_payload(payload, limit=limit)
        return records, {"endpoint": url, "http_status": status}

    # ------------------------------------------------------------------
    # Public Contract Methods
    # ------------------------------------------------------------------
    def query_database(self, database: str, query: str, limit: int = 5, **kwargs: Any) -> Dict[str, Any]:
        """Query a single supported world database with normalized records and error isolation."""
        db_key = str(database or "").strip().lower()
        started = time.monotonic()
        fetched_at = utc_now_iso()

        if db_key not in SUPPORTED_DATABASES:
            return {
                "ok": False,
                "database": db_key,
                "query": query,
                "count": 0,
                "records": [],
                "error": f"Unsupported database '{database}'. Supported: {', '.join(SUPPORTED_DATABASES)}",
                "latency_ms": round((time.monotonic() - started) * 1000.0, 2),
                "fetched_at": fetched_at,
            }

        dispatch: Dict[str, Callable[..., Tuple[List[Dict[str, Any]], Dict[str, Any]]]] = {
            "wikidata": self._query_wikidata,
            "worldbank": self._query_worldbank,
            "sec_edgar": self._query_sec_edgar,
            "github": self._query_github,
            "hackernews": self._query_hackernews,
            "fred": self._query_fred,
            "datagov": self._query_datagov,
        }

        try:
            records, meta = dispatch[db_key](query, limit=max(1, int(limit)), **kwargs)
            latency_ms = round((time.monotonic() - started) * 1000.0, 2)
            return {
                "ok": True,
                "database": db_key,
                "query": query,
                "count": len(records),
                "records": records,
                "meta": meta,
                "error": None,
                "latency_ms": latency_ms,
                "fetched_at": fetched_at,
            }
        except urllib.error.HTTPError as http_err:
            latency_ms = round((time.monotonic() - started) * 1000.0, 2)
            return {
                "ok": False,
                "database": db_key,
                "query": query,
                "count": 0,
                "records": [],
                "meta": {"http_status": int(getattr(http_err, "code", 500))},
                "error": f"HTTP {getattr(http_err, 'code', 'ERR')}: {getattr(http_err, 'reason', str(http_err))}",
                "latency_ms": latency_ms,
                "fetched_at": fetched_at,
            }
        except Exception as exc:
            latency_ms = round((time.monotonic() - started) * 1000.0, 2)
            return {
                "ok": False,
                "database": db_key,
                "query": query,
                "count": 0,
                "records": [],
                "meta": {},
                "error": f"{type(exc).__name__}: {exc}",
                "latency_ms": latency_ms,
                "fetched_at": fetched_at,
            }

    def federated_query(
        self,
        query: str,
        databases: Optional[List[str]] = None,
        limit_per_db: int = 3,
        max_workers: int = 6,
    ) -> Dict[str, Any]:
        """Run parallel read-only queries across multiple world databases with per-DB fault isolation."""
        started = time.monotonic()
        fetched_at = utc_now_iso()
        target_dbs = [str(d).strip().lower() for d in (databases if databases is not None else SUPPORTED_DATABASES)]
        if not target_dbs:
            target_dbs = list(SUPPORTED_DATABASES)

        by_database: Dict[str, Dict[str, Any]] = {}
        workers = max(1, min(int(max_workers), len(target_dbs)))

        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            future_to_db = {
                pool.submit(self.query_database, db_name, query, limit=max(1, int(limit_per_db))): db_name
                for db_name in target_dbs
            }
            for future in concurrent.futures.as_completed(future_to_db):
                db_name = future_to_db[future]
                try:
                    by_database[db_name] = future.result()
                except Exception as exc:
                    by_database[db_name] = {
                        "ok": False,
                        "database": db_name,
                        "query": query,
                        "count": 0,
                        "records": [],
                        "meta": {},
                        "error": f"{type(exc).__name__}: {exc}",
                        "latency_ms": 0.0,
                        "fetched_at": fetched_at,
                    }

        ordered_records: List[Dict[str, Any]] = []
        succeeded: List[str] = []
        failed: Dict[str, str] = {}

        for db_name in target_dbs:
            res = by_database.get(db_name, {})
            if res.get("ok"):
                succeeded.append(db_name)
                ordered_records.extend(res.get("records") or [])
            else:
                failed[db_name] = str(res.get("error") or "unknown error")

        total_latency_ms = round((time.monotonic() - started) * 1000.0, 2)
        batch_hash = sha256_hex(
            canonical_json(
                {
                    "query": query,
                    "databases": target_dbs,
                    "record_hashes": [r.get("content_sha256") for r in ordered_records],
                }
            )
        )
        return {
            "ok": len(succeeded) > 0,
            "query": query,
            "databases_requested": target_dbs,
            "databases_succeeded": succeeded,
            "databases_failed": failed,
            "total_records": len(ordered_records),
            "records": ordered_records,
            "by_database": {db: by_database[db] for db in target_dbs if db in by_database},
            "batch_sha256": batch_hash,
            "latency_ms": total_latency_ms,
            "fetched_at": fetched_at,
        }

    def ingest_into_state(
        self,
        query_result: Dict[str, Any],
        state: Any,
        max_items: int = 15,
    ) -> Dict[str, Any]:
        """Ingest normalized records from `query_database` or `federated_query` into `JakeBrainState`.

        - Upserts each normalized record into Tier 3 `semantic_entities` (`entity_type="world_db:<database>"`)
          with provenance hash and contradiction resolution.
        - Logs a consolidated Tier 2 `episodic_memory` entry and hash-chained `events.jsonl` receipt.
        """
        if not isinstance(query_result, dict):
            raise TypeError("query_result must be a dict returned by query_database() or federated_query()")

        raw_records = query_result.get("records")
        if not isinstance(raw_records, list):
            raw_records = []

        cap = max(1, int(max_items))
        selected = [r for r in raw_records if isinstance(r, dict)][:cap]

        ingested_entities: List[Dict[str, Any]] = []
        created_count = 0
        superseded_count = 0
        unchanged_count = 0
        databases_touched: List[str] = []

        for rec in selected:
            db_name = str(rec.get("database") or "world_db").strip().lower()
            if db_name not in databases_touched:
                databases_touched.append(db_name)
            rec_id = str(rec.get("id") or "").strip() or sha256_hex(canonical_json(rec))[:16]
            entity_type = f"world_db:{db_name}"
            entity_name = f"{db_name}:{rec_id}"
            attributes = {
                "database": db_name,
                "id": rec_id,
                "title": rec.get("title", ""),
                "summary": rec.get("summary", ""),
                "url": rec.get("url", ""),
                "metrics": rec.get("metrics", {}),
                "updated_at": rec.get("updated_at", ""),
                "content_sha256": rec.get("content_sha256", ""),
                "fetched_at": rec.get("fetched_at", ""),
            }
            source_uri = f"world_databases:{db_name}"
            upserted = state.upsert_entity(
                entity_type=entity_type,
                name=entity_name,
                attributes=attributes,
                source=source_uri,
                confidence=0.95,
            )
            action = upserted.get("action")
            if action == "created":
                created_count += 1
            elif action == "superseded":
                superseded_count += 1
            else:
                unchanged_count += 1
            ingested_entities.append(
                {
                    "entity_id": upserted.get("id"),
                    "entity_type": entity_type,
                    "name": entity_name,
                    "action": action,
                    "sha256": upserted.get("sha256"),
                }
            )

        query_text = str(query_result.get("query") or "").strip()
        summary = (
            f"Ingested {len(ingested_entities)} world database records for query '{query_text}' "
            f"across {len(databases_touched)} database(s): {', '.join(databases_touched) or 'none'}."
        )
        episode = state.record_episode(
            actor="Jake",
            category="world_databases.ingest",
            summary=summary,
            payload={
                "query": query_text,
                "ingested_count": len(ingested_entities),
                "created": created_count,
                "superseded": superseded_count,
                "unchanged": unchanged_count,
                "databases": databases_touched,
            },
            outcome_score=1.0 if ingested_entities else 0.0,
            tags=["world_databases", *databases_touched],
        )
        event = state.append_event(
            "world_databases.ingested",
            {
                "query": query_text,
                "ingested_count": len(ingested_entities),
                "databases": databases_touched,
                "episode_id": episode.get("id"),
            },
            actor="Jake",
        )

        return {
            "ok": True,
            "query": query_text,
            "ingested_count": len(ingested_entities),
            "created": created_count,
            "superseded": superseded_count,
            "unchanged": unchanged_count,
            "databases": databases_touched,
            "entities": ingested_entities,
            "episode_id": episode.get("id"),
            "event_sha256": event.get("sha256"),
        }


__all__ = [
    "SUPPORTED_DATABASES",
    "DEFAULT_USER_AGENT",
    "DATABASE_CATALOG",
    "FRED_SERIES_DIRECTORY",
    "WorldDatabasesClient",
    "normalize_record",
    "parse_wikidata_payload",
    "parse_worldbank_series_payload",
    "parse_worldbank_indicators_payload",
    "parse_sec_edgar_efts_payload",
    "parse_sec_company_tickers_payload",
    "parse_github_repos_payload",
    "parse_hackernews_payload",
    "parse_fred_csv_payload",
    "parse_datagov_payload",
    "resolve_fred_series_id",
]
