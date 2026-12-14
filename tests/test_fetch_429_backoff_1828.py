"""The generic ladder now waits out one 429, matching the specialised modules."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import research_fetch_fallback as ff  # noqa: E402

BODY = ("<html><body><h1>Rules</h1><p>" + "Advanced computing export controls. " * 40
        + "</p></body></html>").encode()


def test_a_429_is_retried_once_and_the_second_answer_wins(monkeypatch):
    monkeypatch.setattr(ff, "RATE_LIMIT_BACKOFF_SECONDS", 0.0)
    calls = []

    def fake_request(url, timeout, referer=None, proxy=None):
        calls.append(url)
        if len(calls) == 1:
            return 429, b"Too Many Requests", None
        return 200, BODY, None

    monkeypatch.setattr(ff, "_request", fake_request)

    result = ff.fetch("https://target.test/rule", timeout=5, use_jina=False,
                      use_wayback=False, use_cors=False, use_browser=False)

    assert result["ok"] is True
    assert result["via"] == "direct"
    assert len(calls) == 2, "exactly one retry"
    direct = [a for a in result["attempts"] if a.get("via") == "direct"][0]
    assert direct["http_status"] == 200
    assert direct.get("retried_after_429") is True


def test_a_persistent_429_still_fails_after_one_retry(monkeypatch):
    monkeypatch.setattr(ff, "RATE_LIMIT_BACKOFF_SECONDS", 0.0)
    calls = []

    def fake_request(url, timeout, referer=None, proxy=None):
        calls.append(url)
        return 429, b"Too Many Requests", None

    monkeypatch.setattr(ff, "_request", fake_request)

    result = ff.fetch("https://target.test/rule", timeout=5, use_jina=False,
                      use_wayback=False, use_cors=False, use_browser=False)

    assert result["ok"] is False
    assert len(calls) == 2, "one retry, not an unbounded loop"
    direct = [a for a in result["attempts"] if a.get("via") == "direct"][0]
    assert direct["reason"] == "http_429"
    assert direct.get("retried_after_429") is True


def test_backoff_zero_disables_the_retry(monkeypatch):
    monkeypatch.setattr(ff, "RATE_LIMIT_BACKOFF_SECONDS", 0.0)
    counted = {"n": 0}

    def fake_request(url, timeout, referer=None, proxy=None):
        counted["n"] += 1
        return (429, b"Too Many Requests", None)

    monkeypatch.setattr(ff, "_request", fake_request)
    ff.fetch("https://target.test/rule", timeout=5, use_jina=False,
             use_wayback=False, use_cors=False, use_browser=False)
    assert counted["n"] == 2, "0 disables the sleep, not the single retry"


def test_non_429_is_not_retried(monkeypatch):
    monkeypatch.setattr(ff, "RATE_LIMIT_BACKOFF_SECONDS", 0.0)
    counted = {"n": 0}

    def fake_request(url, timeout, referer=None, proxy=None):
        counted["n"] += 1
        return (403, b"Forbidden", None)

    monkeypatch.setattr(ff, "_request", fake_request)
    result = ff.fetch("https://target.test/rule", timeout=5, use_jina=False,
                      use_wayback=False, use_cors=False, use_browser=False)
    assert result["ok"] is False
    assert counted["n"] == 1, "403 is a platform verdict, not a rate limit"
