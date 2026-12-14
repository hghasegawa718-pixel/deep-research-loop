"""Tests for Retry-After parsing and the bounded wait it produces."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import research_fetch_fallback as ff  # noqa: E402

BODY = ("<html><body><h1>Rules</h1><p>" + "Advanced computing export controls. " * 40
        + "</p></body></html>").encode()


def test_delta_seconds_is_parsed():
    assert ff._parse_retry_after("60") == 60.0
    assert ff._parse_retry_after(" 0 ") == 0.0


def test_http_date_is_parsed_into_seconds():
    value = "Wed, 21 Oct 2015 07:28:00 GMT"   # long past
    parsed = ff._parse_retry_after(value)
    assert parsed is not None and parsed == 0.0, parsed


def test_garbage_and_empty_return_none():
    for value in ("", None, "soon", "next tuesday"):
        assert ff._parse_retry_after(value) is None, value


def test_retry_waits_the_header_amount_not_the_default(monkeypatch):
    monkeypatch.setattr(ff, "RATE_LIMIT_BACKOFF_SECONDS", 2.0)
    slept = []

    import time as real_time
    monkeypatch.setattr(real_time, "sleep", lambda s: slept.append(s))

    calls = []

    def fake_request(url, timeout, referer=None, proxy=None):
        calls.append(url)
        if len(calls) == 1:
            return 429, b"slow down", None, {"retry-after": "7"}
        return 200, BODY, None, {}

    monkeypatch.setattr(ff, "_request", fake_request)

    result = ff.fetch("https://target.test/rule", timeout=5, use_jina=False,
                      use_wayback=False, use_cors=False, use_browser=False)

    assert result["ok"] is True
    assert slept == [7.0], slept
    direct = [a for a in result["attempts"] if a.get("via") == "direct"][0]
    assert direct.get("retry_wait_seconds") == 7.0
    assert direct.get("retried_after_429") is True


def test_wait_is_capped(monkeypatch):
    slept = []

    import time as real_time
    monkeypatch.setattr(real_time, "sleep", lambda s: slept.append(s))

    def fake_request(url, timeout, referer=None, proxy=None):
        return 429, b"", None, {"retry-after": "3600"}

    monkeypatch.setattr(ff, "_request", fake_request)
    ff.fetch("https://target.test/rule", timeout=5, use_jina=False,
             use_wayback=False, use_cors=False, use_browser=False)

    assert slept == [ff.RATE_LIMIT_MAX_WAIT_SECONDS], slept


def test_missing_header_falls_back_to_the_constant(monkeypatch):
    monkeypatch.setattr(ff, "RATE_LIMIT_BACKOFF_SECONDS", 2.0)
    slept = []

    import time as real_time
    monkeypatch.setattr(real_time, "sleep", lambda s: slept.append(s))

    def fake_request(url, timeout, referer=None, proxy=None):
        return 429, b"", None, {}

    monkeypatch.setattr(ff, "_request", fake_request)
    ff.fetch("https://target.test/rule", timeout=5, use_jina=False,
             use_wayback=False, use_cors=False, use_browser=False)
    assert slept == [2.0], slept


def test_three_tuple_test_doubles_still_work(monkeypatch):
    """Older monkeypatched doubles return three values; unpacking must tolerate them."""
    monkeypatch.setattr(ff, "RATE_LIMIT_BACKOFF_SECONDS", 0.0)

    def fake_request(url, timeout, referer=None, proxy=None):
        return 200, BODY, None

    monkeypatch.setattr(ff, "_request", fake_request)
    result = ff.fetch("https://target.test/rule", timeout=5, use_jina=False,
                      use_wayback=False, use_cors=False, use_browser=False)
    assert result["ok"] is True
    assert result["via"] == "direct"
