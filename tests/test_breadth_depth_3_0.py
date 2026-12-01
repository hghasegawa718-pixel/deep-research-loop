#!/usr/bin/env python3
"""Offline pytest suite for deep-research-loop 3.0.0 Information Acquisition Breadth & Depth."""

from __future__ import annotations

import csv
import gzip
import json
from pathlib import Path
import sys
from typing import Any
from urllib.error import HTTPError
import pytest

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import research_deep_crawl as crawl_mod
import research_deep_doc as doc_mod
import research_global_breadth as breadth_mod


class _FakeResponse:
    def __init__(self, body: bytes, *, status: int = 200, url: str = "", content_type: str = "") -> None:
        self._body = body
        self.status = status
        self._url = url
        self.headers = {"Content-Type": content_type}

    def read(self) -> bytes:
        return self._body

    def getcode(self) -> int:
        return self.status

    def geturl(self) -> str:
        return self._url

    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None


class _FakeOpener:
    def __init__(self, routes: list[tuple[str, bytes, str]]) -> None:
        # routes: list of (substring_match, response_bytes, content_type)
        self.routes = routes
        self.requested_urls: list[str] = []

    def open(self, req, timeout: int = 30) -> _FakeResponse:
        url = req.full_url if hasattr(req, "full_url") else str(req)
        self.requested_urls.append(url)
        for needle, body, ct in self.routes:
            if needle in url:
                return _FakeResponse(body, status=200, url=url, content_type=ct)
        raise HTTPError(url, 404, "Not Found", hdrs=None, fp=None)


# ---------------------------------------------------------------------------
# 1. research_global_breadth.py tests
# ---------------------------------------------------------------------------
def test_gdelt_artlist_and_timelinevol(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys) -> None:
    artlist_payload = {
        "articles": [
            {
                "title": "EU AI Act Enforcement Update",
                "url": "https://example.eu/ai-act",
                "domain": "example.eu",
                "language": "English",
                "sourcecountry": "Belgium",
                "seendate": "20260501T120000Z",
            },
            {
                "title": "日本AI規制の最新動向",
                "url": "https://example.jp/ai-reg",
                "domain": "example.jp",
                "language": "Japanese",
                "sourcecountry": "Japan",
                "seendate": "20260502T090000Z",
            },
        ]
    }
    timeline_payload = {
        "timeline": [
            {
                "series": "Volume Intensity",
                "data": [
                    {"date": "20260501T000000Z", "value": 0.42},
                    {"date": "20260502T000000Z", "value": 1.85},
                ],
            }
        ]
    }
    opener = _FakeOpener(
        [
            ("mode=artlist", json.dumps(artlist_payload).encode("utf-8"), "application/json"),
            ("mode=timelinevol", json.dumps(timeline_payload).encode("utf-8"), "application/json"),
        ]
    )
    monkeypatch.setattr(breadth_mod, "build_http_opener", lambda proxy=None: opener)

    out1 = tmp_path / "gdelt_art"
    rc1 = breadth_mod.main(["gdelt", "--query", "AI regulation", "--output-dir", str(out1), "--mode", "artlist"])
    assert rc1 == 0
    s1 = json.loads(capsys.readouterr().out.strip())
    assert s1["ok"] is True
    assert s1["article_count"] == 2
    assert s1["language_count"] == 2
    assert (out1 / "raw" / "gdelt_artlist.json").exists()
    assert (out1 / "receipts.json").exists()

    out2 = tmp_path / "gdelt_tl"
    rc2 = breadth_mod.main(["gdelt", "--query", "AI regulation", "--output-dir", str(out2), "--mode", "timelinevol"])
    assert rc2 == 0
    s2 = json.loads(capsys.readouterr().out.strip())
    assert s2["ok"] is True
    assert s2["point_count"] == 2
    assert s2["peak"]["value"] == 1.85


def test_arxiv_atom_parsing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys) -> None:
    arxiv_xml = b"""<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom"
          xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/"
          xmlns:arxiv="http://arxiv.org/schemas/atom">
      <opensearch:totalResults>42</opensearch:totalResults>
      <entry>
        <id>http://arxiv.org/abs/2601.12345v1</id>
        <updated>2026-01-20T18:00:00Z</updated>
        <published>2026-01-19T10:00:00Z</published>
        <title>Deep Research Agents: A Survey</title>
        <summary>We survey autonomous multi-step deep research agents.</summary>
        <author><name>Alice Chen</name></author>
        <author><name>Bob Kumar</name></author>
        <arxiv:doi>10.48550/arXiv.2601.12345</arxiv:doi>
        <link title="pdf" href="http://arxiv.org/pdf/2601.12345v1" rel="related" type="application/pdf"/>
        <arxiv:primary_category term="cs.AI"/>
        <category term="cs.AI"/>
        <category term="cs.CL"/>
      </entry>
    </feed>"""
    opener = _FakeOpener([("export.arxiv.org/api/query", arxiv_xml, "application/atom+xml")])
    monkeypatch.setattr(breadth_mod, "build_http_opener", lambda proxy=None: opener)

    out = tmp_path / "arxiv"
    rc = breadth_mod.main(["arxiv", "--query", "deep research agent", "--output-dir", str(out), "--max-results", "5"])
    assert rc == 0
    summary = json.loads(capsys.readouterr().out.strip())
    assert summary["ok"] is True
    assert summary["total_results"] == 42
    assert summary["returned_count"] == 1

    data = json.loads((out / "arxiv.json").read_text(encoding="utf-8"))
    paper = data["papers"][0]
    assert paper["arxiv_id"] == "2601.12345v1"
    assert paper["primary_category"] == "cs.AI"
    assert paper["authors"] == ["Alice Chen", "Bob Kumar"]
    assert paper["doi"] == "10.48550/arXiv.2601.12345"
    assert "pdf/2601.12345v1" in paper["pdf_url"]


def test_pubmed_esearch_and_esummary(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys) -> None:
    esearch_json = {"esearchresult": {"count": "120", "idlist": ["39000001", "39000002"]}}
    esummary_json = {
        "result": {
            "uids": ["39000001", "39000002"],
            "39000001": {
                "title": "CRISPR base editing in vivo.",
                "fulljournalname": "Nature Biotechnology",
                "pubdate": "2025 Nov",
                "authors": [{"name": "Liu DR"}],
                "articleids": [{"idtype": "doi", "value": "10.1038/s41587-025-00001-x"}],
            },
            "39000002": {
                "title": "Clinical prime editing trial.",
                "source": "NEJM",
                "pubdate": "2026 Jan",
                "authors": [{"name": "Smith J"}, {"name": "Wang L"}],
                "articleids": [],
                "elocationid": "doi: 10.1056/NEJMoa2600002.",
            },
        }
    }
    opener = _FakeOpener(
        [
            ("esearch.fcgi", json.dumps(esearch_json).encode("utf-8"), "application/json"),
            ("esummary.fcgi", json.dumps(esummary_json).encode("utf-8"), "application/json"),
        ]
    )
    monkeypatch.setattr(breadth_mod, "build_http_opener", lambda proxy=None: opener)
    monkeypatch.setattr(breadth_mod.time, "sleep", lambda _: None)

    out = tmp_path / "pubmed"
    rc = breadth_mod.main(["pubmed", "--query", "CRISPR base editing", "--output-dir", str(out), "--max-results", "2"])
    assert rc == 0
    summary = json.loads(capsys.readouterr().out.strip())
    assert summary["ok"] is True
    assert summary["total_count"] == 120
    assert summary["returned_count"] == 2
    data = json.loads((out / "pubmed.json").read_text(encoding="utf-8"))
    assert data["articles"][0]["doi"] == "10.1038/s41587-025-00001-x"
    assert data["articles"][1]["doi"] == "10.1056/NEJMoa2600002"
    assert data["articles"][0]["pubmed_url"] == "https://pubmed.ncbi.nlm.nih.gov/39000001/"


def test_hn_algolia(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys) -> None:
    hn_payload = {
        "nbHits": 15,
        "hits": [
            {
                "objectID": "41234567",
                "title": "Building a Deep Research Pipeline",
                "url": "https://blog.example.com/deep-research",
                "author": "pg_fan",
                "points": 312,
                "num_comments": 88,
                "created_at": "2026-03-10T15:00:00Z",
            }
        ],
    }
    opener = _FakeOpener([("hn.algolia.com/api/v1/search", json.dumps(hn_payload).encode("utf-8"), "application/json")])
    monkeypatch.setattr(breadth_mod, "build_http_opener", lambda proxy=None: opener)

    out = tmp_path / "hn"
    rc = breadth_mod.main(["hn", "--query", "deep research", "--output-dir", str(out), "--max-results", "5"])
    assert rc == 0
    summary = json.loads(capsys.readouterr().out.strip())
    assert summary["ok"] is True
    assert summary["returned_count"] == 1
    data = json.loads((out / "hn.json").read_text(encoding="utf-8"))
    assert data["hits"][0]["points"] == 312
    assert data["hits"][0]["hn_url"] == "https://news.ycombinator.com/item?id=41234567"


def test_wiki_multilang_reference_comparison(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys) -> None:
    ll_resp = {
        "query": {
            "pages": {
                "100": {
                    "title": "Semiconductor",
                    "langlinks": [
                        {"lang": "zh", "*": "半导体"},
                        {"lang": "ja", "*": "半導体"},
                    ],
                }
            }
        }
    }
    en_page = {
        "query": {
            "pages": {
                "100": {
                    "title": "Semiconductor",
                    "extract": "A semiconductor has electrical conductivity between conductor and insulator.",
                    "extlinks": [
                        {"*": "https://shared.org/ieee-paper"},
                        {"*": "https://nist.gov/semiconductor-data"},
                    ],
                }
            }
        }
    }
    zh_page = {
        "query": {
            "pages": {
                "200": {
                    "title": "半导体",
                    "extract": "半导体是导电性介于导体与绝缘体之间的材料。",
                    "extlinks": [
                        {"*": "https://shared.org/ieee-paper"},
                        {"*": "https://miit.gov.cn/semi-report"},
                    ],
                }
            }
        }
    }
    ja_page = {
        "query": {
            "pages": {
                "300": {
                    "title": "半導体",
                    "extract": "半導体は電気伝導性が導体と絶縁体の中間の物質。",
                    "extlinks": [
                        {"*": "https://meti.go.jp/semiconductor-strategy"},
                    ],
                }
            }
        }
    }
    opener = _FakeOpener(
        [
            ("en.wikipedia.org/w/api.php?action=query&prop=langlinks", json.dumps(ll_resp).encode("utf-8"), "application/json"),
            ("en.wikipedia.org/w/api.php?action=query&prop=extracts", json.dumps(en_page).encode("utf-8"), "application/json"),
            ("zh.wikipedia.org/w/api.php?action=query&prop=extracts", json.dumps(zh_page).encode("utf-8"), "application/json"),
            ("ja.wikipedia.org/w/api.php?action=query&prop=extracts", json.dumps(ja_page).encode("utf-8"), "application/json"),
        ]
    )
    monkeypatch.setattr(breadth_mod, "build_http_opener", lambda proxy=None: opener)
    monkeypatch.setattr(breadth_mod.time, "sleep", lambda _: None)

    out = tmp_path / "wiki"
    rc = breadth_mod.main(
        ["wiki-multilang", "--title", "Semiconductor", "--langs", "en,zh,ja", "--output-dir", str(out)]
    )
    assert rc == 0
    summary = json.loads(capsys.readouterr().out.strip())
    assert summary["ok"] is True
    assert summary["shared_extlink_count"] == 1
    assert summary["unique_extlink_counts"] == {"en": 1, "zh": 1, "ja": 1}

    data = json.loads((out / "wiki-multilang.json").read_text(encoding="utf-8"))
    assert "https://miit.gov.cn/semi-report" in data["comparison"]["unique_extlinks_by_lang"]["zh"]
    assert "https://meti.go.jp/semiconductor-strategy" in data["comparison"]["unique_extlinks_by_lang"]["ja"]


# ---------------------------------------------------------------------------
# 2. research_deep_doc.py tests
# ---------------------------------------------------------------------------
def test_deep_doc_html_tables_links_and_query(tmp_path: Path, capsys) -> None:
    html_file = tmp_path / "report.html"
    html_file.write_text(
        """<!DOCTYPE html>
        <html>
        <head><title>Q4 Energy Report</title><script>var secret=1;</script></head>
        <body>
          <h2 id="overview">1. Executive Overview</h2>
          <p>Global solar capacity reached 2.1 TW in 2025 according to <a href="https://doi.org/10.1000/solar2025">DOI</a>.</p>
          <p>Download full <a href="https://example.org/files/energy-2025.pdf">PDF Report</a> and
             <a href="https://example.org/data/solar.csv">CSV Data</a> and
             <a href="https://example.org/data/grid.xlsx">Excel Sheet</a>.</p>
          <h2 id="metrics">2. Regional Metrics</h2>
          <table>
            <tr><th>Region</th><th>Capacity_GW</th><th>Growth_Pct</th></tr>
            <tr><td>Asia</td><td>1150</td><td>28.5</td></tr>
            <tr><td>Europe</td><td>420</td><td>19.2</td></tr>
          </table>
        </body>
        </html>""",
        encoding="utf-8",
    )
    out = tmp_path / "html_out"
    rc = doc_mod.main(["--input", str(html_file), "--output-dir", str(out), "--query", "Europe|2\\.1 TW"])
    assert rc == 0
    summary = json.loads(capsys.readouterr().out.strip())
    assert summary["ok"] is True
    assert summary["doc_type"] == "html"
    assert summary["table_count"] == 1
    assert summary["match_count"] == 2

    # Verify extracted CSV table
    tbl_csv = out / "tables" / "table_001.csv"
    assert tbl_csv.exists()
    with tbl_csv.open("r", encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    assert rows == [["Region", "Capacity_GW", "Growth_Pct"], ["Asia", "1150", "28.5"], ["Europe", "420", "19.2"]]

    idx = json.loads((out / "doc-index.json").read_text(encoding="utf-8"))
    assert len(idx["outbound_primary_links"]["pdf"]) == 1
    assert len(idx["outbound_primary_links"]["csv_tsv"]) == 1
    assert len(idx["outbound_primary_links"]["excel"]) == 1
    assert len(idx["outbound_primary_links"]["doi"]) == 1
    locators = [m["locator"] for m in idx["matches"]]
    assert any("Section" in loc for loc in locators)
    assert "Table 1 Row 2" in locators


def test_deep_doc_csv_and_json_stats_and_filtering(tmp_path: Path, capsys) -> None:
    csv_file = tmp_path / "metrics.csv"
    csv_file.write_text("country,gdp_t,notes\nUSA,28.7,stable\nChina,18.5,growing\nJapan,,aging\n", encoding="utf-8")
    out_csv = tmp_path / "csv_out"
    rc = doc_mod.main(["--input", str(csv_file), "--output-dir", str(out_csv), "--query", "China"])
    assert rc == 0
    s = json.loads(capsys.readouterr().out.strip())
    assert s["doc_type"] == "csv"
    assert s["row_count"] == 3
    assert s["match_count"] == 1
    idx = json.loads((out_csv / "doc-index.json").read_text(encoding="utf-8"))
    gdp_col = next(c for c in idx["columns"] if c["column"] == "gdp_t")
    assert gdp_col["min"] == 18.5
    assert gdp_col["max"] == 28.7
    assert gdp_col["null_count"] == 1
    assert idx["matches"][0]["locator"] == "Row 2"

    json_file = tmp_path / "records.json"
    json_file.write_text(
        json.dumps({"items": [{"name": "Alpha", "score": 91}, {"name": "Beta", "score": 77}]}),
        encoding="utf-8",
    )
    out_json = tmp_path / "json_out"
    rc2 = doc_mod.main(["--input", str(json_file), "--output-dir", str(out_json), "--query", "Beta"])
    assert rc2 == 0
    s2 = json.loads(capsys.readouterr().out.strip())
    assert s2["doc_type"] == "json"
    assert s2["row_count"] == 2
    assert s2["match_count"] == 1


def test_deep_doc_pdf_graceful_unavailable(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys) -> None:
    fake_pdf = tmp_path / "sample.pdf"
    fake_pdf.write_bytes(b"%PDF-1.4\n%fake binary content\n")
    monkeypatch.setattr(doc_mod, "_extract_pdf_pages", lambda path, max_pages: ("unavailable", []))

    out = tmp_path / "pdf_out"
    rc = doc_mod.main(["--input", str(fake_pdf), "--output-dir", str(out)])
    assert rc == 0
    s = json.loads(capsys.readouterr().out.strip())
    assert s["ok"] is True
    assert s["doc_type"] == "pdf"
    assert s["pdf_extractor"] == "unavailable"
    assert s["page_count"] == 0
    assert (out / "raw" / "sample.pdf").exists()


# ---------------------------------------------------------------------------
# 3. research_deep_crawl.py tests
# ---------------------------------------------------------------------------
def test_sitemap_robots_index_and_gzip(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys) -> None:
    robots_txt = b"User-agent: *\nSitemap: https://docs.example.org/sitemap-index.xml\n"
    sm_index = b"""<?xml version="1.0" encoding="UTF-8"?>
    <sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
      <sitemap><loc>https://docs.example.org/sm-blog.xml.gz</loc></sitemap>
    </sitemapindex>"""
    sm_blog_xml = b"""<?xml version="1.0" encoding="UTF-8"?>
    <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
      <url><loc>https://docs.example.org/research/paper-1</loc><lastmod>2026-04-01</lastmod></url>
      <url><loc>https://docs.example.org/about</loc><lastmod>2025-01-01</lastmod></url>
      <url><loc>https://docs.example.org/research/paper-2</loc><lastmod>2026-04-15</lastmod></url>
    </urlset>"""
    sm_blog_gz = gzip.compress(sm_blog_xml)

    opener = _FakeOpener(
        [
            ("/robots.txt", robots_txt, "text/plain"),
            ("/sitemap-index.xml", sm_index, "application/xml"),
            ("/sm-blog.xml.gz", sm_blog_gz, "application/gzip"),
        ]
    )
    monkeypatch.setattr(crawl_mod, "build_http_opener", lambda proxy=None: opener)
    monkeypatch.setattr(crawl_mod.time, "sleep", lambda _: None)

    out = tmp_path / "sm"
    rc = crawl_mod.main(
        [
            "sitemap",
            "--site",
            "https://docs.example.org",
            "--output-dir",
            str(out),
            "--pattern",
            "/research/",
        ]
    )
    assert rc == 0
    s = json.loads(capsys.readouterr().out.strip())
    assert s["ok"] is True
    assert s["total_urls_scanned"] == 3
    assert s["matched_count"] == 2
    data = json.loads((out / "sitemap-urls.json").read_text(encoding="utf-8"))
    assert [u["lastmod"] for u in data["urls"]] == ["2026-04-01", "2026-04-15"]


def test_rss_and_atom_parsing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys) -> None:
    rss_xml = b"""<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0">
      <channel>
        <title>Engineering Feed</title>
        <item>
          <title>Scaling Vector Search</title>
          <link>https://eng.example.com/vector</link>
          <pubDate>Mon, 10 Feb 2026 10:00:00 GMT</pubDate>
          <description>&lt;p&gt;Benchmarking HNSW indexes.&lt;/p&gt;</description>
        </item>
      </channel>
    </rss>"""
    atom_xml = b"""<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <title>Python Blog</title>
      <entry>
        <title>Python 3.15 Alpha Released</title>
        <link rel="alternate" href="https://blog.python.org/315-alpha"/>
        <published>2026-05-01T00:00:00Z</published>
        <summary>New JIT improvements.</summary>
        <author><name>Release Manager</name></author>
      </entry>
    </feed>"""

    opener = _FakeOpener(
        [
            ("feed.rss", rss_xml, "application/rss+xml"),
            ("feed.atom", atom_xml, "application/atom+xml"),
        ]
    )
    monkeypatch.setattr(crawl_mod, "build_http_opener", lambda proxy=None: opener)

    out1 = tmp_path / "rss1"
    rc1 = crawl_mod.main(["rss", "--url", "https://eng.example.com/feed.rss", "--output-dir", str(out1)])
    assert rc1 == 0
    s1 = json.loads(capsys.readouterr().out.strip())
    assert s1["feed_type"] == "rss"
    assert s1["returned_count"] == 1

    out2 = tmp_path / "atom1"
    rc2 = crawl_mod.main(["rss", "--url", "https://blog.python.org/feed.atom", "--output-dir", str(out2)])
    assert rc2 == 0
    s2 = json.loads(capsys.readouterr().out.strip())
    assert s2["feed_type"] == "atom"
    assert s2["returned_count"] == 1
    atom_data = json.loads((out2 / "rss-items.json").read_text(encoding="utf-8"))
    assert atom_data["items"][0]["link"] == "https://blog.python.org/315-alpha"


def test_link_hop_classification_and_bounded_fetch(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys) -> None:
    seed_html = b"""<!DOCTYPE html><html><body>
      <a href="/whitepaper.pdf">Whitepaper PDF</a>
      <a href="https://github.com/org/benchmark">Benchmark Code</a>
      <a href="https://arxiv.org/abs/2602.00001">Paper</a>
      <a href="https://www.nist.gov/ai-rmf">NIST Framework</a>
      <a href="/about">About Us</a>
      <a href="https://random-blog.net/post">Blog</a>
    </body></html>"""

    opener = _FakeOpener(
        [
            ("https://lab.example.org/study", seed_html, "text/html"),
            ("https://lab.example.org/whitepaper.pdf", b"%PDF-1.7\nbody", "application/pdf"),
            ("https://arxiv.org/abs/2602.00001", b"<html>arXiv abs</html>", "text/html"),
        ]
    )
    monkeypatch.setattr(crawl_mod, "build_http_opener", lambda proxy=None: opener)
    monkeypatch.setattr(crawl_mod.time, "sleep", lambda _: None)

    out = tmp_path / "hop"
    rc = crawl_mod.main(
        [
            "link-hop",
            "--url",
            "https://lab.example.org/study",
            "--output-dir",
            str(out),
            "--filter",
            "primary",
            "--fetch-top",
            "2",
        ]
    )
    assert rc == 0
    s = json.loads(capsys.readouterr().out.strip())
    assert s["ok"] is True
    assert s["total_links"] == 6
    assert s["filtered_count"] == 4
    assert s["fetched_count"] == 2
    assert s["class_counts"]["pdf_attachment"] == 1
    assert s["class_counts"]["doi_or_paper"] == 1
    assert s["class_counts"]["dataset_or_code"] == 1
    assert s["class_counts"]["gov_or_edu"] == 1

    hop_data = json.loads((out / "link-hop.json").read_text(encoding="utf-8"))
    # Highest priority fetched first: pdf_attachment (100), then doi_or_paper (90)
    assert hop_data["fetched_hops"][0]["link_class"] == "pdf_attachment"
    assert hop_data["fetched_hops"][1]["link_class"] == "doi_or_paper"
    assert len(hop_data["receipts"]) == 3
