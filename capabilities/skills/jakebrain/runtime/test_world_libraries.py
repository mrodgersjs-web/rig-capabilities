"""Contract, parser, failure isolation, and real HTTP smoke tests."""

from datetime import datetime
from hashlib import sha256
from http.client import IncompleteRead
from io import BytesIO
import json
import os
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit

from state_engine import JakeBrainState
from world_libraries import SUPPORTED_LIBRARIES, USER_AGENT, WorldLibrariesClient, _item


_FIELDS = set("source id title authors year summary url doi citation_count open_access_url tags "
              "content_sha256 fetched_at".split())
_ATOM = b'''<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
  <entry><id>https://arxiv.org/abs/2401.00001</id><title>Quantum   paper</title>
    <summary>A quantum study</summary><published>2024-01-01T00:00:00Z</published>
    <author><name>Example Author</name></author><category term="quant-ph"/>
    <arxiv:doi>10.1000/Arxiv</arxiv:doi>
    <link href="https://arxiv.org/pdf/2401.00001" type="application/pdf"/>
  </entry>
</feed>'''


class WorldLibrariesTests(unittest.TestCase):
    def setUp(self):
        self.client = WorldLibrariesClient(timeout=2)

    def assert_record(self, item, source, **expected):
        self.assertEqual(set(item), _FIELDS)
        self.assertEqual(item["source"], source)
        self.assertIsNotNone(datetime.fromisoformat(item["fetched_at"]).tzinfo)
        content = {key: item[key] for key in _FIELDS - {"content_sha256", "fetched_at"}}
        packed = json.dumps(content, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        self.assertEqual(item["content_sha256"], sha256(packed.encode()).hexdigest())
        for key, value in expected.items():
            self.assertEqual(item[key], value, key)

    def run_source(self, source, payloads, query="quantum science", limit=2):
        def response(request, *, timeout):
            self.assertEqual(request.get_header("User-agent"), USER_AGENT)
            self.assertEqual(timeout, self.client.timeout)
            parts = urlsplit(request.full_url)
            self.assertEqual(parts.scheme, "https")
            key = parts.netloc + parts.path
            raw = payloads[key]
            if isinstance(raw, Exception):
                raise raw
            return BytesIO(raw if isinstance(raw, bytes) else json.dumps(raw).encode())

        with patch("world_libraries.urlopen", side_effect=response) as calls:
            result = self.client.search_source(source, query, limit)
        self.assertTrue(result["ok"], result)
        self.assertIsNone(result["error"])
        return result["items"], [c.args[0].full_url for c in calls.call_args_list]

    def test_source_inventory(self):
        sources = self.client.list_sources()
        self.assertEqual(tuple(row["source"] for row in sources), SUPPORTED_LIBRARIES)
        self.assertTrue(all(not row["requires_api_key"] for row in sources))

    def test_openlibrary(self):
        row = {"key": "/works/OL99W", "title": "Collected &amp; Explained", "author_name": ["Katherine Johnson"],
               "first_publish_year": 1972, "subject": ["Algebra"], "ia": ["openbook"], "ebook_access": "public"}
        items, urls = self.run_source("openlibrary", {"openlibrary.org/search.json": {"docs": [row, row]}}, limit=1)
        self.assertEqual(len(items), 1)
        self.assert_record(items[0], "openlibrary", title="Collected & Explained", year=1972,
                           url="https://openlibrary.org/works/OL99W", authors=["Katherine Johnson"],
                           open_access_url="https://archive.org/details/openbook", tags=["Algebra"])
        self.assertEqual(parse_qs(urlsplit(urls[0]).query)["limit"], ["1"])

    def test_gutenberg(self):
        row = {"id": 123, "title": "Public domain", "authors": [{"name": "Example, A", "birth_year": 1820}],
               "copyright": False, "summaries": ["Open book"], "subjects": ["Science"],
               "formats": {"text/plain; charset=utf-8": "https://www.gutenberg.org/ebooks/123.txt"}}
        items, _ = self.run_source("gutenberg", {"gutendex.com/books/": {"results": [row]}})
        self.assert_record(items[0], "gutenberg", id="123", summary="Open book", year=None,
                           open_access_url="https://www.gutenberg.org/ebooks/123.txt")

    def test_arxiv(self):
        items, urls = self.run_source("arxiv", {"export.arxiv.org/api/query": _ATOM})
        self.assert_record(items[0], "arxiv", title="Quantum paper", year=2024, tags=["quant-ph"],
                           doi="10.1000/arxiv", open_access_url="https://arxiv.org/pdf/2401.00001")
        self.assertEqual(parse_qs(urlsplit(urls[0]).query)["search_query"], ['all:"quantum science"'])

    def test_openalex(self):
        row = {"id": "https://openalex.org/W1", "display_name": "Quantum science", "publication_year": 1999,
               "doi": "https://doi.org/10.1000/Example", "cited_by_count": 90,
               "abstract_inverted_index": {"quanta": [2], "Research": [0], "on": [1]},
               "authorships": [{"author": {"display_name": "Marie Curie"}}],
               "best_oa_location": {"pdf_url": "https://example.org/file.pdf"},
               "topics": [{"display_name": "Quantum"}]}
        items, _ = self.run_source("openalex", {"api.openalex.org/works": {"results": [row]}})
        self.assert_record(items[0], "openalex", year=1999, citation_count=90, doi="10.1000/example",
                           summary="Research on quanta", authors=["Marie Curie"], tags=["Quantum"],
                           open_access_url="https://example.org/file.pdf")

    def test_semanticscholar(self):
        row = {"paperId": "s2", "title": "Quantum", "abstract": "An abstract", "citationCount": 42,
               "externalIds": {"DOI": "DOI:10.1000/S2"}, "openAccessPdf": None, "year": 2024,
               "authors": [{"name": "Author"}], "url": "https://www.semanticscholar.org/paper/s2",
               "fieldsOfStudy": ["Physics"]}
        items, _ = self.run_source("semanticscholar", {"api.semanticscholar.org/graph/v1/paper/search": {"data": [row]}})
        self.assert_record(items[0], "semanticscholar", citation_count=42, doi="10.1000/s2",
                           tags=["Physics"], year=2024, open_access_url=None)

    def test_pubmed(self):
        prefix = "eutils.ncbi.nlm.nih.gov/entrez/eutils/"
        row = {"title": "Research report", "pubdate": "2000 Mar", "authors": [{"name": "Sample A"}],
               "articleids": [{"idtype": "doi", "value": "10.1000/PubMed"}, {"idtype": "pmc", "value": "PMC42"}],
               "pubtype": ["Journal Article"]}
        items, urls = self.run_source("pubmed", {prefix + "esearch.fcgi": {"esearchresult": {"idlist": ["42"]}},
                                                 prefix + "esummary.fcgi": {"result": {"uids": ["42"], "42": row}}})
        self.assert_record(items[0], "pubmed", id="42", year=2000, doi="10.1000/pubmed",
                           url="https://pubmed.ncbi.nlm.nih.gov/42/",
                           open_access_url="https://pmc.ncbi.nlm.nih.gov/articles/PMC42/")
        self.assertEqual(parse_qs(urlsplit(urls[1]).query)["id"], ["42"])
        empty, urls = self.run_source("pubmed", {prefix + "esearch.fcgi": {"esearchresult": {"idlist": []}}})
        self.assertEqual((empty, len(urls)), ([], 1))

    def test_crossref(self):
        row = {"DOI": "10.1000/Cross", "title": ["Quantum mechanics"], "published": {"date-parts": [[2020, 4]]},
               "author": [{"given": "Ada", "family": "Lovelace"}, {"name": "Project Group"}],
               "is-referenced-by-count": 19, "abstract": "<jats:p>Study of &amp; advances.</jats:p>"}
        items, _ = self.run_source("crossref", {"api.crossref.org/works": {"message": {"items": [row]}}})
        self.assert_record(items[0], "crossref", url="https://doi.org/10.1000/cross", year=2020,
                           summary="Study of & advances.", citation_count=19, authors=["Ada Lovelace", "Project Group"])

    def test_wikipedia(self):
        search = {"query": {"search": [{"pageid": 80, "title": "Quantum physics", "snippet": "<b>Fallback</b>"}]}}
        rest_path = "en.wikipedia.org/api/rest_v1/page/summary/Quantum_physics"
        summary = {"extract": "Enriched summary", "description": "Field of science",
                   "content_urls": {"desktop": {"page": "https://en.wikipedia.org/wiki/Quantum_physics"}}}
        items, urls = self.run_source("wikipedia", {"en.wikipedia.org/w/api.php": search, rest_path: summary})
        self.assertEqual(len(urls), 2)
        self.assert_record(items[0], "wikipedia", id="80", tags=["Field of science"], summary="Enriched summary",
                           url="https://en.wikipedia.org/wiki/Quantum_physics")
        items, _ = self.run_source("wikipedia", {"en.wikipedia.org/w/api.php": search, rest_path: TimeoutError("late")})
        self.assert_record(items[0], "wikipedia", summary="Fallback", url="https://en.wikipedia.org/?curid=80")

    def test_failure_isolation(self):
        errors = {"openlibrary.org": TimeoutError("timeout"), "gutendex.com": URLError("unreachable"),
                  "api.openalex.org": IncompleteRead(b"partial"),
                  "export.arxiv.org": b"not Atom", "api.semanticscholar.org":
                  HTTPError("https://api.semanticscholar.org", 429, "rate limited", {"Retry-After": "10"}, None)}

        def request(req, **_):
            failure = errors.get(urlsplit(req.full_url).hostname)
            if isinstance(failure, Exception):
                raise failure
            return BytesIO(failure or b'{"message": {"items": []}}')

        sources = ["openlibrary", "gutenberg", "arxiv", "semanticscholar", "openalex", "crossref", "unknown"]
        with patch("world_libraries.urlopen", side_effect=request):
            result = self.client.federated_search("quantum", sources=sources)
        self.assertTrue(result["ok"])
        self.assertEqual(result["total_results"], 0)
        self.assertEqual(result["per_source"]["crossref"]["ok"], True)
        for source in sources[:-2] + ["unknown"]:
            self.assertFalse(result["per_source"][source]["ok"])
            self.assertTrue(result["per_source"][source]["error"])
            self.assertEqual(result["per_source"][source]["items"], [])
        self.assertIn("HTTP 429 (Retry-After: 10)", result["per_source"]["semanticscholar"]["error"])
        self.assertFalse(self.client.federated_search("ignored", sources=[])["ok"])

    def test_federated_dedup_ranking_and_parallelism(self):
        a, b, c = "crossref", "openalex", "arxiv"
        records = {
            a: [_item(a, "1", "Quantum mechanics", doi="10.1000/q", citation_count=100),
                _item(a, "2", "Chemistry", citation_count=1000),
                _item(a, "7", "Translated title")],
            b: [_item(b, "3", "Translated title", doi="https://doi.org/10.1000/Q"),
                _item(b, "4", "Quantum mechanics", doi="10.1000/other")],
            c: [_item(c, "5", "Quantum  Mechanics!"), _item(c, "6", "Other title")],
        }
        barrier = Barrier(3, timeout=3)

        def search(source, query, limit):
            barrier.wait()
            return {"source": source, "ok": True, "error": None, "items": records[source]}

        with patch.object(self.client, "search_source", side_effect=search):
            result = self.client.federated_search("quantum mechanics", [a, b, c, a], max_workers=3)
        self.assertEqual(result["sources_queried"], [a, b, c])
        self.assertEqual(result["total_results"], 4)
        self.assertEqual([item["id"] for item in result["items"]], ["1", "4", "2", "6"])

    def test_ingest_into_temporary_jakebrain_state(self):
        record = _item("crossref", "10.1000/state", "Testing persistence", doi="10.1000/state")
        other = _item("arxiv", "test", "Excluded by max_items")
        result = {"ok": True, "query": "persistence", "items": [record, other],
                  "sources_queried": ["crossref", "arxiv"]}
        with TemporaryDirectory() as tmp, JakeBrainState(data_dir=tmp) as state:
            first = self.client.ingest_into_state(result, state, max_items=1)
            repeat = {**result, "items": [{**record, "fetched_at": "2026-11-26T13:00:00+00:00"}, other]}
            second = self.client.ingest_into_state(repeat, state, max_items=1)
            self.assertEqual(first["ingested"], 1)
            self.assertEqual(first["entity_ids"], second["entity_ids"])
            self.assertEqual(len(state.get_entity_history("library_record", "doi:10.1000/state")), 1)
            entities = state.search_semantic("persistence")
            self.assertEqual(entities[0]["attributes"]["content_sha256"], record["content_sha256"])
            episodes = {e["id"]: e for e in state.search_episodes("persistence")}
            evidence = episodes[first["episode_id"]]["payload"]["evidence"][0]
            self.assertEqual(evidence["fetched_at"], record["fetched_at"])
            self.assertEqual(episodes[second["episode_id"]]["payload"]["evidence"][0]["fetched_at"],
                             repeat["items"][0]["fetched_at"])
            self.assertEqual(self.client.ingest_into_state({"ok": False}, state)["ingested"], 0)

    @unittest.skipIf(os.environ.get("WORLD_LIBRARIES_SKIP_LIVE") == "1", "live APIs explicitly disabled")
    def test_live_official_api_smoke(self):
        client = WorldLibrariesClient(timeout=10)
        sources = ["wikipedia", "openalex", "arxiv", "crossref", "pubmed", "openlibrary"]
        result = client.federated_search("quantum mechanics", sources, limit_per_source=1)
        counts = {name: len(row["items"]) if row["ok"] else row["error"]
                  for name, row in result["per_source"].items()}
        print(f"\nLive API results: {counts}", flush=True)
        self.assertGreaterEqual(sum(type(n) is int and n > 0 for n in counts.values()), 3, counts)
        for source, status in result["per_source"].items():
            for item in status["items"]:
                self.assert_record(item, source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
