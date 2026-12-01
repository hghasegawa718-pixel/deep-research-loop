#!/usr/bin/env python3
"""Offline pytest suite for deep-research-loop 3.0.0 Primary Source Engines & Source Memory."""

from __future__ import annotations

import hashlib
import io
import json
import sys
import urllib.error
from email.message import Message
from pathlib import Path
from typing import Any

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import research_citation_snowball as rcs  # noqa: E402
import research_primary_sources as rps  # noqa: E402
import research_source_memory as rsm  # noqa: E402


class FakeResponse:
    def __init__(self, body: bytes, status: int = 200, headers: dict[str, str] | None = None) -> None:
        self._body = body
        self.status = status
        msg = Message()
        for k, v in (headers or {}).items():
            msg[k] = v
        self.headers = msg

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *args: Any) -> None:
        return None


class FakeOpener:
    def __init__(self, routes: list[tuple[str, Any]]) -> None:
        self.routes = routes
        self.calls: list[str] = []

    def open(self, req: Any, timeout: int = 30) -> FakeResponse:
        url = req.full_url if hasattr(req, "full_url") else str(req)
        self.calls.append(url)
        for pattern, handler in self.routes:
            if pattern in url:
                result = handler(url, req) if callable(handler) else handler
                if isinstance(result, Exception):
                    raise result
                return result
        raise urllib.error.HTTPError(url, 404, "Not Found", Message(), io.BytesIO(b'{"error":"not found"}'))


def _json_resp(obj: Any, status: int = 200, headers: dict[str, str] | None = None) -> FakeResponse:
    return FakeResponse(json.dumps(obj, ensure_ascii=False).encode("utf-8"), status=status, headers=headers)


# ---------------------------------------------------------------------------
# 1. Citation Snowballing & Retraction Checker
# ---------------------------------------------------------------------------


def test_citation_snowball_retraction_and_flags(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    seed_work = {
        "id": "https://openalex.org/W1000",
        "doi": "https://doi.org/10.1038/nature14539",
        "display_name": "Deep learning",
        "publication_year": 2015,
        "publication_date": "2015-05-27",
        "cited_by_count": 75000,
        "is_retracted": False,
        "primary_location": {"source": {"display_name": "Nature"}, "pdf_url": "https://example.org/dl.pdf"},
        "open_access": {"oa_url": "https://example.org/dl.pdf"},
        "authorships": [
            {"author": {"display_name": "Yann LeCun"}},
            {"author": {"display_name": "Yoshua Bengio"}},
            {"author": {"display_name": "Geoffrey Hinton"}},
        ],
        "referenced_works": ["https://openalex.org/W101", "https://openalex.org/W102"],
    }

    crossref_payload = {
        "message": {
            "DOI": "10.1038/nature14539",
            "updated-by": [
                {
                    "type": "retraction",
                    "label": "Retraction Note",
                    "DOI": "10.1038/s41586-099-00001-x",
                    "updated": {"date-parts": [[2024, 3, 15]]},
                    "source": "publisher",
                },
                {
                    "type": "erratum",
                    "label": "Author Correction",
                    "DOI": "10.1038/s41586-016-00002-y",
                    "updated": {"date-parts": [[2016, 1, 10]]},
                    "source": "publisher",
                },
            ],
        }
    }

    backward_resp = {
        "results": [
            {
                "id": "https://openalex.org/W101",
                "doi": "https://doi.org/10.1038/323533a0",
                "display_name": "Learning representations by back-propagating errors",
                "publication_year": 1986,
                "cited_by_count": 50000,
                "primary_location": {"source": {"display_name": "Nature"}},
                "authorships": [],
            },
            {
                "id": "https://openalex.org/W102",
                "doi": "https://doi.org/10.1162/neco.1997.9.8.1735",
                "display_name": "Long Short-Term Memory",
                "publication_year": 1997,
                "cited_by_count": 90000,
                "primary_location": {"source": {"display_name": "Neural Computation"}},
                "authorships": [],
            },
        ]
    }

    forward_top_resp = {
        "results": [
            {
                "id": "https://openalex.org/W201",
                "doi": "https://doi.org/10.1000/survey1",
                "display_name": "A Comprehensive Survey on Deep Learning",
                "publication_year": 2020,
                "publication_date": "2020-06-01",
                "cited_by_count": 5000,
                "authorships": [],
            }
        ]
    }

    forward_recent_resp = {
        "results": [
            {
                "id": "https://openalex.org/W202",
                "doi": "https://doi.org/10.1000/repl1",
                "display_name": "A Replication and Critique of Deep Learning Benchmarks",
                "publication_year": 2025,
                "publication_date": "2025-11-01",
                "cited_by_count": 12,
                "authorships": [],
            }
        ]
    }

    opener = FakeOpener(
        [
            ("api.openalex.org/works/https://doi.org/10.1038/nature14539", _json_resp(seed_work)),
            ("api.crossref.org/works/10.1038%2Fnature14539", _json_resp(crossref_payload)),
            ("filter=openalex:", _json_resp(backward_resp)),
            ("sort=cited_by_count:desc", _json_resp(forward_top_resp)),
            ("sort=publication_date:desc", _json_resp(forward_recent_resp)),
        ]
    )
    monkeypatch.setattr(rcs, "build_opener", lambda proxy=None: opener)

    out_dir = tmp_path / "snowball"
    rc = rcs.main(["--id", "10.1038/nature14539", "--output-dir", str(out_dir), "--max-backward", "5", "--max-forward", "5"])
    assert rc == 0

    stdout_line = capsys.readouterr().out.strip()
    summary = json.loads(stdout_line)
    assert summary["ok"] is True
    assert summary["seed_openalex_id"] == "W1000"
    assert summary["is_retracted"] is True
    assert summary["retraction_notice_count"] == 1
    assert summary["correction_notice_count"] == 1
    assert summary["backward_count"] == 2
    assert summary["forward_top_count"] == 1
    assert summary["forward_recent_count"] == 1
    assert summary["flagged_count"] == 2

    graph = json.loads((out_dir / "citation-graph.json").read_text(encoding="utf-8"))
    # Backward sorted by cited_by_count desc (90000 before 50000)
    assert graph["backward_references"][0]["openalex_id"] == "W102"
    assert graph["backward_references"][1]["openalex_id"] == "W101"

    # Raw receipts SHA-256 verification
    manifest = json.loads((out_dir / "raw-manifest.json").read_text(encoding="utf-8"))
    assert len(manifest) == 5
    for rec in manifest:
        raw_bytes = Path(rec["file"]).read_bytes()
        assert hashlib.sha256(raw_bytes).hexdigest() == rec["sha256"]

    report_md = (out_dir / "snowball-report.md").read_text(encoding="utf-8")
    assert "RETRACTED WORK DETECTED" in report_md
    assert "A Replication and Critique" in report_md


def test_citation_snowball_identifier_classification() -> None:
    assert rcs.classify_identifier("10.48550/arXiv.1706.03762") == ("doi", "10.48550/arXiv.1706.03762")
    assert rcs.classify_identifier("arXiv:1706.03762v7") == ("arxiv", "1706.03762")
    assert rcs.classify_identifier("W2741809807") == ("openalex", "W2741809807")
    assert rcs.classify_identifier("Attention Is All You Need") == ("title", "Attention Is All You Need")


# ---------------------------------------------------------------------------
# 2. Primary Source Connectors: SEC, GitHub, World Bank, Text Diff
# ---------------------------------------------------------------------------


def test_sec_filings_connector(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    tickers = {"0": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple Inc."}}
    submissions = {
        "filings": {
            "recent": {
                "form": ["10-K", "8-K", "4", "10-Q"],
                "filingDate": ["2025-11-01", "2025-10-15", "2025-10-01", "2025-08-01"],
                "reportDate": ["2025-09-27", "2025-10-15", "", "2025-06-28"],
                "accessionNumber": [
                    "0000320193-25-000106",
                    "0000320193-25-000099",
                    "0000320193-25-000088",
                    "0000320193-25-000077",
                ],
                "primaryDocument": ["aapl-20250927.htm", "aapl-8k.htm", "form4.xml", "aapl-10q.htm"],
                "primaryDocDescription": ["10-K", "8-K", "FORM 4", "10-Q"],
            }
        }
    }
    companyfacts = {
        "facts": {
            "us-gaap": {
                "RevenueFromContractWithCustomerExcludingAssessedTax": {
                    "units": {
                        "USD": [
                            {"fy": 2024, "fp": "FY", "form": "10-K", "end": "2024-09-28", "filed": "2024-11-01", "val": 391035000000},
                            {"fy": 2025, "fp": "FY", "form": "10-K", "end": "2025-09-27", "filed": "2025-11-01", "val": 416000000000},
                            {"fy": 2025, "fp": "Q3", "form": "10-Q", "end": "2025-06-28", "filed": "2025-08-01", "val": 94000000000},
                        ]
                    }
                },
                "NetIncomeLoss": {
                    "units": {
                        "USD": [
                            {"fy": 2025, "fp": "FY", "form": "10-K", "end": "2025-09-27", "filed": "2025-11-01", "val": 102000000000}
                        ]
                    }
                },
            }
        }
    }

    opener = FakeOpener(
        [
            ("sec.gov/files/company_tickers.json", _json_resp(tickers)),
            ("data.sec.gov/submissions/CIK0000320193.json", _json_resp(submissions)),
            ("data.sec.gov/api/xbrl/companyfacts/CIK0000320193.json", _json_resp(companyfacts)),
        ]
    )
    monkeypatch.setattr(rps, "build_opener", lambda proxy=None: opener)

    out_dir = tmp_path / "sec"
    rc = rps.main(["sec-filings", "--ticker", "AAPL", "--output-dir", str(out_dir), "--forms", "10-K,10-Q,8-K", "--limit", "5"])
    assert rc == 0

    summary = json.loads(capsys.readouterr().out.strip())
    assert summary["ok"] is True
    assert summary["cik10"] == "0000320193"
    assert summary["filings_count"] == 3  # Form 4 excluded
    assert summary["xbrl_metrics_populated"] == 2

    sec_doc = json.loads((out_dir / "sec-summary.json").read_text(encoding="utf-8"))
    assert sec_doc["filings"][0]["document_url"].endswith("/320193/000032019325000106/aapl-20250927.htm")
    assert sec_doc["xbrl_metrics"]["revenue"]["annual"][0]["val"] == 416000000000
    assert "Apple Inc." in (out_dir / "sec-summary.md").read_text(encoding="utf-8")


def test_github_archaeology_normal_and_rate_limit(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    repo_meta = {
        "full_name": "demo/tool",
        "html_url": "https://github.com/demo/tool",
        "description": "Demo repo",
        "stargazers_count": 1234,
        "forks_count": 56,
        "open_issues_count": 7,
        "default_branch": "main",
        "license": {"spdx_id": "MIT"},
    }
    releases = [{"tag_name": "v1.0.0", "name": "v1.0.0", "published_at": "2025-01-01T00:00:00Z", "prerelease": False, "html_url": "https://github.com/demo/tool/releases/v1.0.0"}]
    commits = [{"sha": "abcdef1234567890", "commit": {"author": {"name": "Alice", "date": "2025-02-01T00:00:00Z"}, "message": "feat: initial"}, "html_url": "https://github.com/demo/tool/commit/abcdef"}]
    issues = {"items": [{"number": 42, "title": "Fix parser", "state": "open", "created_at": "2025-02-02T00:00:00Z", "html_url": "https://github.com/demo/tool/issues/42"}]}

    opener = FakeOpener(
        [
            ("/releases?", _json_resp(releases)),
            ("/commits?", _json_resp(commits)),
            ("/search/issues?", _json_resp(issues)),
            ("/repos/demo/tool", _json_resp(repo_meta)),
        ]
    )
    monkeypatch.setattr(rps, "build_opener", lambda proxy=None: opener)

    out_ok = tmp_path / "gh_ok"
    rc = rps.main(["github-archaeology", "--repo", "demo/tool", "--query", "parser", "--output-dir", str(out_ok), "--limit", "5"])
    assert rc == 0
    s_ok = json.loads(capsys.readouterr().out.strip())
    assert s_ok["ok"] is True
    assert s_ok["stars"] == 1234
    assert s_ok["releases_count"] == 1
    assert s_ok["commits_count"] == 1
    assert s_ok["issues_count"] == 1
    assert s_ok["rate_limited"] is False

    # Now simulate HTTP 403 rate limit on first call: must stop gracefully with NO retry loop
    rl_headers = Message()
    rl_headers["X-RateLimit-Remaining"] = "0"
    rl_headers["X-RateLimit-Reset"] = "1999999999"
    rl_err = urllib.error.HTTPError(
        "https://api.github.com/repos/demo/tool",
        403,
        "rate limit exceeded",
        rl_headers,
        io.BytesIO(b'{"message":"API rate limit exceeded"}'),
    )
    rl_opener = FakeOpener([("api.github.com", rl_err)])
    monkeypatch.setattr(rps, "build_opener", lambda proxy=None: rl_opener)

    out_rl = tmp_path / "gh_rl"
    rc_rl = rps.main(["github-archaeology", "--repo", "demo/tool", "--output-dir", str(out_rl), "--limit", "5"])
    assert rc_rl == 0
    s_rl = json.loads(capsys.readouterr().out.strip())
    assert s_rl["rate_limited"] is True
    assert len(rl_opener.calls) == 1  # No retry loop, stopped immediately


def test_worldbank_connector(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    wb_payload = [
        {"page": 1, "pages": 1, "per_page": 500, "total": 4},
        [
            {"indicator": {"id": "NY.GDP.MKTP.CD", "value": "GDP (current US$)"}, "country": {"id": "CN", "value": "China"}, "countryiso3code": "CHN", "date": "2024", "value": 18000000000000.0},
            {"indicator": {"id": "NY.GDP.MKTP.CD", "value": "GDP (current US$)"}, "country": {"id": "CN", "value": "China"}, "countryiso3code": "CHN", "date": "2023", "value": 17000000000000.0},
            {"indicator": {"id": "NY.GDP.MKTP.CD", "value": "GDP (current US$)"}, "country": {"id": "US", "value": "United States"}, "countryiso3code": "USA", "date": "2024", "value": 29000000000000.0},
            {"indicator": {"id": "NY.GDP.MKTP.CD", "value": "GDP (current US$)"}, "country": {"id": "US", "value": "United States"}, "countryiso3code": "USA", "date": "2023", "value": 27000000000000.0},
        ],
    ]
    opener = FakeOpener([("api.worldbank.org/v2/country/CHN;USA/indicator/NY.GDP.MKTP.CD", _json_resp(wb_payload))])
    monkeypatch.setattr(rps, "build_opener", lambda proxy=None: opener)

    out_dir = tmp_path / "wb"
    rc = rps.main(["worldbank", "--indicator", "NY.GDP.MKTP.CD", "--countries", "CHN,USA", "--years", "2023:2024", "--output-dir", str(out_dir)])
    assert rc == 0

    summary = json.loads(capsys.readouterr().out.strip())
    assert summary["ok"] is True
    assert summary["non_null_points"] == 4
    wb_doc = json.loads((out_dir / "worldbank-summary.json").read_text(encoding="utf-8"))
    assert wb_doc["series"]["CHN"]["yoy_pct"]["2024"] == pytest.approx(5.88, abs=0.01)
    assert "| 2024 |" in (out_dir / "worldbank-summary.md").read_text(encoding="utf-8")


def test_text_diff_real_local_html_files(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    old_file = tmp_path / "tos_v1.html"
    new_file = tmp_path / "tos_v2.html"
    old_file.write_text(
        """<html><body><script>ignore()</script>
        <p>Article 1. Service scope covers standard users.</p>
        <p>Article 2. Data is retained for 30 days.</p>
        <p>Article 3. Disputes are resolved in California.</p>
        </body></html>""",
        encoding="utf-8",
    )
    new_file.write_text(
        """<html><body>
        <p>Article 1. Service scope covers standard users.</p>
        <p>Article 2. Data is retained for 90 days for safety auditing.</p>
        <p>Article 4. AI training opt-out is provided in settings.</p>
        </body></html>""",
        encoding="utf-8",
    )

    out_dir = tmp_path / "diff_out"
    rc = rps.main(["text-diff", "--old", str(old_file), "--new", str(new_file), "--output-dir", str(out_dir)])
    assert rc == 0

    summary = json.loads(capsys.readouterr().out.strip())
    assert summary["ok"] is True
    assert summary["unchanged_count"] == 1
    assert summary["modified_count"] == 2  # Article 2->2 and Article 3->4 in replace block
    assert summary["old_sha256"] == hashlib.sha256(old_file.read_bytes()).hexdigest()
    assert summary["new_sha256"] == hashlib.sha256(new_file.read_bytes()).hexdigest()

    diff_md = (out_dir / "diff-report.md").read_text(encoding="utf-8")
    assert "ignore()" not in diff_md
    assert "90 days" in diff_md


# ---------------------------------------------------------------------------
# 3. Cross-Task Source Reputation & Terminology Knowledge Base
# ---------------------------------------------------------------------------


def test_source_memory_full_lifecycle(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    db_file = tmp_path / "memory.sqlite"
    monkeypatch.setenv("DRL_SOURCE_MEMORY_DB", str(db_file))

    assert rsm.main(["init"]) == 0
    init_res = json.loads(capsys.readouterr().out.strip())
    assert init_res["ok"] is True
    assert Path(init_res["db_path"]) == db_file

    assert rsm.main([
        "upsert-source",
        "--domain-or-org", "sec.gov",
        "--tier", "primary_official",
        "--category", "finance",
        "--notes", "US SEC EDGAR official filings",
    ]) == 0
    _ = json.loads(capsys.readouterr().out.strip())

    # Update existing source + record retraction incident on another
    assert rsm.main([
        "upsert-source",
        "--source", "rumor-blog.example",
        "--tier", "low_reliability",
        "--category", "finance",
        "--retraction-incidents", "2",
        "--notes", "Frequent unverified earnings rumors",
    ]) == 0
    _ = json.loads(capsys.readouterr().out.strip())

    assert rsm.main(["lookup", "--query", "finance"]) == 0
    lu = json.loads(capsys.readouterr().out.strip())
    assert lu["count"] == 2

    assert rsm.main([
        "add-term",
        "--domain", "finance",
        "--term-zh", "研发费用",
        "--term-en", "ResearchAndDevelopmentExpense",
        "--term-local", "研究開発費",
        "--local-lang", "ja",
        "--notes", "US-GAAP XBRL tag",
    ]) == 0
    _ = json.loads(capsys.readouterr().out.strip())

    assert rsm.main(["search-terms", "--query", "研发"]) == 0
    st = json.loads(capsys.readouterr().out.strip())
    assert st["count"] == 1
    assert st["results"][0]["term_en"] == "ResearchAndDevelopmentExpense"

    assert rsm.main([
        "add-db",
        "--domain", "finance",
        "--name", "SEC EDGAR CompanyFacts API",
        "--url", "https://data.sec.gov/api/xbrl/companyfacts/",
        "--access-mode", "public_api",
        "--notes", "Requires compliant User-Agent",
    ]) == 0
    _ = json.loads(capsys.readouterr().out.strip())

    brief_md_path = tmp_path / "finance-brief.md"
    assert rsm.main(["brief", "--domain", "finance", "--format", "md", "--output", str(brief_md_path)]) == 0
    br = json.loads(capsys.readouterr().out.strip())
    assert br["ok"] is True
    assert br["counts"] == {"sources": 2, "terminology": 1, "primary_dbs": 1}
    assert brief_md_path.exists()
    md_text = brief_md_path.read_text(encoding="utf-8")
    assert "SEC EDGAR CompanyFacts API" in md_text
    assert "研发费用" in md_text
    assert "sec.gov" in md_text
