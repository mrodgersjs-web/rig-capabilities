#!/usr/bin/env python3
"""Tests for JakeBrain content_scraper (local HTTP server + temp SQLite state + 1 live smoke)."""
from __future__ import annotations

import http.server
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

RUNTIME_DIR = Path(__file__).resolve().parent
if str(RUNTIME_DIR) not in sys.path:
    sys.path.insert(0, str(RUNTIME_DIR))

from content_scraper import ContentScraper, scrape  # noqa: E402
from state_engine import JakeBrainState  # noqa: E402

ARTICLE = """<html><head><title>Test Article</title>
<meta name="description" content="A test description">
<meta name="author" content="Jake Tester">
<link rel="canonical" href="/article">
<script>var x = 1;</script><style>body{}</style></head>
<body><nav>NAVJUNK</nav>
<h1>Main Heading</h1><p>First paragraph with a <a href="/other">relative link</a>.</p>
<h2>Sub</h2><ul><li>Alpha</li><li>Beta</li></ul><ol><li>One</li><li>Two</li></ol>
<pre><code>print("hi")</code></pre><footer>FOOTJUNK</footer></body></html>"""

RSS = """<?xml version="1.0"?><rss version="2.0"><channel><title>Feed T</title>
<link>http://x/</link><description>D</description>
<item><title>Item 1</title><link>http://x/1</link><pubDate>Mon, 01 Jan 2026</pubDate><description>Hello &lt;b&gt;bold&lt;/b&gt;</description></item>
<item><title>Item 2</title><link>http://x/2</link></item></channel></rss>"""

ATOM = """<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"><title>Atom T</title>
<link href="http://a/"/><entry><title>E1</title><id>urn:1</id><link href="http://a/1"/>
<updated>2026-01-01T00:00:00Z</updated><author><name>Ann</name></author><summary>S1</summary></entry></feed>"""

SITEMAP = """<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<url><loc>http://s/a</loc><lastmod>2026-01-01</lastmod></url><url><loc>http://s/b</loc></url></urlset>"""

ROBOTS = "User-agent: *\nDisallow: /private\n"


class _Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):  # silence
        pass

    def do_GET(self):  # noqa: N802
        routes = {
            "/robots.txt": (200, "text/plain", ROBOTS),
            "/article": (200, "text/html; charset=utf-8", ARTICLE),
            "/feed.xml": (200, "application/rss+xml", RSS),
            "/atom": (200, "application/atom+xml", ATOM),
            "/sitemap.xml": (200, "application/xml", SITEMAP),
            "/private/secret": (200, "text/html", "<p>nope</p>"),
            "/doc.txt": (200, "text/plain", "plain text document body here"),
            "/forbidden": (403, "text/html", "<p>denied</p>"),
        }
        code, ctype, body = routes.get(self.path, (404, "text/html", "<p>missing</p>"))
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class ScraperTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        # disable external CLIs for deterministic escalation tests
        cls.s = ContentScraper(timeout=5, firecrawl_bin="/nonexistent/fc", decodo_bin="/nonexistent/dc",
                               ytdlp_bin="/nonexistent/yt")

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def test_html_to_markdown(self):
        r = self.s.extract_html_to_markdown(ARTICLE, base_url="http://h/")
        md = r["markdown"]
        self.assertEqual(r["title"], "Test Article")
        self.assertIn("# Main Heading", md)
        self.assertIn("## Sub", md)
        self.assertIn("- Alpha", md)
        self.assertIn("2. Two", md)
        self.assertIn("```", md)
        self.assertIn("[relative link](http://h/other)", md)
        for junk in ("NAVJUNK", "FOOTJUNK", "var x", "body{}"):
            self.assertNotIn(junk, md)
        self.assertEqual(r["metadata"]["author"], "Jake Tester")
        self.assertEqual(r["metadata"]["description"], "A test description")
        self.assertEqual(r["canonical_url"], "http://h/article")

    def test_scrape_url_provenance(self):
        r = self.s.scrape_url(self.base + "/article")
        self.assertIsNone(r["error"])
        for k in ("url", "canonical_url", "fetched_at", "backend_used", "http_status", "content_sha256", "title",
                  "markdown", "text_excerpt", "word_count", "links", "metadata", "robots_allowed", "error"):
            self.assertIn(k, r)
        self.assertEqual(r["http_status"], 200)
        self.assertEqual(len(r["content_sha256"]), 64)
        self.assertTrue(r["fetched_at"].endswith("Z"))

    def test_rss_and_atom(self):
        f = self.s.parse_feed(self.base + "/feed.xml")
        self.assertTrue(f["ok"])
        self.assertEqual(f["feed_type"], "rss")
        self.assertEqual(len(f["items"]), 2)
        self.assertIn("**bold**", f["items"][0]["summary"])
        a = self.s.parse_feed(ATOM)
        self.assertEqual(a["feed_type"], "atom")
        self.assertEqual(a["items"][0]["author"], "Ann")
        self.assertEqual(a["items"][0]["url"], "http://a/1")
        auto = self.s.scrape_url(self.base + "/atom")
        self.assertEqual(auto["metadata"].get("feed_type"), "atom")
        rss_rec = self.s.scrape_url(self.base + "/feed.xml", backend="rss")
        self.assertEqual(rss_rec["backend_used"], "rss")

    def test_sitemap_and_text(self):
        sm = self.s.scrape_url(self.base + "/sitemap.xml")
        self.assertEqual(sm["metadata"]["url_count"], 2)
        t = self.s.scrape_url(self.base + "/doc.txt")
        self.assertIn("plain text document", t["markdown"])

    def test_robots(self):
        r = self.s.scrape_url(self.base + "/private/secret")
        self.assertFalse(r["robots_allowed"])
        self.assertIn("robots", r["error"])
        r2 = self.s.scrape_url(self.base + "/private/secret", respect_robots=False)
        self.assertIsNone(r2["error"])

    def test_403_escalation_records_attempts(self):
        r = self.s.scrape_url(self.base + "/forbidden")
        self.assertEqual(r["http_status"], 403)
        self.assertIn("escalation_attempts", r["metadata"])

    def test_invalid_inputs(self):
        self.assertIn("Invalid backend", self.s.scrape_url(self.base, backend="bogus")["error"])
        self.assertIn("Unsupported", self.s.scrape_url("ftp://x")["error"])

    def test_batch(self):
        b = self.s.scrape_batch([self.base + "/article", self.base + "/feed.xml", self.base + "/missing"], max_workers=3)
        self.assertEqual(b["total"], 3)
        self.assertEqual(b["succeeded"], 2)
        self.assertEqual(b["failed"], 1)
        self.assertEqual(b["items"][0]["title"], "Test Article")

    def test_max_chars(self):
        r = self.s.scrape_url(self.base + "/article", max_chars=20)
        self.assertLessEqual(len(r["markdown"]), 20)

    def test_probe(self):
        p = ContentScraper().probe_backends()["backends"]
        self.assertTrue(p["stdlib"]["available"])
        for k in ("firecrawl", "decodo", "ytdlp"):
            self.assertIn("available", p[k])
        blob = str(p)
        for ek in ("FIRECRAWL_API_KEY", "DECODO_AUTH_TOKEN"):
            v = os.environ.get(ek)
            if v:
                self.assertNotIn(v, blob)

    def test_ingest_dedup(self):
        with tempfile.TemporaryDirectory() as d:
            st = JakeBrainState(data_dir=d)
            try:
                rec = self.s.scrape_url(self.base + "/article")
                r1 = self.s.ingest_into_state(rec, st, tags=["test"])
                self.assertTrue(r1["ok"])
                self.assertFalse(r1["deduplicated"])
                self.assertIsNotNone(r1["episode_id"])
                r2 = self.s.ingest_into_state(rec, st)
                self.assertTrue(r2["deduplicated"])
                self.assertEqual(r2["entity_id"], r1["entity_id"])
                n = st.connect().execute("SELECT COUNT(*) FROM episodic_memory").fetchone()[0]
                self.assertEqual(n, 1)
                bad = self.s.ingest_into_state({"error": "x"}, st)
                self.assertFalse(bad["ok"])
            finally:
                st.close()


class LiveSmoke(unittest.TestCase):
    def test_example_com(self):
        r = scrape("https://example.com", backend="stdlib")
        self.assertIsNone(r["error"], r["error"])
        self.assertEqual(r["http_status"], 200)
        self.assertIn("Example Domain", r["title"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
