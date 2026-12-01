"""Unit tests for research_official_api.py (v2.0) with a mocked urllib opener."""
import email.message
import io
import json
import sys
import urllib.error
import urllib.parse
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import research_official_api as oa  # noqa: E402

YT_KEY = "AIzaSECRET-yt-key-1234567890"
R_ID, R_SECRET, R_TOKEN = "cid-SECRET-abc", "csecret-SECRET-xyz", "bearer-SECRET-tok"
X_TOKEN = "AAAA-SECRET-x-bearer"
SECRETS = [YT_KEY, R_ID, R_SECRET, R_TOKEN, X_TOKEN]


class FakeResp:
    def __init__(self, status, body, headers=None):
        self.status = status
        self._raw = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.headers = headers or {}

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
        self.calls.append({"url": url, "headers": dict(req.header_items()), "data": req.data,
                           "method": req.get_method()})
        status, body, headers = self.handler(url, req)
        if status >= 400:
            msg = email.message.Message()
            for k, v in (headers or {}).items():
                msg[k] = v
            raw = body if isinstance(body, bytes) else json.dumps(body).encode()
            raise urllib.error.HTTPError(url, status, "err", msg, io.BytesIO(raw))
        return FakeResp(status, body, headers)


def q(url):
    return {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlparse(url).query).items()}


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for names in oa.ENV.values():
        for n in names["required"] + names["optional"]:
            monkeypatch.delenv(n, raising=False)
    monkeypatch.setattr(oa, "SLEEP", lambda s: None)


def assert_no_secret(out: Path, stdout: str = ""):
    for p in out.rglob("*"):
        if p.is_file():
            text = p.read_text(encoding="utf-8", errors="replace")
            for s in SECRETS:
                assert s not in text, f"secret leaked into {p}"
    for s in SECRETS:
        assert s not in stdout


def run(argv, capsys):
    code = oa.main(argv)
    line = capsys.readouterr().out.strip().splitlines()[-1]
    return code, json.loads(line), line


def read_rows(out):
    return [json.loads(l) for l in (out / "comments.jsonl").read_text(encoding="utf-8").splitlines() if l]


# ---------------------------------------------------------------- YouTube
def yt_handler(url, req):
    p = q(url)
    assert p.get("key") == YT_KEY
    if "/videos" in url:
        return 200, {"items": [{"statistics": {"commentCount": "7"}}]}, {}
    if "/commentThreads" in url:
        def th(i, total, inline):
            return {"id": f"T{i}", "snippet": {"totalReplyCount": total, "topLevelComment": {
                "id": f"T{i}", "snippet": {"authorDisplayName": f"u{i}", "textOriginal": f"root {i}",
                                           "likeCount": i, "publishedAt": "2026-01-01T00:00:00Z",
                                           "authorChannelId": {"value": f"UC{i}"}}}},
                    "replies": {"comments": [{"id": f"T{i}.r{j}", "snippet": {"parentId": f"T{i}",
                                                                               "textOriginal": "r"}}
                                             for j in range(inline)]}}
        if not p.get("pageToken"):
            return 200, {"items": [th(1, 3, 1), th(2, 0, 0)], "nextPageToken": "P2"}, {}
        return 200, {"items": [th(3, 1, 1)]}, {}
    if "/comments" in url:
        assert p["parentId"] == "T1"
        if not p.get("pageToken"):
            return 200, {"items": [{"id": "T1.r0", "snippet": {"parentId": "T1"}},
                                   {"id": "T1.r1", "snippet": {"parentId": "T1"}}], "nextPageToken": "R2"}, {}
        return 200, {"items": [{"id": "T1.r2", "snippet": {"parentId": "T1"}}]}, {}
    raise AssertionError(url)


def test_youtube_pagination_reply_expansion_and_redaction(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("YOUTUBE_API_KEY", YT_KEY)
    fake = FakeOpener(yt_handler)
    monkeypatch.setattr(oa, "OPENER", fake)
    out = tmp_path / "yt"
    code, s, line = run(["youtube-comments", "--video", "https://youtu.be/abcdefghijk",
                         "--output-dir", str(out), "--send"], capsys)
    assert code == 0 and s["ok"] and s["sent"]
    assert s["access_mode"] == "official_api"
    assert s["roots"] == 3 and s["replies"] == 4 and s["unique_items"] == 7
    assert s["hint_total"] == 7 and s["complete"] is True and s["stop_reason"] == "exhausted"
    assert s["requests"] == 5  # videos + 2 thread pages + 2 reply pages (T3 inline already complete)
    rows = {r["id"]: r for r in read_rows(out)}
    assert rows["T1.r2"]["parent_id"] == "T1" and rows["T1.r2"]["root_id"] == "T1"
    assert rows["T1"]["reply_count"] == 3 and rows["T1"]["author_id"] == "UC1"
    manifest = json.loads((out / "raw" / "manifest.json").read_text(encoding="utf-8"))
    assert all(len(m["sha256"]) == 64 for m in manifest)
    assert all("<redacted>" in m["url"] for m in manifest)
    receipt = json.loads((out / "receipt.json").read_text(encoding="utf-8"))
    assert receipt["anonymous_coverage"] is False and receipt["env_presence"]["YOUTUBE_API_KEY"] is True
    assert_no_secret(out, line)


def test_youtube_max_pages_not_complete(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("YOUTUBE_API_KEY", YT_KEY)
    monkeypatch.setattr(oa, "OPENER", FakeOpener(yt_handler))
    out = tmp_path / "yt2"
    _, s, _ = run(["youtube-comments", "--video", "abcdefghijk", "--output-dir", str(out),
                   "--max-pages", "1", "--send"], capsys)
    assert s["complete"] is False and s["stop_reason"] == "max_pages"


def test_youtube_429_one_bounded_wait(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("YOUTUBE_API_KEY", YT_KEY)
    waits, state = [], {"n": 0}
    monkeypatch.setattr(oa, "SLEEP", waits.append)

    def h(url, req):
        if "/videos" in url:
            state["n"] += 1
            if state["n"] == 1:
                return 429, {"error": "slow"}, {"Retry-After": "999"}
        return yt_handler(url, req)
    monkeypatch.setattr(oa, "OPENER", FakeOpener(h))
    _, s, _ = run(["youtube-comments", "--video", "abcdefghijk", "--output-dir", str(tmp_path / "y"),
                   "--send"], capsys)
    assert waits == [oa.MAX_RETRY_WAIT] and s["complete"] is True

    state["n"] = 0
    monkeypatch.setattr(oa, "OPENER", FakeOpener(lambda u, r: (429, {}, {"Retry-After": "2"})))
    _, s2, _ = run(["youtube-comments", "--video", "abcdefghijk", "--output-dir", str(tmp_path / "y2"),
                    "--send"], capsys)
    assert s2["stop_reason"] == "rate_limited" and s2["requests"] == 2


# ---------------------------------------------------------------- Reddit
def t1(cid, parent, replies=None):
    return {"kind": "t1", "data": {"id": cid, "parent_id": parent, "author": "a" + cid, "body": "b",
                                   "score": 1, "created_utc": 1700000000, "author_fullname": "t2_" + cid,
                                   "replies": {"kind": "Listing", "data": {"children": replies}} if replies else ""}}


HIDDEN = [f"h{i:02d}" for i in range(45)]


def reddit_handler(drop=()):
    def h(url, req):
        if url.startswith(oa.REDDIT_TOKEN_URL):
            assert req.get_header("Authorization").startswith("Basic ")
            assert req.get_header("User-agent") == "script:drl-test:2.0 (by /u/tester)"
            return 200, {"access_token": R_TOKEN, "token_type": "bearer", "expires_in": 86400, "scope": "*"}, {}
        assert req.get_header("Authorization") == "bearer " + R_TOKEN
        p = q(url)
        if "/api/morechildren" in url:
            ids = p["children"].split(",")
            assert len(ids) <= 20 and p["link_id"] == "t3_abc123"
            things = [t1(i, "t1_c1") for i in ids if i not in drop]
            if "h00" in ids:
                things.append({"kind": "more", "data": {"id": "_", "children": [], "parent_id": "t1_h00",
                                                        "count": 0}})
            return 200, {"json": {"data": {"things": things}}}, {"x-ratelimit-remaining": "90"}
        if "/comments/abc123" in url and p.get("comment") == "h00":
            return 200, [{"data": {"children": []}},
                         {"data": {"children": [t1("h00", "t1_c1", [t1("deep1", "t1_h00")])]}}], {}
        if "/comments/abc123" in url:
            assert p["limit"] == "500"
            post = {"kind": "Listing", "data": {"children": [{"kind": "t3", "data": {"num_comments": 49}}]}}
            more = {"kind": "more", "data": {"id": "m1", "children": HIDDEN, "count": 45, "parent_id": "t1_c1"}}
            return 200, [post, {"data": {"children": [t1("c1", "t3_abc123", [t1("c2", "t1_c1")]), more]}}], {}
        raise AssertionError(url)
    return h


def set_reddit_env(monkeypatch):
    monkeypatch.setenv("REDDIT_CLIENT_ID", R_ID)
    monkeypatch.setenv("REDDIT_CLIENT_SECRET", R_SECRET)
    monkeypatch.setenv("REDDIT_USER_AGENT", "script:drl-test:2.0 (by /u/tester)")


def test_reddit_morechildren_batching_and_continue(tmp_path, monkeypatch, capsys):
    set_reddit_env(monkeypatch)
    fake = FakeOpener(reddit_handler())
    monkeypatch.setattr(oa, "OPENER", fake)
    out = tmp_path / "rd"
    code, s, line = run(["reddit-thread", "--url", "https://www.reddit.com/r/x/comments/abc123/title/",
                         "--output-dir", str(out), "--send"], capsys)
    assert code == 0 and s["complete"] is True, s
    mc = [c for c in fake.calls if "/api/morechildren" in c["url"]]
    assert [len(q(c["url"])["children"].split(",")) for c in mc] == [20, 20, 5]
    assert any("comment=h00" in c["url"] for c in fake.calls)
    rows = {r["id"]: r for r in read_rows(out)}
    assert len(rows) == 2 + 45 + 1 and s["unique_items"] == 48 and s["hint_total"] == 49
    assert rows["deep1"]["parent_id"] == "h00" and rows["deep1"]["root_id"] == "c1"
    assert rows["c1"]["parent_id"] is None and rows["c1"]["reply_count"] == 46
    receipt = json.loads((out / "receipt.json").read_text(encoding="utf-8"))
    assert receipt["oauth_grant"] == "client_credentials"
    assert_no_secret(out, line)


def test_reddit_requested_not_returned_is_incomplete(tmp_path, monkeypatch, capsys):
    set_reddit_env(monkeypatch)
    monkeypatch.setattr(oa, "OPENER", FakeOpener(reddit_handler(drop={"h44"})))
    out = tmp_path / "rd2"
    _, s, _ = run(["reddit-thread", "--url", "abc123", "--output-dir", str(out), "--send"], capsys)
    assert s["complete"] is False and "not returned" in s["complete_basis"]
    assert json.loads((out / "receipt.json").read_text(encoding="utf-8"))["requested_not_returned"] == ["h44"]


# ---------------------------------------------------------------- X
def x_handler(n_pages=5, created="2099-01-01T00:00:00.000Z"):
    def h(url, req):
        assert req.get_header("Authorization") == "Bearer " + X_TOKEN
        p = q(url)
        if "/2/tweets/search/recent" in url:
            k = int(p["max_results"])
            page = int((p.get("next_token") or "t0")[1:])
            data = [{"id": f"{page}{i:03d}", "text": "r", "author_id": f"u{i}", "conversation_id": "100",
                     "referenced_tweets": [{"type": "replied_to", "id": "100"}],
                     "public_metrics": {"like_count": 0, "reply_count": 0}} for i in range(k)]
            meta = {"next_token": f"t{page + 1}"} if page + 1 < n_pages else {}
            return 200, {"data": data, "includes": {"users": [{"id": f"u{i}", "username": f"n{i}"}
                                                             for i in range(k)]}, "meta": meta}, {}
        if "/2/tweets/100" in url:
            return 200, {"data": {"id": "100", "conversation_id": "100", "author_id": "u0", "text": "root",
                                  "created_at": created, "public_metrics": {"reply_count": 30}},
                         "includes": {"users": [{"id": "u0", "username": "rootuser"}]}}, {}
        raise AssertionError(url)
    return h


def test_x_budget_guard_stops_before_exceeding(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("X_BEARER_TOKEN", X_TOKEN)
    fake = FakeOpener(x_handler())
    monkeypatch.setattr(oa, "OPENER", fake)
    out = tmp_path / "x"
    code, s, line = run(["x-conversation", "--tweet", "https://x.com/a/status/100", "--output-dir", str(out),
                         "--max-usd", "0.30", "--send"], capsys)
    searches = [c for c in fake.calls if "search/recent" in c["url"]]
    assert [q(c["url"])["max_results"] for c in searches] == ["19"]
    assert s["stop_reason"] == "budget_exhausted" and s["complete"] is False
    assert s["est_cost_usd"] <= 0.30 + 1e-9 and s["requests"] == 2
    assert s["roots"] == 1 and s["replies"] == 19
    assert_no_secret(out, line)


def test_x_conversation_complete_when_exhausted_in_window(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("X_BEARER_TOKEN", X_TOKEN)
    monkeypatch.setattr(oa, "OPENER", FakeOpener(x_handler(n_pages=2)))
    _, s, _ = run(["x-conversation", "--tweet", "100", "--output-dir", str(tmp_path / "x2"),
                   "--max-usd", "10", "--send"], capsys)
    assert s["complete"] is True and s["unique_items"] == 201 and s["hint_total"] == 30


def test_x_old_conversation_marks_7_day_boundary(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("X_BEARER_TOKEN", X_TOKEN)
    monkeypatch.setattr(oa, "OPENER", FakeOpener(x_handler(n_pages=1, created="2020-01-01T00:00:00Z")))
    out = tmp_path / "x3"
    _, s, _ = run(["x-conversation", "--tweet", "100", "--output-dir", str(out), "--max-usd", "10",
                   "--send"], capsys)
    assert s["complete"] is False and "7-day" in s["complete_basis"]
    assert "7 days" in json.loads((out / "receipt.json").read_text(encoding="utf-8"))["boundary"]


def test_x_requires_max_usd(tmp_path, monkeypatch):
    monkeypatch.setenv("X_BEARER_TOKEN", X_TOKEN)
    with pytest.raises(SystemExit):
        oa.main(["x-search", "--query", "foo", "--output-dir", str(tmp_path / "xs"), "--send"])


# ---------------------------------------------------------------- plan / no-send
class Boom:
    def open(self, *a, **k):
        raise AssertionError("network used in plan mode")


def test_plan_has_no_network_and_reports_presence(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(oa, "OPENER", Boom())
    monkeypatch.setenv("X_BEARER_TOKEN", X_TOKEN)
    code, p, line = run(["plan", "--platform", "x", "--target", "https://x.com/a/status/123",
                         "--expected-items", "1000"], capsys)
    assert code == 0 and p["network"] is False and p["ready"] is True
    assert p["env_presence"] == {"X_BEARER_TOKEN": True} and X_TOKEN not in line
    assert p["estimate"]["est_cost_usd_worst_case"] == 15.0
    _, p2, _ = run(["plan", "--platform", "reddit", "--target", "https://redd.it/abc123"], capsys)
    assert p2["ready"] is False and "REDDIT_CLIENT_ID" in p2["missing_env"]
    assert any("2026-10-31" in b for b in p2["boundaries"])
    _, s, _ = run(["youtube-comments", "--video", "abcdefghijk", "--output-dir", str(tmp_path / "p")], capsys)
    assert s["sent"] is False and s["stop_reason"] == "plan_only"


def test_send_without_keys_makes_no_request(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(oa, "OPENER", Boom())
    code, s, _ = run(["reddit-thread", "--url", "abc123", "--output-dir", str(tmp_path / "nk"), "--send"], capsys)
    assert code == 2 and s["ok"] is False and s["stop_reason"] == "missing_env" and s["requests"] == 0
