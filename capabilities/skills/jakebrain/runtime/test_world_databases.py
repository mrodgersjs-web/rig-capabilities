#!/usr/bin/env python3
"""Unit + Live Verification Suite for JakeBrain World Databases Connector (`world_databases.py`)."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, Tuple

RUNTIME_DIR = Path(__file__).resolve().parent
if str(RUNTIME_DIR) not in sys.path:
    sys.path.insert(0, str(RUNTIME_DIR))

from state_engine import JakeBrainState  # noqa: E402
from world_databases import (  # noqa: E402
    DEFAULT_USER_AGENT,
    SUPPORTED_DATABASES,
    WorldDatabasesClient,
    parse_datagov_payload,
    parse_fred_csv_payload,
    parse_github_repos_payload,
    parse_hackernews_payload,
    parse_sec_company_tickers_payload,
    parse_sec_edgar_efts_payload,
    parse_wikidata_payload,
    parse_worldbank_indicators_payload,
    parse_worldbank_series_payload,
    resolve_fred_series_id,
)

REQUIRED_RECORD_KEYS = {
    "database",
    "id",
    "title",
    "summary",
    "url",
    "metrics",
    "updated_at",
    "content_sha256",
    "fetched_at",
}

MOCK_WIKIDATA = {
    "searchinfo": {"search": "Artificial intelligence"},
    "search": [
        {
            "id": "Q11660",
            "title": "Q11660",
            "label": "artificial intelligence",
            "description": "intelligence demonstrated by machines",
            "concepturi": "http://www.wikidata.org/entity/Q11660",
            "aliases": ["AI", "machine intelligence"],
            "match": {"type": "label", "language": "en", "text": "artificial intelligence"},
        },
        {
            "id": "Q117246174",
            "title": "Q117246174",
            "label": "generative artificial intelligence",
            "description": "AI system capable of generating text, images, or other media",
            "concepturi": "http://www.wikidata.org/entity/Q117246174",
            "aliases": ["GenAI"],
            "match": {"type": "alias", "language": "en", "text": "GenAI"},
        },
    ],
}

MOCK_WORLDBANK_SERIES = [
    {"page": 1, "pages": 1, "per_page": 50, "total": 2, "lastupdated": "2026-10-24"},
    [
        {
            "indicator": {"id": "NY.GDP.MKTP.CD", "value": "GDP (current US$)"},
            "country": {"id": "US", "value": "United States"},
            "countryiso3code": "USA",
            "date": "2025",
            "value": 29184890000000.0,
            "unit": "USD",
            "obs_status": "",
            "decimal": 0,
        },
        {
            "indicator": {"id": "NY.GDP.MKTP.CD", "value": "GDP (current US$)"},
            "country": {"id": "US", "value": "United States"},
            "countryiso3code": "USA",
            "date": "2024",
            "value": 28750000000000.0,
            "unit": "USD",
            "obs_status": "",
            "decimal": 0,
        },
    ],
]

MOCK_WORLDBANK_INDICATORS = [
    {"page": 1, "pages": 1, "per_page": 50, "total": 2},
    [
        {
            "id": "FP.CPI.TOTL.ZG",
            "name": "Inflation, consumer prices (annual %)",
            "source": {"id": "2", "value": "World Development Indicators"},
            "sourceNote": "Inflation as measured by the consumer price index reflects the annual percentage change.",
        },
        {
            "id": "NY.GDP.MKTP.CD",
            "name": "GDP (current US$)",
            "source": {"id": "2", "value": "World Development Indicators"},
            "sourceNote": "GDP at purchaser's prices is the sum of gross value added by all resident producers.",
        },
    ],
]

MOCK_SEC_EFTS = {
    "hits": {
        "total": {"value": 42, "relation": "eq"},
        "hits": [
            {
                "_id": "0001045810-26-000012:nvda-20260125.htm",
                "_score": 9.81,
                "_source": {
                    "ciks": ["0001045810"],
                    "display_names": ["NVIDIA CORP  (NVDA)  (CIK 0001045810)"],
                    "form": "10-K",
                    "file_date": "2026-02-21",
                    "adsh": "0001045810-26-000012",
                    "file_description": "Annual report pursuant to Section 13 and 15(d)",
                },
            }
        ],
    }
}

MOCK_SEC_TICKERS = {
    "0": {"cik_str": 1045810, "ticker": "NVDA", "title": "NVIDIA CORP"},
    "1": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple Inc."},
    "2": {"cik_str": 789019, "ticker": "MSFT", "title": "MICROSOFT CORP"},
}

MOCK_GITHUB = {
    "total_count": 1280,
    "incomplete_results": False,
    "items": [
        {
            "id": 99112233,
            "name": "langgraph",
            "full_name": "langchain-ai/langgraph",
            "html_url": "https://github.com/langchain-ai/langgraph",
            "description": "Build resilient language agents as graphs.",
            "stargazers_count": 19500,
            "forks_count": 2900,
            "open_issues_count": 140,
            "language": "Python",
            "topics": ["agents", "langgraph", "state-machine"],
            "updated_at": "2026-11-20T18:30:00Z",
        }
    ],
}

MOCK_HACKERNEWS = {
    "hits": [
        {
            "objectID": "42100999",
            "title": "Show HN: Deterministic SQLite WAL Cognitive Architecture",
            "url": "https://example.com/sqlite-wal-brain",
            "author": "mrodgers",
            "points": 342,
            "num_comments": 118,
            "created_at": "2026-11-18T14:20:00Z",
            "story_text": "",
        }
    ],
    "nbHits": 512,
}

MOCK_FRED_CSV = """DATE,UNRATE
2026-07-01,4.1
2026-08-01,.
2026-09-01,4.0
2026-10-01,3.9
"""

MOCK_DATAGOV = {
    "help": "https://catalog.data.gov/api/3/action/help_show?name=package_search",
    "success": True,
    "result": {
        "count": 1054,
        "results": [
            {
                "id": "fed-energy-grid-2026",
                "name": "federal-energy-grid-reliability-2026",
                "title": "Federal Energy Grid Reliability Metrics 2026",
                "notes": "Quarterly substation load, generation reserve margins, and transmission telemetry.",
                "metadata_modified": "2026-11-01T09:15:00Z",
                "organization": {"name": "doe-gov", "title": "Department of Energy"},
                "resources": [
                    {"format": "CSV", "url": "https://data.gov/grid.csv"},
                    {"format": "JSON", "url": "https://data.gov/grid.json"},
                ],
            }
        ],
    },
}


class WorldDatabasesUnitTests(unittest.TestCase):
    def assertValidRecord(self, record: Dict[str, Any], expected_db: str) -> None:
        self.assertEqual(set(record.keys()), REQUIRED_RECORD_KEYS)
        self.assertEqual(record["database"], expected_db)
        self.assertTrue(isinstance(record["id"], str) and len(record["id"]) > 0)
        self.assertTrue(isinstance(record["title"], str) and len(record["title"]) > 0)
        self.assertTrue(isinstance(record["summary"], str) and len(record["summary"]) > 0)
        self.assertTrue(isinstance(record["url"], str) and record["url"].startswith("http"))
        self.assertTrue(isinstance(record["metrics"], dict))
        self.assertTrue(isinstance(record["content_sha256"], str) and len(record["content_sha256"]) == 64)
        self.assertTrue(isinstance(record["fetched_at"], str) and len(record["fetched_at"]) >= 10)

    def test_01_supported_databases_and_catalog(self) -> None:
        self.assertEqual(
            SUPPORTED_DATABASES,
            ("wikidata", "worldbank", "sec_edgar", "github", "hackernews", "fred", "datagov"),
        )
        client = WorldDatabasesClient()
        catalog = client.list_databases()
        self.assertEqual(len(catalog), 7)
        self.assertEqual(tuple(d["id"] for d in catalog), SUPPORTED_DATABASES)

    def test_02_wikidata_parser(self) -> None:
        records = parse_wikidata_payload(MOCK_WIKIDATA, limit=5)
        self.assertEqual(len(records), 2)
        self.assertValidRecord(records[0], "wikidata")
        self.assertEqual(records[0]["id"], "Q11660")
        self.assertIn("Q11660", records[0]["title"])
        self.assertEqual(records[0]["metrics"]["qid"], "Q11660")

    def test_03_worldbank_parsers(self) -> None:
        series_records = parse_worldbank_series_payload(
            MOCK_WORLDBANK_SERIES, country="USA", indicator="NY.GDP.MKTP.CD", limit=5
        )
        self.assertEqual(len(series_records), 2)
        self.assertValidRecord(series_records[0], "worldbank")
        self.assertEqual(series_records[0]["metrics"]["period"], "2025")
        self.assertEqual(series_records[0]["metrics"]["country_code"], "USA")

        ind_records = parse_worldbank_indicators_payload(MOCK_WORLDBANK_INDICATORS, query="inflation", limit=5)
        self.assertGreaterEqual(len(ind_records), 1)
        self.assertValidRecord(ind_records[0], "worldbank")
        self.assertEqual(ind_records[0]["id"], "FP.CPI.TOTL.ZG")

    def test_04_sec_edgar_parsers(self) -> None:
        efts_records = parse_sec_edgar_efts_payload(MOCK_SEC_EFTS, limit=5)
        self.assertEqual(len(efts_records), 1)
        self.assertValidRecord(efts_records[0], "sec_edgar")
        self.assertEqual(efts_records[0]["metrics"]["form"], "10-K")
        self.assertIn("1045810", efts_records[0]["url"])

        ticker_records = parse_sec_company_tickers_payload(MOCK_SEC_TICKERS, query="NVDA", limit=5)
        self.assertEqual(len(ticker_records), 1)
        self.assertValidRecord(ticker_records[0], "sec_edgar")
        self.assertEqual(ticker_records[0]["metrics"]["ticker"], "NVDA")
        self.assertEqual(ticker_records[0]["id"], "CIK0001045810")

    def test_05_github_parser(self) -> None:
        records = parse_github_repos_payload(MOCK_GITHUB, limit=5)
        self.assertEqual(len(records), 1)
        self.assertValidRecord(records[0], "github")
        self.assertEqual(records[0]["id"], "langchain-ai/langgraph")
        self.assertEqual(records[0]["metrics"]["stars"], 19500)

    def test_06_hackernews_parser(self) -> None:
        records = parse_hackernews_payload(MOCK_HACKERNEWS, limit=5)
        self.assertEqual(len(records), 1)
        self.assertValidRecord(records[0], "hackernews")
        self.assertEqual(records[0]["id"], "42100999")
        self.assertEqual(records[0]["metrics"]["points"], 342)

    def test_07_fred_parser_and_series_resolution(self) -> None:
        self.assertEqual(resolve_fred_series_id("unemployment rate"), "UNRATE")
        self.assertEqual(resolve_fred_series_id("inflation cpi"), "CPIAUCSL")
        self.assertEqual(resolve_fred_series_id("DGS10"), "DGS10")

        records = parse_fred_csv_payload(MOCK_FRED_CSV, series_id="UNRATE", limit=3)
        self.assertEqual(len(records), 3)
        self.assertValidRecord(records[0], "fred")
        self.assertEqual(records[0]["id"], "UNRATE:2026-10-01")
        self.assertAlmostEqual(records[0]["metrics"]["value"], 3.9)
        self.assertAlmostEqual(records[0]["metrics"]["previous_value"], 4.0)
        self.assertAlmostEqual(records[0]["metrics"]["change"], -0.1)

    def test_08_datagov_parser(self) -> None:
        records = parse_datagov_payload(MOCK_DATAGOV, limit=5)
        self.assertEqual(len(records), 1)
        self.assertValidRecord(records[0], "datagov")
        self.assertEqual(records[0]["id"], "fed-energy-grid-2026")
        self.assertIn("CSV", records[0]["metrics"]["formats"])

    def test_09_federated_query_and_error_isolation(self) -> None:
        observed_headers: Dict[str, Dict[str, str]] = {}

        def fake_http_get(url: str, headers: Dict[str, str], timeout: float) -> Tuple[int, str, Dict[str, str]]:
            observed_headers[url] = dict(headers)
            if "wikidata.org" in url:
                return 200, json.dumps(MOCK_WIKIDATA), {}
            if "api.worldbank.org" in url:
                return 200, json.dumps(MOCK_WORLDBANK_SERIES), {}
            if "efts.sec.gov" in url:
                return 200, json.dumps(MOCK_SEC_EFTS), {}
            if "api.github.com" in url:
                raise RuntimeError("Simulated GitHub rate limit")
            if "hn.algolia.com" in url:
                return 200, json.dumps(MOCK_HACKERNEWS), {}
            if "fred.stlouisfed.org" in url:
                return 200, MOCK_FRED_CSV, {}
            if "catalog.data.gov" in url:
                return 200, json.dumps(MOCK_DATAGOV), {}
            raise ValueError(f"Unexpected URL: {url}")

        client = WorldDatabasesClient(http_get_fn=fake_http_get)
        fed = client.federated_query("artificial intelligence", limit_per_db=2, max_workers=4)

        self.assertTrue(fed["ok"])
        self.assertEqual(len(fed["databases_requested"]), 7)
        self.assertIn("github", fed["databases_failed"])
        self.assertEqual(len(fed["databases_succeeded"]), 6)
        self.assertGreaterEqual(fed["total_records"], 6)
        self.assertEqual(len(fed["batch_sha256"]), 64)

        # Verify polite SEC EDGAR User-Agent header was sent
        sec_calls = [hdrs for u, hdrs in observed_headers.items() if "sec.gov" in u]
        self.assertTrue(sec_calls)
        self.assertEqual(sec_calls[0].get("User-Agent"), DEFAULT_USER_AGENT)

    def test_10_ingest_into_jakebrain_state(self) -> None:
        def fake_http_get(url: str, headers: Dict[str, str], timeout: float) -> Tuple[int, str, Dict[str, str]]:
            if "wikidata.org" in url:
                return 200, json.dumps(MOCK_WIKIDATA), {}
            if "hn.algolia.com" in url:
                return 200, json.dumps(MOCK_HACKERNEWS), {}
            if "fred.stlouisfed.org" in url:
                return 200, MOCK_FRED_CSV, {}
            return 200, json.dumps(MOCK_DATAGOV), {}

        client = WorldDatabasesClient(http_get_fn=fake_http_get)
        fed = client.federated_query(
            "AI macro",
            databases=["wikidata", "hackernews", "fred", "datagov"],
            limit_per_db=2,
        )
        with tempfile.TemporaryDirectory(prefix="jb_world_db_test_") as tmp_dir:
            with JakeBrainState(data_dir=tmp_dir) as state:
                receipt = client.ingest_into_state(fed, state, max_items=10)
                self.assertTrue(receipt["ok"])
                self.assertEqual(receipt["ingested_count"], len(fed["records"]))
                self.assertEqual(receipt["created"], len(fed["records"]))
                self.assertTrue(receipt["event_sha256"])

                # Re-ingesting identical payload should be idempotent ("unchanged")
                receipt_idem = client.ingest_into_state(fed, state, max_items=10)
                self.assertEqual(receipt_idem["unchanged"], len(fed["records"]))

                # Verify semantic search & event log integrity
                found = state.search_semantic("artificial intelligence", limit=10)
                self.assertGreaterEqual(len(found), 1)
                ev_verify = state.verify_event_log()
                self.assertTrue(ev_verify["ok"])

    def test_11_live_smoke_connectivity(self) -> None:
        """Query live external world databases and verify at least 3 succeed with real records."""
        client = WorldDatabasesClient(timeout_sec=10.0)
        live_targets = [
            ("wikidata", "Artificial intelligence", {}),
            ("hackernews", "SQLite", {}),
            ("worldbank", "GDP", {"country": "USA", "indicator": "NY.GDP.MKTP.CD"}),
            ("fred", "UNRATE", {}),
            ("datagov", "energy", {}),
        ]
        live_successes = []
        live_details = []
        for db_name, q_str, extra in live_targets:
            res = client.query_database(db_name, q_str, limit=2, **extra)
            live_details.append((db_name, res.get("ok"), res.get("count"), res.get("error")))
            if res.get("ok") and res.get("count", 0) > 0:
                live_successes.append(db_name)
                for rec in res["records"]:
                    self.assertValidRecord(rec, db_name)

        self.assertGreaterEqual(
            len(live_successes),
            3,
            f"Expected >= 3 live databases to succeed, got {live_successes} ({live_details})",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
