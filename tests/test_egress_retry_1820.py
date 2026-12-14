"""Direct-failure -> proxy retry: egress discovery, the retry itself, and its limits.

The measured fact these tests pin down (2026-12, this host):

    direct  rsshub.ktachibana.party  -> URLError SSL: UNEXPECTED_EOF_WHILE_READING
    via 7890 rsshub.ktachibana.party -> HTTP 429

so a TLS EOF on the direct attempt must not be recorded as "platform blocked" before the
same URL has been tried on the proxy — and an HTTP answer (403/429/503) must never be
retried on another exit.

Nothing here opens a socket: the discovery probes and both openers are monkeypatched.
The conftest turns the retry off globally; this module opts back in per test.
"""
import socket
import ssl
import sys
import urllib.error
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import research_egress as eg  # noqa: E402
import research_egress_probe as ep  # noqa: E402
import research_fetch_fallback as ff  # noqa: E402
import research_fetch_shim as shim  # noqa: E402

REAL_HTML = ("<html><body><article>" + "这是一篇真实的技术文章正文，包含足够多的可见字符。" * 12
             + "</article></body></html>")
THIN_WALL = "<html><body><p>正在进行安全检测，请稍候</p></body></html>"

SSL_EOF = ("URLError: <urlopen error [SSL: UNEXPECTED_EOF_WHILE_READING] "
           "EOF occurred in violation of protocol (_ssl.c:1006)>")


@pytest.fixture(autouse=True)
def _egress_enabled(monkeypatch):
    """Re-enable the retry this module is testing, and drop the cached discovery."""
    monkeypatch.delenv("DRL_NO_EGRESS_RETRY", raising=False)
    monkeypatch.delenv("AWR_NO_EGRESS_RETRY", raising=False)
    eg.reset_detect_cache()
    yield
    eg.reset_detect_cache()


def _no_ports(monkeypatch):
    monkeypatch.setattr(eg, "port_open", lambda *a, **k: False)


class _Response:
    def __init__(self, status=200, body=REAL_HTML):
        self.status = status
        self._body = body.encode("utf-8")
        self.headers = {"Content-Type": "text/html; charset=utf-8"}

    def read(self, _n=None):
        return self._body

    def geturl(self):
        return "https://target.example/"

    def getcode(self):
        return self.status

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class _Opener:
    """Fake opener: records the proxy it was built for and answers/raises per rule."""

    def __init__(self, proxy, behaviour, calls):
        self.proxy = proxy
        self.behaviour = behaviour
        self.calls = calls

    def open(self, request, timeout=None, **_kwargs):
        self.calls.append({"proxy": self.proxy, "url": request.full_url, "timeout": timeout})
        outcome = self.behaviour(len(self.calls), self.proxy)
        if isinstance(outcome, BaseException):
            raise outcome
        return _Response(*outcome)


def _patch_opener(monkeypatch, behaviour):
    calls: list[dict] = []

    def factory(proxy=None):
        return _Opener(proxy, behaviour, calls)

    monkeypatch.setattr(eg, "_opener", factory)
    return calls


# --------------------------------------------------------------- proxy discovery

def test_detection_order_explicit_then_env_then_wininet_then_ports(monkeypatch):
    """explicit > env > wininet > port probe > none — measured, not assumed."""
    # explicit always wins, even with everything else present
    monkeypatch.setenv("HTTPS_PROXY", "http://127.0.0.1:7891")
    monkeypatch.setattr(eg, "wininet_proxy", lambda: "http://127.0.0.1:10809")
    monkeypatch.setattr(eg, "port_open", lambda *a, **k: True)
    assert eg.detect_proxy("127.0.0.1:9999") == {"proxy": "http://127.0.0.1:9999",
                                                  "source": "explicit"}
    # ... and an unusable explicit value never degrades into "no proxy at all"
    assert eg.detect_proxy("http://")["source"] == "env"

    assert eg.detect_proxy() == {"proxy": "http://127.0.0.1:7891", "source": "env"}

    monkeypatch.delenv("HTTPS_PROXY")
    eg.reset_detect_cache()
    assert eg.detect_proxy() == {"proxy": "http://127.0.0.1:10809", "source": "wininet"}

    monkeypatch.setattr(eg, "wininet_proxy", lambda: "")
    eg.reset_detect_cache()
    # A VPN switches the Windows system proxy on, which changes the discovery source from
    # port:7890 to wininet. Pin wininet off so the assertion tests the port path itself.
    assert eg.detect_proxy(use_env=False, use_wininet=False) == {
        "proxy": "http://127.0.0.1:7890", "source": "port:7890"}

    monkeypatch.setattr(eg, "port_open", lambda *a, **k: False)
    eg.reset_detect_cache()
    assert eg.detect_proxy() == {"proxy": "", "source": "none"}


def test_env_variants_are_all_honoured(monkeypatch):
    _no_ports(monkeypatch)
    monkeypatch.setattr(eg, "wininet_proxy", lambda: "")
    for key in ("https_proxy", "ALL_PROXY", "all_proxy"):
        for other in ("HTTPS_PROXY", "https_proxy", "ALL_PROXY", "all_proxy"):
            monkeypatch.delenv(other, raising=False)
        monkeypatch.setenv(key, "http://127.0.0.1:7891")
        eg.reset_detect_cache()
        assert eg.detect_proxy() == {"proxy": "http://127.0.0.1:7891", "source": "env"}, key


def test_wininet_is_ignored_while_the_system_proxy_is_disabled(monkeypatch):
    """ProxyEnable=0 with a stale ProxyServer value is the common state; do not trust it."""
    _no_ports(monkeypatch)
    for key in ("HTTPS_PROXY", "https_proxy", "ALL_PROXY", "all_proxy"):
        monkeypatch.delenv(key, raising=False)
    if eg.os.name != "nt":
        pytest.skip("Windows Internet Settings only")
    import winreg

    real_open = winreg.OpenKey
    real_query = winreg.QueryValueEx

    def fake_query(key, name, *args):
        if name == "ProxyEnable":
            return 0, 4
        return "127.0.0.1:7890", 1

    monkeypatch.setattr(winreg, "OpenKey", lambda *a, **k: real_open(*a, **k))
    monkeypatch.setattr(winreg, "QueryValueEx", fake_query)
    eg.reset_detect_cache()
    assert eg.detect_proxy()["proxy"] == ""      # disabled -> never used


def test_port_probe_stops_at_the_first_listening_port(monkeypatch):
    seen = []

    def fake_open(host, port, timeout=0.3):
        seen.append((host, port, timeout))
        return port == 10809

    monkeypatch.setattr(eg, "port_open", fake_open)
    assert eg.port_proxy() == ("http://127.0.0.1:10809", "port:10809")
    assert [row[1] for row in seen] == [7890, 7891, 10809]


def test_detection_is_cached_but_refresh_forces_a_new_sweep(monkeypatch):
    calls = []

    def fake_open(host, port, timeout=0.3):
        calls.append(port)
        return True

    monkeypatch.setattr(eg, "port_open", fake_open)
    # A running VPN sets env vars AND the Windows system proxy; either short-circuits port
    # discovery. Blank both so the port sweep -- and the cache around it -- is what is
    # measured here. (restricted mode deliberately skips the cache.)
    monkeypatch.setattr(eg, "wininet_proxy", lambda: "")
    for key in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy"):
        monkeypatch.delenv(key, raising=False)
    eg.detect_proxy(refresh=True)
    first = len(calls)
    eg.detect_proxy()
    assert len(calls) == first, "a host property must not be re-probed per request"
    eg.detect_proxy(refresh=True)
    assert len(calls) > first


# --------------------------------------------------------------------- probing

def _patch_probe_transport(monkeypatch, *, direct_error=SSL_EOF):
    """DNS/TCP/TLS succeed; the direct HTTP attempt dies with that transport error."""
    monkeypatch.setattr(ep.socket, "getaddrinfo",
                        lambda *a, **k: [(2, 1, 6, "", ("203.0.113.9", 443))])
    monkeypatch.setattr(ep.socket, "create_connection", lambda *a, **k: object())

    class _Tls:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def version(self):
            return "TLSv1.3"

    monkeypatch.setattr(ep.ssl, "create_default_context", lambda: type("C", (), {
        "wrap_socket": staticmethod(lambda sock, server_hostname=None: _Tls())})())

    def failing_urlopen(*_a, **_k):
        raise urllib.error.URLError("[SSL: UNEXPECTED_EOF_WHILE_READING] "
                                    "EOF occurred in violation of protocol (_ssl.c:1006)")

    monkeypatch.setattr(ep.urllib.request, "urlopen", failing_urlopen)


def test_probe_one_ssl_eof_then_proxy_ok_is_an_egress_problem(monkeypatch):
    _patch_probe_transport(monkeypatch)
    monkeypatch.setattr(eg, "port_open", lambda *a, **k: True)
    calls = _patch_opener(monkeypatch, lambda n, proxy: (200, REAL_HTML))

    result = ep.probe_one("https://rsshub.example/instagram/user/cristiano", timeout=3)

    assert result["egress_used"] == "proxy:7890"
    # The source depends on the host: with a VPN running Windows sets the system proxy and
    # wininet wins over port discovery. Both mean "a local proxy was found".
    assert result["proxy_source"] in ("port:7890", "wininet", "env", "explicit")
    assert "UNEXPECTED_EOF" in (result["direct_error"] or "")
    assert result["reachable"] is True
    assert result["unreachable_from_here"] is False
    assert result["blocked_by_platform"] is False
    assert result["reason"] == "DIRECT_SSL_EOF_PROXY_OK"
    assert result["http_status"] == 200
    assert calls and calls[0]["proxy"] == "http://127.0.0.1:7890"


def test_probe_one_proxy_429_is_a_platform_verdict_not_a_network_one(monkeypatch):
    _patch_probe_transport(monkeypatch)
    monkeypatch.setattr(eg, "port_open", lambda *a, **k: True)
    _patch_opener(monkeypatch, lambda n, proxy: (429, THIN_WALL))

    result = ep.probe_one("https://rsshub.example/", timeout=3)

    assert result["egress_used"] == "proxy:7890"
    assert result["blocked_by_platform"] is True
    assert result["reason"] == "DIRECT_SSL_EOF_HTTP_429"
    assert result["unreachable_from_here"] is False


def test_probe_one_is_still_unreachable_when_the_proxy_fails_too(monkeypatch):
    _patch_probe_transport(monkeypatch)
    monkeypatch.setattr(eg, "port_open", lambda *a, **k: True)
    calls = _patch_opener(monkeypatch, lambda n, proxy: RuntimeError("proxy dead"))

    result = ep.probe_one("https://rsshub.example/", timeout=3)

    assert result["unreachable_from_here"] is True
    assert result["reason"] == "DIRECT_SSL_EOF_PROXY_FAIL"
    assert result["egress_used"] == "direct"
    assert "UNEXPECTED_EOF" in (result["direct_error"] or "")
    assert len(result["egress_attempts"]) == 2, "direct + proxy must both be recorded"


def test_probe_one_does_not_retry_a_server_side_403(monkeypatch):
    """An HTTP answer is a platform verdict: another exit would not change it."""
    monkeypatch.setattr(ep.socket, "getaddrinfo",
                        lambda *a, **k: [(2, 1, 6, "", ("203.0.113.9", 443))])
    monkeypatch.setattr(ep.socket, "create_connection", lambda *a, **k: object())
    monkeypatch.setattr(ep.ssl, "create_default_context", lambda: type("C", (), {
        "wrap_socket": staticmethod(lambda sock, server_hostname=None: type("T", (), {
            "__enter__": lambda self: self, "__exit__": lambda self, *a: False,
            "version": lambda self: "TLSv1.3"})())})())
    monkeypatch.setattr(ep.urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(
        urllib.error.HTTPError("https://blocked.example/", 403, "Forbidden", {}, None)))
    calls = _patch_opener(monkeypatch, lambda n, proxy: (200, REAL_HTML))

    result = ep.probe_one("https://blocked.example/", timeout=3)

    assert result["http_status"] == 403
    assert result["blocked_by_platform"] is True
    assert result["reason"] == "HTTP_403"
    assert result["egress_used"] == "direct"
    assert calls == [], "a 403 must never be retried on another exit"


def test_probe_one_honours_the_environment_switch(monkeypatch):
    _patch_probe_transport(monkeypatch)
    monkeypatch.setattr(eg, "port_open", lambda *a, **k: True)
    calls = _patch_opener(monkeypatch, lambda n, proxy: (200, REAL_HTML))
    monkeypatch.setenv("DRL_NO_EGRESS_RETRY", "1")

    result = ep.probe_one("https://rsshub.example/", timeout=3)

    assert result["unreachable_from_here"] is True
    assert result["reason"] == "FETCH_FAIL: URLError"
    assert result["egress_used"] == "direct"
    assert result["retry_skipped"] == "disabled"
    assert calls == []


# ---------------------------------------------------------------- fetch ladder

def _ff_fake(monkeypatch, *, proxy_result, direct_result=(None, b"", SSL_EOF)):
    seen = []

    def fake(url, timeout, referer=None, proxy=None):
        seen.append(proxy)
        return proxy_result if proxy else direct_result

    monkeypatch.setattr(ff, "_request", fake)
    return seen


def test_fetch_retries_a_dead_direct_on_the_proxy_and_keeps_both_attempts(monkeypatch):
    monkeypatch.setattr(eg, "port_open", lambda *a, **k: True)
    seen = _ff_fake(monkeypatch, proxy_result=(200, REAL_HTML.encode("utf-8"), "https://x/"))

    result = ff.fetch("https://rsshub.example/instagram/user/cristiano",
                      use_jina=False, use_wayback=False, use_cors=False, use_browser=False)

    assert result["ok"] is True
    assert result["via"] == "direct_via_proxy"
    assert result["egress_used"] == "proxy:7890"
    assert "UNEXPECTED_EOF" in (result["direct_error"] or "")
    assert [a["via"] for a in result["attempts"]] == ["direct", "direct_via_proxy"]
    assert result["attempts"][1]["egress"] == "proxy:7890"
    assert seen == [None, "http://127.0.0.1:7890"]


def test_fetch_keeps_both_attempts_when_the_proxy_fails_too(monkeypatch):
    monkeypatch.setattr(eg, "port_open", lambda *a, **k: True)
    _ff_fake(monkeypatch, proxy_result=(None, b"", "TimeoutError: The read operation timed out"))

    result = ff.fetch("https://rsshub.example/",
                      use_jina=False, use_wayback=False, use_cors=False, use_browser=False)

    assert result["ok"] is False
    assert result["egress_used"] == "direct"
    assert [a["via"] for a in result["attempts"]] == ["direct", "direct_via_proxy"]
    assert result["attempts"][1]["ok"] is False
    assert "UNEXPECTED_EOF" in (result["direct_error"] or "")


def test_fetch_does_not_switch_egress_on_a_4xx_or_5xx(monkeypatch):
    """A platform verdict never triggers an exit switch (a bounded same-exit retry may)."""
    monkeypatch.setattr(eg, "port_open", lambda *a, **k: pytest.fail("no discovery on a 429"))
    seen = _ff_fake(monkeypatch, proxy_result=(200, REAL_HTML.encode(), "u"),
                    direct_result=(429, THIN_WALL.encode("utf-8"), None))

    result = ff.fetch("https://walled.example/",
                      use_jina=False, use_wayback=False, use_cors=False, use_browser=False)

    assert "direct_via_proxy" not in [a["via"] for a in result["attempts"]]
    # A 429 is retried once, but always on the same exit: every attempt records proxy=None.
    assert all(entry is None for entry in seen), seen
    assert len(seen) == 2, "one bounded retry, no egress switch"
    direct = [a for a in result["attempts"] if a.get("via") == "direct"][0]
    assert direct.get("retried_after_429") is True
    assert result["ok"] is False
    assert result["direct_status"] == 429


def test_fetch_explicit_proxy_is_never_overridden(monkeypatch):
    monkeypatch.setattr(eg, "port_open", lambda *a, **k: pytest.fail("explicit pin must not discover"))
    seen = _ff_fake(monkeypatch, proxy_result=(200, REAL_HTML.encode(), "u"))

    result = ff.fetch("https://rsshub.example/", proxy="http://127.0.0.1:9999",
                      use_jina=False, use_wayback=False, use_cors=False, use_browser=False)

    assert seen == [None, "http://127.0.0.1:9999"]
    assert result["egress_used"] == "proxy:9999"
    assert result["ok"] is True


def test_fetch_retry_switch_off(monkeypatch):
    monkeypatch.setattr(eg, "port_open", lambda *a, **k: pytest.fail("switch off must not discover"))
    seen = _ff_fake(monkeypatch, proxy_result=(200, REAL_HTML.encode(), "u"))
    monkeypatch.setenv("DRL_NO_EGRESS_RETRY", "1")

    result = ff.fetch("https://rsshub.example/",
                      use_jina=False, use_wayback=False, use_cors=False, use_browser=False)

    assert seen == [None]
    assert [a["via"] for a in result["attempts"]][:2] == ["direct", "direct_via_proxy"]
    assert result["attempts"][1]["reason"] == "egress_retry_skipped"
    assert result["ok"] is False


# ------------------------------------------------------------------- the shim

def _shim_fake(monkeypatch, *, proxy_status=200, proxy_body=REAL_HTML):
    rows = []

    def fake(url, timeout, headers, proxy, method, data, max_bytes):
        rows.append({"proxy": proxy, "headers": dict(headers or {})})
        if proxy is None:
            return {"status": None, "raw": b"",
                    "final_url": url, "error": SSL_EOF, "truncated": False}
        body = proxy_body.encode("utf-8") if isinstance(proxy_body, str) else proxy_body
        return {"status": proxy_status, "raw": body, "final_url": url,
                "error": None if proxy_status == 200 else f"http_{proxy_status}",
                "truncated": False}

    monkeypatch.setattr(shim, "_request", fake)
    return rows


def test_shim_replays_the_caller_request_through_the_proxy(monkeypatch):
    monkeypatch.setattr(eg, "port_open", lambda *a, **k: True)
    rows = _shim_fake(monkeypatch)
    monkeypatch.setattr(shim, "ladder_fetch", lambda *a, **k: pytest.fail("no ladder needed"))

    got = shim.get_text("https://rsshub.example/x",
                        headers={"User-Agent": "caller-ua", "Referer": "https://rsshub.example/"})

    assert got["ok"] is True
    assert got["via"] == "direct_via_proxy"
    assert got["egress_used"] == "proxy:7890"
    assert "UNEXPECTED_EOF" in (got["direct_error"] or "")
    assert [a["via"] for a in got["attempts"]] == ["direct", "direct_via_proxy"]
    assert rows[1]["proxy"] == "http://127.0.0.1:7890"
    assert rows[1]["headers"]["User-Agent"] == "caller-ua", "caller semantics must survive"


def test_shim_explicit_proxy_does_not_add_a_second_one(monkeypatch):
    monkeypatch.setattr(eg, "port_open", lambda *a, **k: pytest.fail("explicit pin must not discover"))
    rows = []

    def fake(url, timeout, headers, proxy, method, data, max_bytes):
        rows.append({"proxy": proxy})
        return {"status": None, "raw": b"", "final_url": url,
                "error": SSL_EOF if proxy is None else "TimeoutError: timed out",
                "truncated": False}

    monkeypatch.setattr(shim, "_request", fake)
    monkeypatch.setattr(shim, "ladder_fetch",
                        lambda *a, **k: {"ok": False, "via": None, "text": "",
                                         "attempts": [{"via": "direct", "ok": False}]})

    got = shim.get_text("https://rsshub.example/x", proxy="http://127.0.0.1:9999")

    assert [row["proxy"] for row in rows] == ["http://127.0.0.1:9999"]
    assert got["ok"] is False
    assert got["egress_used"] == "direct"
    assert got["fallback"]["ladder_proxy"] == "http://127.0.0.1:9999"


def test_shim_passes_the_discovered_proxy_down_the_ladder(monkeypatch):
    monkeypatch.setattr(eg, "port_open", lambda *a, **k: True)
    _shim_fake(monkeypatch, proxy_status=429, proxy_body=THIN_WALL)
    calls = []

    def ladder(url, **kwargs):
        calls.append(kwargs)
        return {"ok": False, "via": None, "text": "", "attempts": [{"via": "jina_reader"}]}

    monkeypatch.setattr(shim, "ladder_fetch", ladder)

    got = shim.get_text("https://rsshub.example/x")

    assert got["ok"] is False
    assert calls and calls[0]["proxy"] == "http://127.0.0.1:7890"
    assert got["attempts"][1]["http_status"] == 429
    assert got["egress_used"] == "proxy:7890"


def test_shim_retry_switch_off(monkeypatch):
    monkeypatch.setattr(eg, "port_open", lambda *a, **k: pytest.fail("switch off must not discover"))
    rows = _shim_fake(monkeypatch)
    monkeypatch.setattr(shim, "ladder_fetch",
                        lambda *a, **k: {"ok": False, "via": None, "text": "",
                                         "attempts": [{"via": "direct", "ok": False}]})
    monkeypatch.setenv("DRL_NO_EGRESS_RETRY", "1")

    got = shim.get_text("https://rsshub.example/x")

    assert [row["proxy"] for row in rows] == [None]
    assert got["egress_used"] == "direct"


# ------------------------------------------------------------- shared policy bits

@pytest.mark.parametrize("message,kind", [
    ("URLError: [SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol", "ssl_eof"),
    ("ConnectionResetError: [WinError 10054] 远程主机强迫关闭了一个现有的连接", "reset"),
    ("TimeoutError: The read operation timed out", "timeout"),
    ("URLError: [Errno 11001] getaddrinfo failed", "dns"),
    ("SSLError: CERTIFICATE_VERIFY_FAILED", "ssl"),
    ("ConnectionRefusedError: [WinError 10061]", "refused"),
    ("", ""),
])
def test_error_classification(message, kind):
    assert eg.classify_error(message) == kind


def test_only_transport_failures_are_retryable():
    assert eg.should_retry("ssl_eof") and eg.should_retry("reset") and eg.should_retry("dns")
    assert not eg.should_retry("http")        # the peer answered
    assert not eg.should_retry("refused")     # nothing listens here; that is local
    assert eg.should_retry("ssl", retry_on=("eof",)) is False
    assert eg.should_retry("unknown") is True, "an unclassified socket death still deserves one retry"


def test_open_with_egress_never_retries_an_answered_http_status(monkeypatch):
    calls = _patch_opener(monkeypatch, lambda n, proxy: (503, THIN_WALL))

    got = eg.open_with_egress("https://x.example/", timeout=3)

    assert got["status"] == 503
    assert got["egress"] == "direct"
    assert got["retry_skipped"] == "direct_answered_http"
    assert len(calls) == 1


def test_open_with_egress_reports_no_proxy_found(monkeypatch):
    _no_ports(monkeypatch)
    monkeypatch.setattr(eg, "wininet_proxy", lambda: "")
    for key in ("HTTPS_PROXY", "https_proxy", "ALL_PROXY", "all_proxy"):
        monkeypatch.delenv(key, raising=False)
    _patch_opener(monkeypatch, lambda n, proxy: urllib.error.URLError("timed out"))

    got = eg.open_with_egress("https://x.example/", timeout=3)

    assert got["retry_skipped"] == "no_proxy_found"
    assert got["egress"] == "direct"
    assert len(got["attempts"]) == 1


def test_describe_reports_the_policy(monkeypatch):
    _no_ports(monkeypatch)
    monkeypatch.setattr(eg, "wininet_proxy", lambda: "")
    monkeypatch.delenv("HTTPS_PROXY", raising=False)
    report = eg.describe({"proxy": "", "source": "none"})
    assert report["retry_enabled"] is True
    assert report["proxy_source"] == "none"
    assert report["known_ports"][0] == 7890
    assert report["retry_on"] == list(eg.DEFAULT_RETRY_ON)
