"""Tests for egress reachability classification (unreachable vs blocked-by-platform)."""
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import research_egress_probe as ep  # noqa: E402


def test_visible_text_strips_markup():
    body = "<html><script>var a=1</script><style>.x{}</style><p>你好 世界</p></html>"
    assert ep._visible_text(body) == "你好 世界"


@pytest.mark.parametrize("body,expected", [
    ("系统正在进行安全检测，请稍候", "security_check"),
    ("请输入验证码 antip=web_sh2", "captcha"),
    ("Just a moment... __cf_chl", "cf_challenge"),
    ("Insufficient Balance", "quota"),
    ("请登录后查看", "login_wall"),
    ("198.18.1.96 is in a benchmarking range commonly used by proxy/VPN Fake-IP DNS", "ssrf_proxy"),
])
def test_detect_walls(body, expected):
    hits = ep.detect_walls(body)
    assert any(hit.startswith(expected) for hit in hits), hits


def test_no_wall_on_clean_page():
    assert ep.detect_walls("<html><body><article>正常的技术文章正文</article></body></html>") == []


def test_is_fake_ip():
    assert ep.is_fake_ip("198.18.1.119")
    assert ep.is_fake_ip("198.19.0.4")
    assert not ep.is_fake_ip("203.0.113.9")


def test_buckets_separate_network_from_platform(monkeypatch):
    fake = {
        "ua": {"reachable": True, "blocked_by_platform": False, "unreachable_from_here": False},
        "ub": {"reachable": False, "blocked_by_platform": True, "unreachable_from_here": False},
        "uc": {"reachable": False, "blocked_by_platform": False, "unreachable_from_here": True},
    }
    monkeypatch.setattr(ep, "probe_one", lambda url, timeout=8.0: fake[url])
    report = ep.probe_all({"a": "ua", "b": "ub", "c": "uc"})
    assert report["buckets"] == {
        "reachable": ["a"],
        "blocked_by_platform": ["b"],
        "unreachable_from_here": ["c"],
    }


def test_thin_body_200_is_walled_soft(monkeypatch):
    """36kr returns HTTP 200 with a 56-char security-check page: must not count as reachable."""
    class FakeResponse:
        status = 200

        def read(self, _n=None):
            return "<html><body>正在进行安全检测</body></html>".encode("utf-8")

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    class FakeSocket:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def version(self):
            return "TLSv1.3"

    monkeypatch.setattr(ep.socket, "getaddrinfo", lambda *a, **k: [(2, 1, 6, "", ("203.0.113.9", 443))])
    monkeypatch.setattr(ep.socket, "create_connection", lambda *a, **k: object())
    monkeypatch.setattr(ep.ssl, "create_default_context", lambda: type("C", (), {
        "wrap_socket": staticmethod(lambda sock, server_hostname=None: FakeSocket())})())
    monkeypatch.setattr(ep.urllib.request, "urlopen", lambda *a, **k: FakeResponse())
    result = ep.probe_one("https://36kr.com/", timeout=3)
    assert result["http_status"] == 200
    assert result["reachable"] is False
    assert result["blocked_by_platform"] is True
    assert result["reason"] == "security_check"


def test_dns_failure_is_unreachable(monkeypatch):
    def boom(*a, **k):
        raise OSError("no such host")

    monkeypatch.setattr(ep.socket, "getaddrinfo", boom)
    result = ep.probe_one("https://nonexistent.invalid/", timeout=2)
    assert result["unreachable_from_here"] is True
    assert result["reason"].startswith("DNS_FAIL")
