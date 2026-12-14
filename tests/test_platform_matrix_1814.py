"""Tests for the per-platform readability matrix."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import research_platform_matrix as pm  # noqa: E402


def _fake_probe(reachable, blocked, unreachable):
    table = {}
    for name in reachable:
        table[name] = {"platform": name, "url": "u", "bucket": "reachable", "http_status": 200,
                       "visible_chars": 500, "walls": [], "reason": None}
    for name in blocked:
        table[name] = {"platform": name, "url": "u", "bucket": "blocked_by_platform",
                       "http_status": 200, "visible_chars": 19, "walls": ["security_check:x"],
                       "reason": "security_check"}
    for name in unreachable:
        table[name] = {"platform": name, "url": "u", "bucket": "unreachable_from_here",
                       "http_status": None, "visible_chars": 0, "walls": [],
                       "reason": "DNS_FAIL: gaierror"}

    def probe(name, url, timeout):
        return table[name]

    return probe


def test_platform_domains_covers_platform_list():
    domains = pm.platform_domains()
    assert set(pm.platform_search.PLATFORMS) <= set(domains)
    assert all(v.startswith("https://") for v in domains.values())


def test_build_matrix_buckets_and_readable(monkeypatch):
    monkeypatch.setattr(pm, "probe_platform",
                        _fake_probe(["bilibili"], ["weibo"], ["tieba"]))
    matrix = pm.build_matrix(only=["bilibili", "weibo", "tieba"])
    assert matrix["buckets"]["reachable"] == ["bilibili"]
    assert matrix["buckets"]["blocked_by_platform"] == ["weibo"]
    assert matrix["buckets"]["unreachable_from_here"] == ["tieba"]
    assert matrix["readable"] == ["bilibili"]
    assert matrix["anonymous"] is True and matrix["cookies_read"] is False
    assert matrix["platforms"] == 3


def test_unknown_platform_raises():
    with pytest.raises(ValueError) as exc:
        pm.build_matrix(only=["not_a_platform"])
    assert "unknown platform" in str(exc.value)


def test_deep_mode_records_search_hits(monkeypatch):
    monkeypatch.setattr(pm, "probe_platform", _fake_probe(["bilibili"], [], []))

    def fake_deep(name, query, timeout):
        return {"platform": name, "search_status": "public_index_results",
                "search_route": "multi_backend:bing_cn", "search_result_count": 3,
                "search_sample": ["https://bilibili.com/video/BV1"]}

    monkeypatch.setattr(pm, "deep_probe", fake_deep)
    matrix = pm.build_matrix(only=["bilibili"], deep=True)
    assert matrix["readable_with_results"] == ["bilibili"]
    assert matrix["rows"]["bilibili"]["search_result_count"] == 3
    assert matrix["rows"]["bilibili"]["search_route"].startswith("multi_backend")


def test_deep_probe_without_hits_is_not_readable_with_results(monkeypatch):
    monkeypatch.setattr(pm, "probe_platform", _fake_probe(["bilibili"], [], []))
    monkeypatch.setattr(pm, "deep_probe",
                        lambda name, query, timeout: {"platform": name,
                                                      "search_status": "no_results",
                                                      "search_result_count": 0})
    matrix = pm.build_matrix(only=["bilibili"], deep=True)
    assert matrix["readable"] == ["bilibili"]
    assert matrix["readable_with_results"] == []


def test_cache_roundtrip(monkeypatch, tmp_path):
    target = tmp_path / "platform-matrix.json"
    monkeypatch.setattr(pm, "cache_path", lambda: target)
    # "Now", not a literal date: load_cache() rejects anything older than CACHE_TTL, so a
    # hard-coded stamp quietly turns this roundtrip test into a time bomb.
    matrix = {"schema": pm.SCHEMA, "checked_at": datetime.now(timezone.utc).isoformat(),
              "deep": False, "rows": {}, "buckets": {}, "readable": []}
    pm.save_cache(matrix)
    loaded = pm.load_cache()
    assert loaded and loaded["schema"] == pm.SCHEMA
    assert json.loads(target.read_text(encoding="utf-8"))["checked_at"]


def test_stale_cache_is_ignored(monkeypatch, tmp_path):
    target = tmp_path / "platform-matrix.json"
    monkeypatch.setattr(pm, "cache_path", lambda: target)
    target.write_text(json.dumps({"schema": pm.SCHEMA,
                                  "checked_at": "2020-01-01T00:00:00+00:00"}), encoding="utf-8")
    assert pm.load_cache() is None


def test_render_table_shows_bucket_and_walls():
    matrix = {"checked_at": "now", "deep": False, "rows": {
        "bilibili": {"bucket": "reachable", "http_status": 200, "visible_chars": 780,
                     "walls": ["captcha:x"]},
        "weibo": {"bucket": "blocked_by_platform", "http_status": 200, "visible_chars": 19,
                  "walls": []}}}
    text = pm.render_table(matrix)
    assert "bilibili" in text and "reachable" in text
    assert "captcha" in text
