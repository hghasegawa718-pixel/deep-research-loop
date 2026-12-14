"""sec-xbrl-index: parse FilingSummary.xml instead of guessing R-page numbers.

The defect this guards against is real: a research round scanned Intel's R1..R120 by hand,
missed the country-revenue table (R56), and reported "table not available". One request to
FilingSummary.xml lists all 105 pages with labels.
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import research_primary_sources as rps  # noqa: E402

SAMPLE_SUMMARY = """<?xml version="1.0" encoding="UTF-8"?>
<FilingSummary>
  <MyReports>
    <Report>
      <HtmlFileName>R12.htm</HtmlFileName>
      <LongName>9952160 - Disclosure - Operating Segments</LongName>
      <ShortName>Operating Segments</ShortName>
    </Report>
    <Report>
      <HtmlFileName>R56.htm</HtmlFileName>
      <LongName>9955536 - Disclosure - Operating Segments, Revenues from External Customers by Country (Details)</LongName>
      <ShortName>Revenues by Country</ShortName>
    </Report>
    <Report>
      <HtmlFileName>R99.htm</HtmlFileName>
      <LongName>9959999 - Disclosure - Commitments and Contingencies</LongName>
      <ShortName>Commitments</ShortName>
    </Report>
  </MyReports>
</FilingSummary>
"""

FILINGS_ENVELOPE = {
    "ok": True,
    "ticker": "INTC",
    "filings": [{
        "form": "10-K",
        "filing_date": "2026-01-23",
        "index_url": "https://www.sec.gov/Archives/edgar/data/50863/000005086326000011/0000050863-26-000011-index.htm",
    }],
}

FILINGS_RECEIPT_ONLY = {
    "ok": True,
    "ticker": "INTC",
    "summary_json_path": "",   # filled in by the test
}


def _patch_filings(monkeypatch, payload):
    monkeypatch.setattr(rps, "run_sec_filings", lambda **kwargs: payload)


def _patch_fetch(monkeypatch, body: bytes, status: int = 200):
    calls = {}

    class FakeFetcher:
        def __init__(self, raw_dir, proxy=None, timeout=30, retries=2):
            calls["raw_dir"] = str(raw_dir)
            calls["proxy"] = proxy

        def fetch_bytes(self, url, name, headers=None, ext=".json"):
            calls["url"] = url
            calls["headers"] = headers or {}
            return status, body, {}, {"requested_url": url}

    monkeypatch.setattr(rps, "RawFetcher", FakeFetcher)
    return calls


def test_lists_reports_and_filters_region_like_labels(monkeypatch, tmp_path):
    _patch_filings(monkeypatch, FILINGS_ENVELOPE)
    calls = _patch_fetch(monkeypatch, SAMPLE_SUMMARY.encode("utf-8"))

    result = rps.run_sec_xbrl_index("INTC", output_dir=tmp_path, form="10-K", limit=1)

    assert result["ok"] is True
    assert result["report_count"] == 3
    assert calls["url"].endswith("/FilingSummary.xml")
    assert "000005086326000011" in calls["url"]
    pages = [row["page"] for row in result["matches"]]
    assert pages == ["R12.htm", "R56.htm"], "only segment/country-ish labels are matched"
    assert result["matches"][1]["url"].endswith("/R56.htm")
    assert "Revenues from External Customers by Country" in result["matches"][1]["label"]


def test_reads_filings_from_the_receipt_when_the_envelope_lacks_them(monkeypatch, tmp_path):
    """run_sec_filings returns only a receipt path from inside the module (main() backfills)."""
    receipt = tmp_path / "sec-summary.json"
    receipt.write_text(json.dumps(FILINGS_ENVELOPE), encoding="utf-8")
    payload = dict(FILINGS_RECEIPT_ONLY)
    payload["summary_json_path"] = str(receipt)
    _patch_filings(monkeypatch, payload)
    _patch_fetch(monkeypatch, SAMPLE_SUMMARY.encode("utf-8"))

    result = rps.run_sec_xbrl_index("INTC", output_dir=tmp_path)
    assert result["ok"] is True
    assert result["report_count"] == 3


def test_reports_no_filings_without_crashing(monkeypatch, tmp_path):
    _patch_filings(monkeypatch, {"ok": True, "filings": []})
    result = rps.run_sec_xbrl_index("INTC", output_dir=tmp_path)
    assert result["ok"] is False
    assert result["error"] == "no_filings_found"


def test_reports_fetch_failure(monkeypatch, tmp_path):
    _patch_filings(monkeypatch, FILINGS_ENVELOPE)
    _patch_fetch(monkeypatch, b"", status=404)
    result = rps.run_sec_xbrl_index("INTC", output_dir=tmp_path)
    assert result["ok"] is False
    assert "404" in str(result.get("error"))


def test_entities_in_labels_are_unescaped(monkeypatch, tmp_path):
    body = SAMPLE_SUMMARY.replace(
        "Revenues from External Customers by Country",
        "Revenues &amp; Segments by Country").encode("utf-8")
    _patch_filings(monkeypatch, FILINGS_ENVELOPE)
    _patch_fetch(monkeypatch, body)
    result = rps.run_sec_xbrl_index("INTC", output_dir=tmp_path)
    labels = [row["label"] for row in result["matches"]]
    assert any("Revenues & Segments" in label for label in labels), labels


def test_cli_exposes_the_subcommand():
    parser = rps.build_parser()
    args = parser.parse_args(["sec-xbrl-index", "--ticker", "INTC", "--form", "10-Q"])
    assert args.subcommand == "sec-xbrl-index"
    assert args.ticker == "INTC"
    assert args.form == "10-Q"
