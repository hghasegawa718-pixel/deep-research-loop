"""1.6.116: SocialToAI find + expanded research gap mappings."""
import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import research_socialtoai as m


def test_new_gaps_resolve_to_catalog_capabilities():
    rows = m.capabilities(m.load_catalog()[0])
    for gap in ("wechat_search", "wechat_channels_search", "wechat_articles",
                "x_user_posts", "zhihu_search", "douyin_search", "youtube_search"):
        opts = m.GAP_ENDPOINTS[gap]
        assert opts, gap
        platform, action = opts[0]
        assert m.match_capability(rows, platform, action), (gap, platform, action)


def test_wechat_search_plan_shape():
    cat, sha, path = m.load_catalog()
    row = m.match_capability(m.capabilities(cat), "wechat", "search")
    plan = m.build_plan(row, {"query": "test"}, None, path, sha, "wechat_search")
    assert plan["status"] == "planned"
    assert plan["path"] == "/v1/search"
    assert plan["body"]["platform"] == "wechat" and plan["body"]["query"] == "test"
    assert plan["credits"] == 12 and plan["complete"] is False


def test_find_call_is_key_free_and_sendable_shape(monkeypatch):
    import requests
    seen = {}
    class Resp:
        status_code = 200
        content = b'{"request_id":"x","results":[]}'
    def fake_post(url, json=None, **kw):
        seen.update({"url": url, "json": json, "headers": kw.get("headers", {})})
        return Resp()
    monkeypatch.setattr(requests, "post", fake_post)
    status, raw = m.free_find("douban", None, 5)
    assert status == 200 and b"results" in raw
    assert seen["url"].endswith("/find") and seen["json"] == {"query": "douban"}
    assert "Authorization" not in seen["headers"]
