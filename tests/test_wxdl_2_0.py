"""Unit tests for research_wechat_channels_wxdl.py (v2.0) with a mocked urllib opener."""
import io
import json
import sys
import urllib.error
import urllib.parse
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import research_wechat_channels_wxdl as wx  # noqa: E402


class FakeResp:
    def __init__(self, body, status=200):
        self.status = status
        self._raw = json.dumps(body, ensure_ascii=False).encode("utf-8")

    def read(self):
        return self._raw

    def getcode(self):
        return self.status


class FakeOpener:
    def __init__(self, handler):
        self.handler = handler
        self.calls = []

    def open(self, req, timeout=None):
        url = req.full_url
        self.calls.append(url)
        body = self.handler(url, {k: v[0] for k, v in urllib.parse.parse_qs(
            urllib.parse.urlparse(url).query, keep_blank_values=True).items()})
        if body is None:
            raise urllib.error.URLError("refused")
        return FakeResp(body)


def envelope(page):
    """ltaoo/wx_channels_download: {code,msg,data:{errCode,errMsg,data:{...}}}."""
    return {"code": 0, "msg": "ok", "data": {"errCode": 0, "errMsg": "ok", "data": page, "payload": {}}}


def c(cid, n=0, inline=()):
    return {"commentId": cid, "nickname": "nick" + cid, "username": "v2_" + cid + "@finder",
            "content": "text " + cid, "createtime": "1776442446", "likeCount": 3,
            "expandCommentCount": n, "levelTwoComment": list(inline), "replyCommentId": "0",
            "authorContact": {"nickname": "nick" + cid}, "ipRegionInfo": {"regionText": "Shaanxi"}}


def ltaoo_handler(url, p):
    if url.endswith("/api/status"):
        return {"code": 0, "data": {"version": "260.1.0"}}
    if url.endswith("/api/channels/status"):
        return {"code": 0, "data": {"available": True}}
    assert p["oid"] == "OID1"
    if p.get("comment_id"):
        assert p["comment_id"] == "A"
        if not p["next_marker"]:
            return envelope({"commentInfo": [c("A.1"), c("A.2")], "lastBuffer": "RB2", "downContinueFlag": 1})
        return envelope({"commentInfo": [c("A.3")], "lastBuffer": "", "downContinueFlag": 0})
    assert p["nid"] == "NID1"
    if not p["next_marker"]:
        return envelope({"commentInfo": [c("A", 3, [c("A.1")]), c("B")], "countInfo": {"commentCount": 6},
                         "lastBuffer": "M2", "downContinueFlag": 1})
    assert p["next_marker"] == "M2"
    return envelope({"commentInfo": [c("C")], "countInfo": {"commentCount": 6}, "lastBuffer": "M3",
                     "downContinueFlag": 0})


def run(argv, capsys):
    code = wx.main(argv)
    return code, json.loads(capsys.readouterr().out.strip().splitlines()[-1])


def rows(out):
    return {r["id"]: r for r in (json.loads(l) for l in (out / "comments.jsonl").read_text(
        encoding="utf-8").splitlines() if l)}


def test_roots_paging_and_reply_expansion_complete(tmp_path, monkeypatch, capsys):
    fake = FakeOpener(ltaoo_handler)
    monkeypatch.setattr(wx, "OPENER", fake)
    out = tmp_path / "w"
    code, s = run(["comments", "--oid", "OID1", "--nid", "NID1", "--base", "http://127.0.0.1:2022",
                   "--output-dir", str(out), "--with-replies"], capsys)
    assert code == 0 and s["access_mode"] == "user_client_bridge"
    assert s["roots"] == 3 and s["replies"] == 3 and s["complete"] is True, s
    assert s["hint_total"] == 6 and s["hint_gap"] == 0
    r = rows(out)
    assert r["A.3"]["parent_id"] == "A" and r["A"]["reply_count"] == 3 and r["A"]["author"] == "nickA"
    assert r["A"]["created_at"].startswith("2026-")
    man = json.loads((out / "raw" / "manifest.json").read_text(encoding="utf-8"))
    assert len(man) == 4 and all(len(m["sha256"]) == 64 for m in man)
    rec = json.loads((out / "receipt.json").read_text(encoding="utf-8"))
    assert rec["anonymous_coverage"] is False and "github.com/ltaoo" in json.dumps(rec["sources"])


def test_without_replies_is_incomplete(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(wx, "OPENER", FakeOpener(ltaoo_handler))
    out = tmp_path / "w2"
    _, s = run(["comments", "--oid", "OID1", "--nid", "NID1", "--base", "http://127.0.0.1:2022",
                "--output-dir", str(out)], capsys)
    assert s["complete"] is False and s["roots"] == 3 and s["replies"] == 1
    assert json.loads((out / "receipt.json").read_text(encoding="utf-8"))["reply_gaps"][0]["root"] == "A"


def test_field_variants_snake_case_flat_envelope(tmp_path, monkeypatch, capsys):
    def h(url, p):
        if p.get("comment_id"):
            # reply page echoes the root with nested children
            return {"code": 0, "data": {"comment_info": [{"comment_id": "R", "replies": [
                {"comment_id": "R.1", "text": "x", "nick_name": "n"},
                {"comment_id": "R.2", "text": "y"}]}], "has_more": False}}
        if not p.get("next_marker"):
            return {"code": 0, "data": {"comment_info": [{"comment_id": "R", "text": "root",
                                                           "nick_name": "nn", "reply_count": 2,
                                                           "create_time": 1776442446000}],
                                        "last_buffer": "X", "has_more": "true",
                                        "count_info": {"comment_count": 4}}}
        return {"code": 0, "data": {"comments": [{"id": "S", "content": "s"}], "next_marker": "",
                                    "has_more": 0}}
    monkeypatch.setattr(wx, "OPENER", FakeOpener(h))
    out = tmp_path / "w3"
    _, s = run(["comments", "--feed-url", "https://channels.weixin.qq.com/web/pages/feed?oid=O&nid=N",
                "--base", "http://127.0.0.1:2026", "--output-dir", str(out), "--with-replies"], capsys)
    r = rows(out)
    assert set(r) == {"R", "R.1", "R.2", "S"} and s["complete"] is True, s
    assert r["R"]["author"] == "nn" and r["R"]["created_at"].startswith("2026-") and s["hint_total"] == 4


def test_service_error_envelope(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(wx, "OPENER", FakeOpener(
        lambda u, p: {"code": 400, "msg": "请先初始化客户端 socket 连接", "data": {}}))
    code, s = run(["comments", "--oid", "O", "--nid", "N", "--base", "http://127.0.0.1:2022",
                   "--output-dir", str(tmp_path / "e")], capsys)
    assert code == 2 and s["ok"] is False and "code=400" in s["stop_reason"] and s["complete"] is False


def test_marker_loop_guard(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(wx, "OPENER", FakeOpener(lambda u, p: envelope(
        {"commentInfo": [c("Z")], "lastBuffer": "SAME", "downContinueFlag": 1})))
    _, s = run(["comments", "--oid", "O", "--nid", "N", "--base", "http://127.0.0.1:2022",
                "--output-dir", str(tmp_path / "l")], capsys)
    assert s["complete"] is False and s["stop_reason"] == "marker_loop" and s["requests"] <= 3


def test_probe_up_and_down(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(wx, "OPENER", FakeOpener(ltaoo_handler))
    _, s = run(["probe", "--base", "http://127.0.0.1:2022"], capsys)
    assert s["service_up"] and s["ready"] and s["results"][0]["version"] == "260.1.0"
    monkeypatch.setattr(wx, "OPENER", FakeOpener(lambda u, p: None))
    _, s2 = run(["probe", "--output-dir", str(tmp_path)], capsys)
    assert s2["service_up"] is False and s2["ready"] is False and len(s2["results"]) == 2
    assert (tmp_path / "wxdl-probe.json").is_file()


def test_refuses_non_local_base(tmp_path):
    with pytest.raises(SystemExit):
        wx.main(["comments", "--oid", "O", "--nid", "N", "--base", "http://example.com:2022",
                 "--output-dir", str(tmp_path / "n")])


def test_setup_guide_performs_nothing(capsys):
    assert wx.main(["setup-guide"]) == 0
    out = capsys.readouterr().out
    assert "performed_setup\": false" in out and "根证书" in out
