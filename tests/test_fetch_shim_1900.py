"""Offline tests for the shared transport shim (caller's request first, route change once)."""
import json
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import research_fetch_shim as shim  # noqa: E402

REAL_HTML = ("<html><body><article>" + "这是一篇真实的技术文章正文，包含足够多的可见字符。" * 12
             + "</article></body></html>")
THIN_WALL = "<html><body><p>正在进行安全检测，请稍候</p></body></html>"
API_ERROR = json.dumps({"code": -412, "message": "请求被拦截"}, ensure_ascii=False)


def _direct(status, body, error=None):
    raw = body.encode("utf-8") if isinstance(body, str) else body
    return lambda url, timeout, headers, proxy, method, data, max_bytes: {
        "status": status, "raw": raw, "final_url": url, "error": error, "truncated": False}


def _ladder_ok(via="jina_reader", text="镜像正文" * 60):
    calls = []

    def fake(url, **kwargs):
        calls.append(kwargs)
        return {"ok": True, "via": via, "text": text, "attempts": [
            {"via": "direct", "ok": False, "http_status": 200, "visible_chars": 12},
            {"via": via, "ok": True, "chars": len(text)}]}

    fake.calls = calls
    return fake


def test_direct_success_never_touches_the_ladder(monkeypatch):
    monkeypatch.setattr(shim, "_request", _direct(200, REAL_HTML))
    monkeypatch.setattr(shim, "ladder_fetch",
                        lambda *a, **k: pytest.fail("ladder must not run on a readable page"))
    got = shim.get_text("https://example.invalid/article",
                        headers={"User-Agent": "caller-ua", "Referer": "https://example.invalid/"})
    assert got["ok"] and got["via"] == "direct"
    assert got["fallback"] is None
    assert got["attempts"][0]["caller_headers"] is True


def test_thin_security_check_is_a_wall_and_reader_answers(monkeypatch):
    ladder = _ladder_ok()
    monkeypatch.setattr(shim, "_request", _direct(200, THIN_WALL))
    monkeypatch.setattr(shim, "ladder_fetch", ladder)
    got = shim.get_text("https://36kr.com/")
    assert got["ok"] and got["via"] == "jina_reader"
    assert got["direct_rejected_at"] == "security_check"
    assert got["fallback"]["via"] == "jina_reader"
    assert [a["via"] for a in got["fallback"]["attempts"]] == ["direct", "jina_reader"]
    assert shim.fallback_brief(got)["via"] == "jina_reader"


def test_accept_walls_suppresses_a_legitimate_keyword(monkeypatch):
    # `geetest` is one of the specific captcha markers the detector matches; a bare
    # "captcha" word no longer trips it (that leaked on zhihu's normal login UI).
    article = ("<html><body>" + "本文复盘 geetest 识别与反爬对抗的产业现状与法律边界。" * 12
               + "</body></html>")
    monkeypatch.setattr(shim, "_request", _direct(200, article))
    monkeypatch.setattr(shim, "ladder_fetch",
                        lambda *a, **k: pytest.fail("an accepted wall is not a wall"))
    # Without the declaration this page is a false positive; with it, it is just an article.
    assert shim.inspect_body(200, article.encode())[0].startswith("captcha")
    got = shim.get_text("https://example.invalid/geetest-industry", accept_walls=("captcha",))
    assert got["ok"] and got["via"] == "direct"
    assert got["walls"] == []


def test_http_200_json_error_envelope_counts_as_a_wall(monkeypatch):
    ladder = _ladder_ok(via="wayback", text='{"code":0,"data":{"ok":1}}' * 10)
    monkeypatch.setattr(shim, "_request", _direct(200, API_ERROR))
    monkeypatch.setattr(shim, "ladder_fetch", ladder)
    got = shim.get_text("https://api.bilibili.com/x/web-interface/search/type?keyword=ai")
    assert got["direct_rejected_at"] == "api_json_error"
    assert got["api"] is True
    assert ladder.calls[0]["use_jina"] is False, "markdown would destroy the JSON envelope"
    assert ladder.calls[0]["use_browser"] is False


def test_gzip_body_is_never_handed_to_a_text_ladder(monkeypatch):
    monkeypatch.setattr(shim, "_request", _direct(503, "", error="http_503"))
    monkeypatch.setattr(shim, "ladder_fetch",
                        lambda *a, **k: pytest.fail("a gzip body cannot ride a text ladder"))
    got = shim.get_text("https://example.invalid/sitemap.xml.gz")
    assert got["ok"] is False
    assert got["fallback"]["attempts"][0]["reason"] == "gzip_body_not_text_transportable"


def test_total_failure_keeps_every_attempt_instead_of_swallowing(monkeypatch):
    def failing_ladder(url, **kwargs):
        return {"ok": False, "via": None, "text": "", "attempts": [
            {"via": "direct", "ok": False},
            {"via": "jina_reader", "ok": False, "error": "Timeout"},
            {"via": "wayback", "ok": False, "reason": "NO_SNAPSHOT"}],
            "hint": "全部通道失败：记 snippet_only"}

    monkeypatch.setattr(shim, "_request", _direct(403, "<html>blocked</html>", error="http_403"))
    monkeypatch.setattr(shim, "ladder_fetch", failing_ladder)
    got = shim.get_text("https://example.invalid/walled")
    assert got["ok"] is False and got["via"] is None
    assert got["fallback"]["via"] is None
    assert [a["via"] for a in got["fallback"]["attempts"]] == ["direct", "jina_reader", "wayback"]
    assert "snippet_only" in got["hint"]
    assert got["attempts"][0]["via"] == "direct"


def test_structured_caller_gets_no_projection_rungs(monkeypatch):
    ladder = _ladder_ok(via="wayback", text="<html>archived shell</html>")
    monkeypatch.setattr(shim, "_request", _direct(412, "", error="http_412"))
    monkeypatch.setattr(shim, "ladder_fetch", ladder)
    got = shim.get_text("https://www.youtube.com/results?search_query=ai", want="html",
                        allow_jina=False)
    assert got["ok"] and got["via"] == "wayback"
    assert ladder.calls[0]["use_jina"] is False
    assert ladder.calls[0]["use_browser"] is False
    assert ladder.calls[0]["want"] == "html"


def test_inspect_body_is_the_single_shared_judgement():
    reason, walls, visible = shim.inspect_body(200, THIN_WALL.encode())
    assert reason == "security_check" and walls and visible < shim.THIN_BODY_CHARS
    reason, walls, _ = shim.inspect_body(200, REAL_HTML.encode())
    assert reason is None and walls == []
    reason, _, _ = shim.inspect_body(404, b"not found")
    assert reason == "http_404"
