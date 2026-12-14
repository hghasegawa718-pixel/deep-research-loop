"""Tests for the multi-transport fetch ladder (direct -> json_state -> jina -> wayback -> cors)."""
import json
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import research_fetch_fallback as ff  # noqa: E402

SPA_HTML = """<html><head><title>即梦定价</title></head><body>
<div id="root"></div>
<script>window.__INITIAL_STATE__ = {"price":{"monthly":69,"yearly":588},"plan":"专业版"};</script>
</body></html>"""

THIN_WALL_HTML = """<html><body><p>正在进行安全检测，请稍候</p></body></html>"""

REAL_HTML = "<html><body><article>" + ("这是一篇真实的技术文章正文，包含足够多的可见字符。" * 12) + "</article></body></html>"


def test_extract_json_state_and_flatten():
    states = ff.extract_json_state(SPA_HTML)
    assert states, "should find __INITIAL_STATE__"
    strings = []
    for value in states.values():
        ff.flatten_strings(value, strings)
    joined = "\n".join(strings)
    assert "专业版" in joined
    assert "69" in joined


def test_json_state_extracts_next_data():
    html = '<html><body><script id="__NEXT_DATA__" type="application/json">{"props":{"price":"¥99"}}</script></body></html>'
    state = ff.try_json_state(html)
    assert state and "99" in state["text"]


def test_direct_success_short_circuits(monkeypatch):
    calls = []

    def fake_request(url, timeout, referer=None):
        calls.append(url)
        return 200, REAL_HTML.encode("utf-8"), url

    monkeypatch.setattr(ff, "_request", fake_request)
    monkeypatch.setattr(ff, "fetch_reader", lambda *a, **k: pytest.fail("jina must not run"))
    monkeypatch.setattr(ff, "wayback", lambda *a, **k: pytest.fail("wayback must not run"))
    result = ff.fetch("https://example.invalid/article")
    assert result["ok"] and result["via"] == "direct"
    assert len(calls) == 1


def test_thin_200_is_a_wall_not_success(monkeypatch):
    def fake_request(url, timeout, referer=None):
        return 200, THIN_WALL_HTML.encode("utf-8"), url

    monkeypatch.setattr(ff, "_request", fake_request)
    monkeypatch.setattr(ff, "fetch_reader", lambda *a, **k: {"status": "ok", "text": "镜像正文" * 50,
                                                             "reader": "https://r.jina.ai/"})
    result = ff.fetch("https://36kr.com/")
    assert result["ok"] and result["via"] == "jina_reader"
    assert "security_check" in "".join(result["walls"])


def test_json_state_beats_jina_for_spa(monkeypatch):
    def fake_request(url, timeout, referer=None):
        return 200, SPA_HTML.encode("utf-8"), url

    monkeypatch.setattr(ff, "_request", fake_request)
    monkeypatch.setattr(ff, "fetch_reader", lambda *a, **k: pytest.fail("jina must not run when state parses"))
    result = ff.fetch("https://jimeng.invalid/pricing")
    assert result["ok"] and result["via"] == "json_state"
    assert "专业版" in result["text"]


def test_falls_through_to_wayback_then_cors(monkeypatch):
    def fake_request(url, timeout, referer=None):
        if "archive.org/wayback/available" in url:
            return 200, json.dumps({"archived_snapshots": {"closest": {"available": False}}}).encode(), url
        if "codetabs" in url:
            return 200, REAL_HTML.encode(), url
        return 200, THIN_WALL_HTML.encode(), url

    monkeypatch.setattr(ff, "_request", fake_request)
    monkeypatch.setattr(ff, "fetch_reader", lambda *a, **k: {"status": "failed", "error": "CAPTCHA",
                                                             "reader_attempts": []})
    result = ff.fetch("https://walled.invalid/x")
    assert result["ok"] and result["via"] == "cors_proxy"
    vias = [a["via"] for a in result["attempts"]]
    assert vias == ["direct", "json_state", "jina_reader", "wayback", "cors_proxy"]


def test_total_failure_returns_hint_not_exception(monkeypatch):
    monkeypatch.setattr(ff, "_request", lambda url, timeout, referer=None: (200, THIN_WALL_HTML.encode(), url))
    monkeypatch.setattr(ff, "fetch_reader", lambda *a, **k: {"status": "failed", "error": "x"})
    monkeypatch.setattr(ff, "wayback", lambda *a, **k: {"ok": False, "reason": "NO_SNAPSHOT"})
    result = ff.fetch("https://dead.invalid/", use_cors=False)
    assert result["ok"] is False
    assert "snippet_only" in result["hint"]
