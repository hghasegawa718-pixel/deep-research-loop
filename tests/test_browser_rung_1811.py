"""Tests for the browser rung and the `prefer=price` quality gate."""
import json
import sys
import types
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import research_fetch_fallback as ff  # noqa: E402
import research_browser_render as br  # noqa: E402

SPA_HTML = '<html><body><div id="root"></div><script>console.log(1)</script></body></html>'
PRICE_HTML = "<html><body><p>会员低至 ￥5.99 / 月</p>" + ("内容" * 120) + "</body></html>"


def _fake_browser(monkeypatch, text="团队会员低至￥0.08/秒，年卡4.2折", ok=True):
    calls = {}

    def fake_render(url, **kwargs):
        calls["url"] = url
        calls["kwargs"] = kwargs
        return {"ok": ok, "via": "browser_render", "text": text, "prices": ["0.08"],
                "final_url": url, "title": "t", "ms": 1234, "engine": "playwright"}

    module = types.SimpleNamespace(render=fake_render)
    monkeypatch.setitem(sys.modules, "research_browser_render", module)
    return calls


def test_spa_shell_triggers_browser(monkeypatch):
    monkeypatch.setattr(ff, "_request", lambda url, timeout, referer=None: (200, SPA_HTML.encode(), url))
    monkeypatch.setattr(ff, "fetch_reader", lambda *a, **k: {"status": "failed", "error": "x"})
    monkeypatch.setattr(ff, "wayback", lambda *a, **k: {"ok": False, "reason": "NO_SNAPSHOT"})
    calls = _fake_browser(monkeypatch)
    result = ff.fetch("https://spa.invalid/pricing", use_cors=False)
    assert result["ok"] and result["via"] == "browser_render"
    assert calls["url"] == "https://spa.invalid/pricing"
    assert calls["kwargs"]["block_assets"] is False


def test_prefer_price_rejects_priceless_mirror(monkeypatch):
    monkeypatch.setattr(ff, "_request", lambda url, timeout, referer=None: (200, SPA_HTML.encode(), url))
    monkeypatch.setattr(ff, "fetch_reader",
                        lambda *a, **k: {"status": "ok", "text": "营销外壳" * 200,
                                         "reader": "https://r.jina.ai/"})
    monkeypatch.setattr(ff, "wayback", lambda *a, **k: {"ok": False, "reason": "NO_SNAPSHOT"})
    calls = _fake_browser(monkeypatch)
    result = ff.fetch("https://spa.invalid/pricing", use_cors=False, prefer="price")
    assert result["via"] == "browser_render"
    jina = [a for a in result["attempts"] if a["via"] == "jina_reader"][0]
    assert jina["ok"] is False and jina["reason"] == "no_prices_in_mirror_text"
    assert calls["url"]


def test_prefer_text_accepts_mirror(monkeypatch):
    monkeypatch.setattr(ff, "_request", lambda url, timeout, referer=None: (200, SPA_HTML.encode(), url))
    monkeypatch.setattr(ff, "fetch_reader",
                        lambda *a, **k: {"status": "ok", "text": "正文" * 200, "reader": "r"})
    monkeypatch.setattr(ff, "browser_render", lambda *a, **k: pytest.fail("browser must not run"),
                        raising=False)
    monkeypatch.setitem(sys.modules, "research_browser_render",
                        types.SimpleNamespace(render=lambda *a, **k: pytest.fail("no browser")))
    result = ff.fetch("https://spa.invalid/x", use_cors=False)
    assert result["via"] == "jina_reader"


def test_wayback_with_prices_passes_price_gate(monkeypatch):
    monkeypatch.setattr(ff, "_request", lambda url, timeout, referer=None: (200, SPA_HTML.encode(), url))
    monkeypatch.setattr(ff, "fetch_reader", lambda *a, **k: {"status": "failed", "error": "x"})
    monkeypatch.setattr(ff, "wayback",
                        lambda *a, **k: {"ok": True, "snapshot": "snap", "text": PRICE_HTML})
    _fake_browser(monkeypatch)
    result = ff.fetch("https://spa.invalid/pricing", use_cors=False, prefer="price")
    assert result["via"] == "wayback"
    assert "5.99" in (result.get("prices") or [])


def test_network_failure_does_not_render(monkeypatch):
    monkeypatch.setattr(ff, "_request", lambda url, timeout, referer=None: (None, b"", "DNS_FAIL: gaierror"))
    monkeypatch.setattr(ff, "fetch_reader", lambda *a, **k: {"status": "failed", "error": "x"})
    monkeypatch.setattr(ff, "wayback", lambda *a, **k: {"ok": False, "reason": "NO_SNAPSHOT"})
    monkeypatch.setitem(sys.modules, "research_browser_render",
                        types.SimpleNamespace(render=lambda *a, **k: pytest.fail("must not render")))
    result = ff.fetch("https://dead.invalid/", use_cors=False)
    assert result["ok"] is False
    assert all(a["via"] != "browser_render" for a in result["attempts"])


def test_browser_off_disables_rung(monkeypatch):
    monkeypatch.setattr(ff, "_request", lambda url, timeout, referer=None: (200, SPA_HTML.encode(), url))
    monkeypatch.setattr(ff, "fetch_reader", lambda *a, **k: {"status": "failed", "error": "x"})
    monkeypatch.setattr(ff, "wayback", lambda *a, **k: {"ok": False, "reason": "NO_SNAPSHOT"})
    monkeypatch.setitem(sys.modules, "research_browser_render",
                        types.SimpleNamespace(render=lambda *a, **k: pytest.fail("must not render")))
    result = ff.fetch("https://spa.invalid/x", use_cors=False, use_browser=False)
    assert result["ok"] is False


# ---------------------------------------------------------------------------
# renderer helpers
# ---------------------------------------------------------------------------

def test_extract_prices_shapes():
    text = '会员低至 ￥5.99 / 月 {"price": 69, "originalPrice": "588"} 每天 0.08 元/秒 6.05万积分'
    prices = br.extract_prices(text)
    assert "5.99" in prices
    assert "69" in prices
    assert "588" in prices
    assert "0.08" in prices


def test_extract_prices_skips_zero():
    assert br.extract_prices('"price": 0, ￥0, 0 元') == []


def test_browser_available_reports_stack():
    report = br.browser_available()
    assert set(report) >= {"playwright", "patchright", "chromium"}
    assert isinstance(report["playwright"], bool)


def test_render_reports_missing_stack(monkeypatch):
    """Without playwright the renderer must degrade to a reason, not raise."""
    import builtins

    real_import = builtins.__import__

    def deny(name, *args, **kwargs):
        if name.startswith(("playwright", "patchright")):
            raise ImportError("denied for test")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", deny)
    result = br.render("https://example.invalid/")
    assert result["ok"] is False
    assert result["reason"] == "browser_stack_missing"

def test_render_can_return_cookies_for_a_js_challenge():
    """A JS challenge (mafengwo: 202 + /<token>/probe.js) is passed by *running* the script;
    the renderer must be able to hand back what it set, but only when asked."""
    import inspect
    signature = inspect.signature(br.render)
    assert "return_cookies" in signature.parameters
    assert signature.parameters["return_cookies"].default is False, (
        "cookie values must be opt-in; the default envelope stays name-only")


def test_render_reports_cookie_names_by_default():
    """Every render reports cookie *names* (safe to log) and hides values unless asked."""
    import inspect as _inspect

    body = _inspect.getsource(br.render)
    assert '"cookie_names"' in body
    assert 'if return_cookies else {}' in body