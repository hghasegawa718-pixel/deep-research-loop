"""Offline behavior checks for the Baidu site: 微信公众号 search fallback."""
import importlib.util
import json
from pathlib import Path

SCRIPT = _paths.find_script(Path(__file__).resolve().parents[1] / "scripts", "research_wechat_search_baidu.py")


def load():
    spec = importlib.util.spec_from_file_location("wx_baidu", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SEARCH = b"""<html><div class="result"><h3><a href="http://baidu.com/link?url=abc">First article</a></h3>
<div class="cos-row"><div>2026-01-01 snippet one</div></div></div>
<div class="result"><h3><a href="http://baidu.com/link?url=def">Second article</a></h3>
<div class="cos-row"><div>2026-01-02 snippet two</div></div></div></html>"""
ARTICLE = b"""<html><body><div id="js_content"><p>body text</p><p>more text</p></div></body></html>"""


class Response:
    def __init__(self, url, body, status=200):
        self.url = url
        self.content = body
        self.status_code = status
        self.encoding = None


class Session:
    def get(self, url, headers=None, timeout=None, allow_redirects=False):
        if "baidu.com/s?" in url:
            return Response(url, SEARCH)
        if url.endswith("abc"):
            return Response("https://mp.weixin.qq.com/s?__biz=one", ARTICLE)
        return Response("https://example.com/not-wechat", ARTICLE)


def test_parse_and_resolve(tmp_path, monkeypatch):
    module = load()
    monkeypatch.setattr(module.requests, "Session", Session)
    out = tmp_path / "out"
    rc = module.run(type("Args", (), {
        "query": "AI", "pages": 1, "resolve": 2, "timeout": 5, "output_dir": str(out),
    })())
    assert rc == 0
    result = json.loads((out / "wechat-search-baidu-result.json").read_text(encoding="utf-8"))
    assert result["results_returned"] == 2 and result["resolved_articles"] == 1
    assert result["articles_with_body"] == 1
    assert result["complete"] is False and result["cookies_read"] is False
    assert result["captcha_solved"] is False and result["login_required"] is False
    assert any(row["kind"] == "search" and row["sha256"] for row in result["receipts"])
    assert any(row["kind"] == "article" and row["sha256"] for row in result["receipts"])
    assert result["results"][0]["body_chars"] > 0
    assert result["results"][1]["resolved"] is False


def test_query_and_marker_guards(tmp_path):
    module = load()
    try:
        module.run(type("Args", (), {
            "query": "  ", "pages": 1, "resolve": 0, "timeout": 5, "output_dir": str(tmp_path / "x"),
        })())
    except ValueError as exc:
        assert str(exc) == "query_required"
    else:
        raise AssertionError("empty query accepted")
    out = tmp_path / "out"
    out.mkdir()
    (out / "wechat-search-baidu-result.json").write_text("{}", encoding="utf-8")
    try:
        module.run(type("Args", (), {
            "query": "AI", "pages": 1, "resolve": 0, "timeout": 5, "output_dir": str(out),
        })())
    except FileExistsError as exc:
        assert str(exc) == "result_exists"
    else:
        raise AssertionError("existing result overwritten")


def test_verification_page_is_reported(tmp_path, monkeypatch):
    module = load()

    class BlockedSession:
        def get(self, url, headers=None, timeout=None, allow_redirects=False):
            return Response(url, "<html><body>百度安全验证</body></html>".encode("utf-8"))

    monkeypatch.setattr(module.requests, "Session", BlockedSession)
    out = tmp_path / "blocked"
    rc = module.run(type("Args", (), {
        "query": "AI", "pages": 3, "resolve": 0, "timeout": 5, "output_dir": str(out),
    })())
    assert rc == 1
    result = json.loads((out / "wechat-search-baidu-result.json").read_text(encoding="utf-8"))
    assert result["status"] == "blocked"
    assert result["blocked_pages"] == [1]
    assert result["results_returned"] == 0 and result["complete"] is False
    assert result["receipts"][0]["kind"] == "blocked"
