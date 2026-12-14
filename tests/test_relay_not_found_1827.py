"""A relay answering 200 with the target's not-found page is a miss, not a read.

Measured before the fix: a 404 URL came back `ok=True via=cors_proxy chars=263`, because the
relay's own 200 was taken as the target's status and 263 cleared THIN_BODY_CHARS (150).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import research_fetch_fallback as ff  # noqa: E402


def _force_relays_only(monkeypatch):
    monkeypatch.setattr(ff, "CORS_PROXIES", ("https://relay.test/?u={url}",))
    monkeypatch.setattr(ff, "detect_walls", lambda text: [])


def test_short_not_found_page_from_relay_is_rejected(monkeypatch):
    """The gap is 150..1200 chars: below 150 the old thin-body check already rejected it."""
    _force_relays_only(monkeypatch)
    # ~300 visible chars, over THIN_BODY_CHARS (150) but still an error page.
    filler = "Please check the address and try again. " * 7
    body = f"<html><body><h1>404 Not Found</h1><p>{filler}</p></body></html>".encode()

    def fake_request(url, timeout, referer=None, proxy=None):
        if "relay.test" in url:
            return 200, body, None
        return 404, b"", None

    monkeypatch.setattr(ff, "_request", fake_request)

    result = ff.fetch("https://target.test/gone", timeout=5, use_jina=False,
                      use_wayback=False, use_cors=True, use_browser=False)

    assert result["ok"] is False, "a relay-served 404 page must not count as a read"
    relays = [a for a in result["attempts"] if a.get("via") == "cors_proxy"]
    assert relays, "the relay rung should be recorded"
    assert any(a.get("reason") == "relay_served_not_found_page" for a in relays), relays


def test_real_content_from_relay_still_passes(monkeypatch):
    _force_relays_only(monkeypatch)
    body = ("<html><body><h1>Export controls</h1><p>" + "Advanced computing rules. " * 80
            + "</p></body></html>").encode()

    def fake_request(url, timeout, referer=None, proxy=None):
        if "relay.test" in url:
            return 200, body, None
        return 403, b"", None

    monkeypatch.setattr(ff, "_request", fake_request)

    result = ff.fetch("https://target.test/real", timeout=5, use_jina=False,
                      use_wayback=False, use_cors=True, use_browser=False)

    assert result["ok"] is True
    assert result["via"] == "cors_proxy"
    assert "Advanced computing" in result["text"]


def test_long_body_mentioning_404_is_not_flagged(monkeypatch):
    """A real article that talks about 404s must survive the wording check."""
    _force_relays_only(monkeypatch)
    body = ("<html><body><h1>Why 404 pages matter</h1><p>"
            + "A 404 Not Found response is standard. " * 60 + "</p></body></html>").encode()

    def fake_request(url, timeout, referer=None, proxy=None):
        if "relay.test" in url:
            return 200, body, None
        return 403, b"", None

    monkeypatch.setattr(ff, "_request", fake_request)

    result = ff.fetch("https://target.test/article", timeout=5, use_jina=False,
                      use_wayback=False, use_cors=True, use_browser=False)

    assert result["ok"] is True, "long bodies are exempt from the not-found wording check"
    assert result["via"] == "cors_proxy"
