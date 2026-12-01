"""Offline unit tests for the 2.0 authorized-session layer (no network, no browser)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))

import authorized_recipes as R  # noqa: E402
import research_authorized_browser as B  # noqa: E402

FX = SKILL / "tests" / "fixtures" / "authorized"


def docs(name):
    return R.load_json_docs((FX / name).read_text(encoding="utf-8"))


def parse(platform, name, url, page_url=None, post_data=None, html=None):
    recipe = R.get_recipe(platform)
    d = [] if html else docs(name)
    return R.parse_payload(recipe, d, {"url": url, "page_url": page_url or url, "post_data": post_data,
                                       "html": (FX / name).read_text(encoding="utf-8") if html else None})


def by_id(res):
    return {r["id"]: r for r in res["rows"]}


def assert_rows_shape(res, platform):
    assert res["rows"], "expected rows"
    for r in R.finalize_rows(res["rows"]):
        assert set(R.ROW_FIELDS) <= set(r)
        assert r["platform"] == platform
        assert r["id"]
        assert r["root_id"]


# ---------------------------------------------------------------- parsers

def test_xiaohongshu_page_and_sub():
    res = parse("xiaohongshu", "xiaohongshu_page.json", "https://edith.xiaohongshu.com/api/sns/web/v2/comment/page?note_id=n1&xsec_token=AAA")
    assert_rows_shape(res, "xiaohongshu")
    m = by_id(res)
    assert m["c1"]["parent_id"] is None and m["c1"]["reply_count"] == 2 and m["c1"]["like_count"] == 12
    assert m["c1r1"]["parent_id"] == "c1" and m["c1r1"]["root_id"] == "c1"
    assert m["c1"]["created_at"].startswith("2024-05-18")
    assert res["end"] is True and res["kind"] == "comments"
    assert "xsec_token=%5BREDACTED%5D" in m["c1"]["source_url"] or "[REDACTED]" in m["c1"]["source_url"]
    sub = parse("xiaohongshu", "xiaohongshu_sub.json", "https://edith.xiaohongshu.com/api/sns/web/v2/comment/sub/page?note_id=n1&root_comment_id=c1&num=10")
    s = by_id(sub)
    assert s["c1r2"]["parent_id"] == "c1r1" and s["c1r2"]["root_id"] == "c1"
    assert s["c1r3"]["parent_id"] == "c1"
    assert sub["kind"] == "replies" and sub["end"] is None


def test_xiaohongshu_feed_hint():
    recipe = R.get_recipe("xhs")
    body = [{"data": {"items": [{"note_card": {"interact_info": {"comment_count": "1.5万"}}}]}}]
    res = R.parse_payload(recipe, body, {"url": "https://edith.xiaohongshu.com/api/sns/web/v1/feed"})
    assert res["hint"] == 15000 and res["hint_approx"] is True and res["kind"] == "hint"


def test_weibo_build_and_child():
    res = parse("weibo", "weibo_build.json", "https://weibo.com/ajax/statuses/buildComments?is_reload=1&id=99&is_show_bulletin=2&flow=0&count=10")
    assert_rows_shape(res, "weibo")
    m = by_id(res)
    assert m["5001"]["parent_id"] is None and m["5001"]["reply_count"] == 2 and m["5001"]["like_count"] == 88
    assert m["5002"]["root_id"] == "5001" and m["5002"]["parent_id"] == "5001"
    assert m["5003"]["text"] == "不错\n真的"
    assert res["hint"] == 1234 and res["end"] is True
    ch = parse("weibo", "weibo_child.json", "https://weibo.com/ajax/statuses/buildComments?flow=0&is_reload=1&id=5001&is_show_bulletin=2&is_mix=1&fetch_level=1&max_id=0&count=20")
    c = by_id(ch)
    assert c["5004"]["parent_id"] == "5002" and c["5004"]["root_id"] == "5001"
    assert c["5005"]["parent_id"] == "5001"
    assert ch["hint"] is None and ch["kind"] == "replies"


def test_weibo_show_hint():
    res = R.parse_payload(R.get_recipe("weibo"), [{"comments_count": 777}], {"url": "https://weibo.com/ajax/statuses/show?id=abc"})
    assert res["hint"] == 777


def test_zhihu_root_and_child():
    res = parse("zhihu", "zhihu_root.json", "https://www.zhihu.com/api/v4/comment_v5/answers/1/root_comment?order_by=score&limit=20")
    assert_rows_shape(res, "zhihu")
    m = by_id(res)
    assert m["z1"]["text"] == "写得好" and m["z1"]["reply_count"] == 2
    assert m["z1c1"]["parent_id"] == "z1"
    assert m["z2"]["author"] == "知友丙" and m["z2"]["text"] == "不同意 & 补充"
    assert res["hint"] == 4 and res["end"] is True
    ch = parse("zhihu", "zhihu_child.json", "https://www.zhihu.com/api/v4/comment_v5/comment/z1/child_comment?limit=20")
    assert by_id(ch)["z1c2"]["parent_id"] == "z1c1" and by_id(ch)["z1c2"]["root_id"] == "z1"
    assert ch["hint"] is None


def test_bilibili_main_and_reply():
    res = parse("bilibili", "bilibili_main.json", "https://api.bilibili.com/x/v2/reply/wbi/main?oid=1&type=1&mode=3&w_rid=abc&wts=1")
    assert_rows_shape(res, "bilibili")
    m = by_id(res)
    assert len(res["rows"]) == 3  # top reply deduped
    assert m["901"]["reply_count"] == 3 and m["902"]["parent_id"] == "901"
    assert res["hint"] == 321 and res["end"] is False
    assert "w_rid=%5BREDACTED%5D" in R.redact_url("https://x/?w_rid=abc") or "[REDACTED]" in R.redact_url("https://x/?w_rid=abc")
    rp = parse("bilibili", "bilibili_reply.json", "https://api.bilibili.com/x/v2/reply/reply?oid=1&type=1&root=901&ps=10&pn=1")
    r = by_id(rp)
    assert r["903"]["parent_id"] == "902" and r["903"]["root_id"] == "901"
    assert r["904"]["parent_id"] == "901"
    assert rp["hint"] is None and rp["kind"] == "replies"


def test_bilibili_error_code_counted():
    res = R.parse_payload(R.get_recipe("bilibili"), [{"code": -352, "message": "风控校验失败"}], {"url": "https://api.bilibili.com/x/v2/reply/wbi/main"})
    assert res["rows"] == [] and res["unparsed"] is True and "code:-352" in res["errors"]


def test_douyin_list_and_reply():
    res = parse("douyin", "douyin_list.json", "https://www.douyin.com/aweme/v1/web/comment/list/?aweme_id=73&cursor=0&count=20&a_bogus=XYZ&msToken=T")
    assert_rows_shape(res, "douyin")
    m = by_id(res)
    assert m["7300000000000000001"]["reply_count"] == 4
    assert m["7300000000000000002"]["root_id"] == "7300000000000000001"
    assert res["hint"] == 5678 and res["end"] is False
    assert "XYZ" not in m["7300000000000000001"]["source_url"] and "msToken=T" not in m["7300000000000000001"]["source_url"]
    rp = parse("douyin", "douyin_reply.json", "https://www.douyin.com/aweme/v1/web/comment/list/reply/?item_id=73&comment_id=7300000000000000001")
    r = by_id(rp)
    assert r["7300000000000000004"]["parent_id"] == "7300000000000000002"
    assert r["7300000000000000005"]["parent_id"] == "7300000000000000001"
    assert rp["hint"] is None and rp["kind"] == "replies"


def test_kuaishou_root_and_sub():
    res = parse("kuaishou", "kuaishou_root.json", "https://www.kuaishou.com/graphql",
                post_data={"operationName": "commentListQuery", "variables": {"photoId": "p1", "pcursor": ""}})
    assert_rows_shape(res, "kuaishou")
    m = by_id(res)
    assert m["k1"]["like_count"] == 12034 and m["k1"]["reply_count"] == 3
    assert m["k1s1"]["parent_id"] == "k1"
    assert res["hint"] == 42 and res["end"] is True
    sub = parse("kuaishou", "kuaishou_sub.json", "https://www.kuaishou.com/graphql",
                post_data={"operationName": "visionSubCommentList", "variables": {"photoId": "p1", "rootCommentId": "k1"}})
    assert by_id(sub)["k1s2"]["root_id"] == "k1" and sub["kind"] == "replies"


def test_kuaishou_post_filter():
    rec = R.get_recipe("kuaishou")
    assert R.post_data_ok(rec, '{"operationName":"commentListQuery"}')
    assert not R.post_data_ok(rec, '{"operationName":"visionVideoDetail"}')
    assert not R.post_data_ok(rec, None)
    assert R.post_data_ok(R.get_recipe("bilibili"), None)


def test_tiktok_list_and_reply():
    res = parse("tiktok", "tiktok_list.json", "https://www.tiktok.com/api/comment/list/?aweme_id=v1&count=20&X-Bogus=abc&_signature=s")
    assert_rows_shape(res, "tiktok")
    assert by_id(res)["t1"]["author"] == "Alice" and res["hint"] == 3 and res["end"] is True
    rp = parse("tiktok", "tiktok_reply.json", "https://www.tiktok.com/api/comment/list/reply/?item_id=v1&comment_id=t1")
    assert by_id(rp)["t1r1"]["parent_id"] == "t1" and rp["hint"] is None


def test_instagram_rest_and_graphql_child():
    res = parse("instagram", "instagram_rest.json", "https://www.instagram.com/api/v1/media/123/comments/?can_support_threading=true")
    assert_rows_shape(res, "instagram")
    m = by_id(res)
    assert "1790000000000000X" not in m  # caption is not a comment
    assert m["17900000000000002"]["parent_id"] == "17900000000000001"
    assert m["17900000000000001"]["reply_count"] == 2
    assert res["hint"] == 57 and res["end"] is False
    g = parse("instagram", "instagram_graphql_child.json", "https://www.instagram.com/graphql/query")
    assert by_id(g)["17900000000000004"]["parent_id"] == "17900000000000001"


def test_facebook_graphql_multidoc():
    d = R.load_json_docs((FX / "facebook_graphql.txt").read_text(encoding="utf-8"))
    assert len(d) == 2
    res = R.parse_payload(R.get_recipe("facebook"), d, {"url": "https://www.facebook.com/api/graphql/"})
    assert_rows_shape(res, "facebook")
    m = by_id(res)
    assert m["Y29tbWVudDoxXzE="]["like_count"] == 5 and m["Y29tbWVudDoxXzE="]["reply_count"] == 1
    assert m["Y29tbWVudDoxXzI="]["parent_id"] == "Y29tbWVudDoxXzE="
    assert m["Y29tbWVudDoxXzI="]["like_count"] == 2
    assert "Y29tbWVudDoxXzM=" in m
    assert res["hint"] == 120


def test_x_tweetdetail():
    res = parse("x", "x_tweetdetail.json", "https://x.com/i/api/graphql/abc/TweetDetail?variables=%7B%7D",
                page_url="https://x.com/author/status/1800000000000000100")
    m = by_id(res)
    assert "1800000000000000100" not in m  # focal post is not a comment
    assert "1700000000000000001" not in m  # quoted tweet from another conversation
    assert m["1800000000000000200"]["parent_id"] is None and m["1800000000000000200"]["author"] == "replier1"
    assert m["1800000000000000300"]["parent_id"] == "1800000000000000200"
    assert res["hint"] == 3
    rows = R.finalize_rows(res["rows"])
    assert {r["id"]: r for r in rows}["1800000000000000300"]["root_id"] == "1800000000000000200"


def test_reddit_shreddit_html_and_listing():
    res = parse("reddit", "reddit_shreddit.html", "https://www.reddit.com/r/test/comments/abc123/x/", html=True)
    assert_rows_shape(res, "reddit")
    m = by_id(res)
    assert m["k001"]["text"] == "First & best comment" and m["k001"]["like_count"] == 42
    assert m["k002"]["parent_id"] == "k001"
    assert m["k001"]["created_at"] == "2024-06-10T10:00:00.000Z"
    assert res["hint"] == 17
    lst = parse("reddit", "reddit_listing.json", "https://www.reddit.com/comments/abc123/.json")
    l = by_id(lst)
    assert set(l) == {"j1", "j2", "j3"} and l["j2"]["parent_id"] == "j1" and lst["hint"] == 3


def test_youtube_next():
    res = parse("youtube", "youtube_next.json", "https://www.youtube.com/youtubei/v1/next?prettyPrint=false&key=AIzaSECRET")
    assert_rows_shape(res, "youtube")
    m = by_id(res)
    assert m["UgxAAA"]["like_count"] == 1200 and m["UgxAAA"]["reply_count"] == 3
    assert m["UgxAAA.9zReply1"]["parent_id"] == "UgxAAA"
    assert m["UgyOLD"]["text"] == "old format"
    assert res["hint"] == 1234 and res["hint_approx"] is False


def test_tieba_json_and_html():
    res = parse("tieba", "tieba_total_comment.json", "https://tieba.baidu.com/p/totalComment?tid=9000&fid=1&pn=1")
    m = by_id(res)
    assert m["150001"]["parent_id"] == "140001" and m["150001"]["text"] == "楼中楼[哈哈]"
    h = parse("tieba", "tieba_page.html", "https://tieba.baidu.com/p/9000", html=True)
    hm = by_id(h)
    assert "140000" not in hm  # floor 1 is the post itself
    assert hm["140001"]["text"] == "二楼\n说两句" and hm["140001"]["reply_count"] == 2
    assert h["hint"] == 25


def test_douban_html_and_rexxar():
    res = parse("douban", "douban_comments.html", "https://movie.douban.com/subject/1292052/comments?status=P", html=True)
    assert_rows_shape(res, "douban")
    m = by_id(res)
    assert m["3001"]["author"] == "影迷甲" and m["3001"]["author_id"] == "alice"
    assert m["3001"]["like_count"] == 321 and m["3001"]["text"] == "很好看 & 感人"
    assert m["3001"]["created_at"] == "2024-06-10 10:00:00"
    assert res["hint"] == 98765
    rx = parse("douban", "douban_rexxar.json", "https://m.douban.com/rexxar/api/v2/group/topic/1/comments?start=0")
    assert by_id(rx)["4002"]["parent_id"] == "4001" and rx["hint"] == 40


@pytest.mark.parametrize("platform", sorted(R.RECIPES))
def test_parsers_defensive_on_unknown_shapes(platform):
    rec = R.get_recipe(platform)
    for body in ([], [None], [[1, 2]], [{"data": "x"}], [{"comments": "nope", "data": {"replies": [1, None]}}]):
        res = R.parse_payload(rec, body, {"url": "https://example.com/unknown", "page_url": "https://example.com/"})
        assert res["rows"] == []
        assert res["unparsed"] is True


def test_every_recipe_complete():
    need = {"login_url", "home_url", "api_patterns", "parser", "covers", "gaps", "cookie_urls"}
    assert set(R.RECIPES) == {"xiaohongshu", "weibo", "zhihu", "bilibili", "douyin", "kuaishou", "tiktok",
                              "instagram", "facebook", "x", "reddit", "youtube", "tieba", "douban"}
    for k, v in R.RECIPES.items():
        assert need <= set(v), k
        assert v.get("logged_in_cookies_any") or v.get("logged_in_selector"), k


def test_api_pattern_matching():
    cases = {
        "xiaohongshu": "https://edith.xiaohongshu.com/api/sns/web/v2/comment/sub/page?x=1",
        "weibo": "https://weibo.com/ajax/statuses/buildComments?id=1",
        "zhihu": "https://www.zhihu.com/api/v4/comment_v5/answers/123/root_comment?limit=20",
        "bilibili": "https://api.bilibili.com/x/v2/reply/wbi/main?oid=1",
        "douyin": "https://www.douyin.com/aweme/v1/web/comment/list/reply/?item_id=1",
        "kuaishou": "https://www.kuaishou.com/graphql",
        "tiktok": "https://www.tiktok.com/api/comment/list/?aweme_id=1",
        "instagram": "https://www.instagram.com/api/v1/media/123/comments/",
        "facebook": "https://www.facebook.com/api/graphql/",
        "x": "https://x.com/i/api/graphql/AbC123/TweetDetail?variables=%7B%7D",
        "reddit": "https://www.reddit.com/svc/shreddit/more-comments/test/t3_abc",
        "youtube": "https://www.youtube.com/youtubei/v1/next?prettyPrint=false",
        "tieba": "https://tieba.baidu.com/p/totalComment?tid=1",
        "douban": "https://m.douban.com/rexxar/api/v2/movie/1292052/interests?count=20",
    }
    for p, u in cases.items():
        assert R.matches_api(R.get_recipe(p), u), p
    assert not R.matches_api(R.get_recipe("bilibili"), "https://api.bilibili.com/x/web-interface/nav")


# ---------------------------------------------------------------- redaction

def test_redact_url_params_and_userinfo():
    u = ("https://user:pw@api.example.com/p?a=1&xsec_token=SEC&a_bogus=AB&X-Bogus=XB&msToken=MT&signature=SG"
         "&w_rid=WR&access_token=AT&auth=AU&verifyFp=VF&author=keep")
    r = R.redact_url(u)
    for secret in ("SEC", "AB", "XB", "MT", "SG", "WR", "AT", "AU", "VF", "pw"):
        assert f"={secret}" not in r and f":{secret}@" not in r, secret
    assert "author=keep" in r and "a=1" in r
    assert R.url_sha256(u) != R.url_sha256(r) and len(R.url_sha256(u)) == 64


def test_scrub_json_removes_credentials_keeps_content():
    body = json.loads((FX / "xiaohongshu_page.json").read_text(encoding="utf-8"))
    s = json.dumps(R.scrub_json(body), ensure_ascii=False)
    assert "SECRET_XSEC" not in s and "好看！" in s and "nickname" in s
    yt = json.dumps(R.scrub_json(docs("youtube_next.json")[0]))
    assert "SECRET_VISITOR" not in yt
    nested = R.scrub_json({"author": {"name": "a"}, "Authorization": "Bearer x", "sessionid": "s", "url": "https://a/b?token=t&x=1"})
    assert nested["author"] == {"name": "a"} and nested["Authorization"] == R.REDACTED and nested["sessionid"] == R.REDACTED
    assert "token=t" not in nested["url"]


def test_scrub_html_strips_scripts_and_csrf():
    html = (FX / "reddit_shreddit.html").read_text(encoding="utf-8")
    s = R.scrub_html(html)
    assert "SHOULD_NOT_SURVIVE" not in s and "SECRET_CSRF" not in s
    assert "shreddit-comment" in s and "First &amp; best comment" in s


# ---------------------------------------------------------------- challenges

def test_challenge_detection_signals():
    rec = R.get_recipe("douyin")
    snap = {"url": "https://www.douyin.com/video/1", "title": "抖音", "body_len": 20000, "text": "评论里说安全验证很烦",
            "hits": [], "iframes": []}
    assert R.detect_challenge(snap, rec) == []  # long page text must not trigger
    snap2 = dict(snap, hits=[".captcha_verify_container"])
    assert R.detect_challenge(snap2, rec)[0]["kind"] == "captcha"
    snap3 = {"url": "https://x.example/", "title": "Just a moment...", "body_len": 100, "text": "", "hits": [], "iframes": []}
    assert R.detect_challenge(snap3)[0]["kind"] == "captcha"
    snap4 = {"url": "https://a/", "title": "", "body_len": 300, "text": "请完成下列验证后继续", "hits": [], "iframes": []}
    assert R.detect_challenge(snap4)[0]["signal"].startswith("text:")
    snap5 = {"url": "https://a/", "title": "", "body_len": 9000, "text": "", "hits": [],
             "iframes": ["https://challenges.cloudflare.com/cdn-cgi/challenge-platform/x?token=abc"]}
    sig = R.detect_challenge(snap5)[0]
    assert sig["kind"] == "captcha" and "abc" not in sig["signal"]
    snap6 = {"url": "https://www.xiaohongshu.com/website-login/captcha?redirect=1", "title": "", "text": "", "hits": [], "iframes": []}
    assert R.detect_challenge(snap6, R.get_recipe("xiaohongshu"))[0]["kind"] == "captcha"


def test_login_wall_detection_and_visitor_allow():
    ig = R.get_recipe("instagram")
    s = R.detect_challenge({"url": "https://www.instagram.com/accounts/login/?next=/p/x/", "title": "", "text": "",
                            "body_len": 9000, "hits": [], "iframes": []}, ig)
    assert [x["kind"] for x in s] == ["login_wall"]
    wb = R.get_recipe("weibo")
    assert R.detect_challenge({"url": "https://passport.weibo.com/visitor/visitor?a=1", "title": "Sina Visitor System",
                               "text": "", "body_len": 9000, "hits": [], "iframes": []}, wb) == []
    sels = R.snapshot_selectors(R.get_recipe("xiaohongshu"))
    assert ".login-container" in sels and ".red-captcha" in sels


# ---------------------------------------------------------------- completeness

def test_compute_complete_rules():
    ok, basis = R.compute_complete(100, 100, True, 0, 30, 20)
    assert ok and "reply_expansion_finished" in basis
    ok, basis = R.compute_complete(100, None, True, 0, 0, 0)
    assert not ok and basis.startswith("no_hint_total")
    ok, basis = R.compute_complete(99, 100, True, 0, 0, 0)
    assert not ok and "99/100" in basis
    ok, basis = R.compute_complete(120, 100, False, None, 30, 20)
    assert not ok and "expand_replies_not_requested" in basis
    ok, basis = R.compute_complete(120, 100, True, 3, 30, 20)
    assert not ok and "expanders_remaining=3" in basis
    ok, _ = R.compute_complete(120, 100, False, None, 20, 20)
    assert ok


def test_finalize_rows_dedupe_and_roots():
    rows = [R.make_row("x", "a"), R.make_row("x", "b", parent_id="a"), R.make_row("x", "c", parent_id="b"),
            R.make_row("x", "d", parent_id="missing"), R.make_row("x", "a", text="filled")]
    rows[1]["root_id"] = None
    out = {r["id"]: r for r in R.finalize_rows(rows)}
    assert len(out) == 4 and out["a"]["text"] == "filled"
    assert out["c"]["root_id"] == "a" and out["b"]["root_id"] == "a" and out["d"]["root_id"] == "missing"
    c = R.count_rows(list(out.values()))
    assert c == {"roots": 1, "replies": 3, "unique_items": 4, "declared_replies": 0}


def test_number_and_time_helpers():
    assert R.to_int("1.2万") == 12000 and R.to_int("3.4K") == 3400 and R.to_int("1,234") == 1234
    assert R.to_int(None) is None and R.to_int("") is None and R.to_int(True) is None
    assert R.is_approx_number("1.2万") and not R.is_approx_number(1234)
    assert R.to_iso(1716000000) == R.to_iso(1716000000000) == "2024-05-18T02:40:00Z"
    assert R.to_iso("Tue Nov 25 10:00:00 +0800 2025") == "Tue Nov 25 10:00:00 +0800 2025"
    assert R.dom_hint(R.get_recipe("xiaohongshu"), "… 共 1.1万 条评论") == (11000, True)


# ---------------------------------------------------------------- CLI / profile

def test_cli_arg_parsing():
    ap = B.build_parser()
    a = ap.parse_args(["capture", "--platform", "xhs", "--url", "https://x", "--output-dir", "o", "--expand-replies",
                       "--headless", "--max-scrolls", "5", "--max-minutes", "2", "--proxy", "http://127.0.0.1:8080"])
    assert a.cmd == "capture" and a.expand_replies and a.headless and a.max_scrolls == 5 and a.max_minutes == 2
    assert a.interval == 1.5 and a.human_wait == 300 and a.proxy == "http://127.0.0.1:8080"
    a = ap.parse_args(["login", "--platform", "weibo"])
    assert a.cmd == "login" and a.timeout == 300
    a = ap.parse_args(["status"])
    assert a.platform is None and not a.probe_dom
    with pytest.raises(SystemExit):
        ap.parse_args(["capture", "--platform", "myspace", "--url", "u", "--output-dir", "o"])
    with pytest.raises(SystemExit):
        ap.parse_args(["capture", "--platform", "bilibili"])


def test_platforms_command(capsys):
    assert B.main(["platforms"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["access_mode"] == "authorized_session" and len(out["platforms"]) == 14
    assert out["platforms"]["xiaohongshu"]["login_signal"] == "dom"
    assert out["platforms"]["bilibili"]["login_signal"].startswith("cookie:")


def test_profile_resolution_rules(tmp_path):
    p = B.resolve_profile(None, env={})
    assert p.name == "authorized-profile" and ".deep-research-loop" in str(p)
    custom = tmp_path / "prof"
    assert B.resolve_profile(None, env={"DRL_AUTH_PROFILE": str(custom)}) == custom.resolve()
    with pytest.raises(B.ProfileError):
        B.resolve_profile(r"C:\Users\someone\AppData\Local\Google\Chrome\User Data\Default", env={})
    with pytest.raises(B.ProfileError):
        B.resolve_profile(r"C:\Users\someone\AppData\Local\Microsoft\Edge\User Data", env={})
    with pytest.raises(B.ProfileError):
        B.resolve_profile(str(SKILL / "profile"), env={})
    with pytest.raises(B.ProfileError):
        B.resolve_profile(str(tmp_path / "out" / "prof"), output_dir=str(tmp_path / "out"), env={})
    fake = tmp_path / "foreign"
    fake.mkdir()
    (fake / "Cookies").write_text("x")
    (fake / "Local State").write_text("{}")
    with pytest.raises(B.ProfileError):
        B.resolve_profile(str(fake), env={})


def test_status_without_profile_does_not_launch(tmp_path, capsys):
    rc = B.main(["status", "--profile-dir", str(tmp_path / "none")])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0 and out["_meta"]["profile_exists"] is False
    assert out["bilibili"] == {"logged_in": False, "signal": "none"} and len(out) == 15


def test_min_interval_floor():
    assert B.MIN_INTERVAL >= 1.5
    assert max(B.MIN_INTERVAL, 0.2) == 1.5


def test_capture_profile_rejected_returns_json(tmp_path):
    a = B.build_parser().parse_args(["capture", "--platform", "bilibili", "--url", "https://www.bilibili.com/video/BV1",
                                     "--output-dir", str(tmp_path / "o"), "--profile-dir", str(tmp_path / "o" / "p")])
    res = B.run_capture(a)
    assert res["ok"] is False and res["error"] == "PROFILE_REJECTED" and res["access_mode"] == "authorized_session"
    assert res["counted_as_anonymous_coverage"] is False
