"""Offline Tencent fixtures; exercise the CLI, urllib request and AWR receipts together."""
import io
import json
import urllib.request

import pytest

import research_xueqiu as stock


@pytest.fixture
def transport(monkeypatch):
    calls, replies = [], []

    def send(handler, request):
        assert request.get_method() == "GET"
        assert not {k.lower() for k, _ in request.header_items()} & {
            "cookie", "authorization", "proxy-authorization"}
        calls.append((request.full_url, request.timeout))
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        code, body = reply if isinstance(reply, tuple) else (200, reply)
        response = io.BytesIO(body)
        response.code, response.msg = code, "test"
        response.info = lambda: {"location": "https://example.invalid/login"}
        return response

    def forbidden(*args, **kwargs):
        pytest.fail("unexpected Xueqiu bootstrap or fallback")

    monkeypatch.setattr(stock, "bootstrap_token", forbidden)
    monkeypatch.setattr(stock, "get_json", forbidden)
    monkeypatch.setattr(urllib.request.HTTPSHandler, "https_open", send)
    monkeypatch.setattr(urllib.request.HTTPHandler, "http_open", forbidden)
    return calls, replies


def invoke(tmp_path, *args, exit_code=0):
    assert stock.main([*args, "--output-dir", str(tmp_path), "--timeout", "6.5"]) == exit_code
    result = json.loads((tmp_path / "result.json").read_text(encoding="utf-8"))
    assert result == json.loads((tmp_path / "run-summary.json").read_text(encoding="utf-8"))
    assert result["via"] == "tencent" and result["access_mode"] == "anonymous"
    assert result["token_bootstrapped"] is result["complete"] is False
    assert result["rows_returned"] == len(result["items"])
    for item in result["items"]:
        assert all(item[key] for key in ("id", "title", "text", "kind", "url"))
        assert item["url"] == "https://xueqiu.com/S/" + item["id"]
    return result


def quote(code="600519", name="贵州茅台"):
    fields = ["1", name, code, "123.45", "122.45", "123"] + [""] * 24
    fields.extend(["20261231150000", "1.00", "0.82", "124", "122"])
    return ('v_test="' + "~".join(fields) + '";\n').encode("gbk")


def test_default_quote_uses_url_only_to_extract_security(tmp_path, transport):
    calls, replies = transport
    replies.append(quote())
    result = invoke(tmp_path, "--url", "https://xueqiu.com/S/SH600519?ref=ignore#quote")
    assert calls == [("https://qt.gtimg.cn/q=sh600519", 6.5)]
    assert result["status"] == "ok" and result["stop_reason"] is None
    item, = result["items"]
    assert item["id"] == "SH600519" and item["kind"] == "quote"
    assert json.loads(item["text"]) == item["raw"] == {
        "name": "贵州茅台", "symbol": "SH600519", "current": "123.45", "last_close": "122.45",
        "open": "123", "time": "20261231150000", "chg": "1.00", "percent": "0.82",
        "high": "124", "low": "122"}


def test_symbol_batch_keeps_suffix_and_stops_on_boundary(tmp_path, transport):
    calls, replies = transport
    replies.extend([quote("BRK.B.N", "Berkshire"), (429, b"")])
    result = invoke(tmp_path, "--mode", "quote", "--symbol", "BRK.B,HK700,600519")
    assert [url for url, _ in calls] == ["https://qt.gtimg.cn/q=usBRK.B", "https://qt.gtimg.cn/q=hk00700"]
    assert result["items"][0]["id"] == "BRK.B" and result["stop_reason"] == "RATE_LIMITED"


@pytest.mark.parametrize("mode", [[], ["--mode", "search"]])
def test_search_utf8_and_json_escapes(tmp_path, transport, mode):
    calls, replies = transport
    replies.append(r'v_hint="bad^sh~600519~\u8d35\u5dde\u8305\u53f0~gzmt~GP^us~AAPL.OQ~Apple^hk~00700~腾讯";'.encode())
    result = invoke(tmp_path, *mode, "--query", "茅台&", "--limit", "2")
    assert calls == [("https://smartbox.gtimg.cn/s3/?v=2&q=%E8%8C%85%E5%8F%B0%26&t=all", 6.5)]
    assert [row["id"] for row in result["items"]] == ["SH600519", "AAPL"]
    assert result["items"][0]["kind"] == "stock"
    assert result["items"][0]["raw"] == {"symbol": "SH600519", "name": "贵州茅台", "market": "sh", "type": "GP"}


@pytest.mark.parametrize("symbol,expected", [
    ("920123", "bj920123"), ("430123", "bj430123"), ("600519", "sh600519"),
    ("000001", "sz000001"), ("00700", "hk00700"), ("aapl", "usAAPL")])
def test_symbol_conversion(symbol, expected):
    assert stock._tencent_code(symbol) == expected


@pytest.mark.parametrize("reply,reason", [
    ((401, b""), "LOGIN_REQUIRED"), ((403, b""), "ACCESS_DENIED"), ((429, b""), "RATE_LIMITED"),
    ((302, b""), "HTTP_302"), (b"<html>captcha</html>", "PLATFORM_BLOCKED"),
    (b"<html>login</html>", "LOGIN_REQUIRED"), (TimeoutError(), "TIMEOUT"),
    (b'v_hint="N";', "EMPTY"), (b"invalid", "UPSTREAM_BROKEN")])
def test_search_errors_are_terminal(tmp_path, transport, reply, reason):
    calls, replies = transport
    replies.append(reply)
    result = invoke(tmp_path, "--query", "stock", exit_code=2)
    assert len(calls) == 1
    assert result["stop_reason"] == reason and not result["items"]
    assert result["status"] == ("empty" if reason == "EMPTY" else "error")


@pytest.mark.parametrize("args", [
    ["--url", "https://xueqiu.com.evil.invalid/S/600519"], ["--url", "https://xueqiu.com/1/2"],
    ["--symbol", "600519,bad/"], ["--query", " "], ["--query", "stock", "--limit", "0"],
    ["--query", "stock", "--proxy", "http://user:pass@example.invalid:8443"]])
def test_invalid_input_never_opens_network(tmp_path, transport, args):
    result = invoke(tmp_path, *args, exit_code=2)
    assert not transport[0] and result["stop_reason"] == "BAD_INPUT"


@pytest.mark.parametrize("reply,reason", [(b'v_pv_none_match="1";', "NOT_FOUND"),
                                          (quote("600000"), "UPSTREAM_BROKEN")])
def test_missing_or_mismatched_quote(tmp_path, transport, reply, reason):
    calls, replies = transport
    replies.append(reply)
    result = invoke(tmp_path, "--symbol", "600519", exit_code=2)
    # Tencent failure falls through to the Sina mirror; both exits are recorded.
    assert len(calls) == 2 and result["stop_reason"] == reason and not result["items"]


@pytest.mark.parametrize("mode,payload,kind", [
    ("hot_posts", {"items": [{"id": 123, "text": "test"}]}, "post"),
    ("hot_stocks", {"data": {"items": [{"code": "000001"}]}}, "stock")])
def test_legacy_modes_remain_separate(tmp_path, transport, monkeypatch, mode, payload, kind):
    monkeypatch.setattr(stock, "bootstrap_token", lambda *a: "")
    monkeypatch.setattr(stock, "get_json", lambda *a, **kw: (200, payload, None))
    assert stock.main(["--mode", mode, "--output-dir", str(tmp_path)]) == 0
    result = json.loads((tmp_path / "result.json").read_text(encoding="utf-8"))
    assert result["via"] == "xueqiu" and result["items"][0]["kind"] == kind
    assert not transport[0]
