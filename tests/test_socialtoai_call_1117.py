"""1.6.117: SocialToAI platform-specific call ops and x_following boundary."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import research_socialtoai as m


def test_call_gaps_resolve_to_call_catalog():
    rows = m.capabilities(m.load_catalog()[0])
    expected = {
        "zhihu_question_answers": "zhihu.question_answers",
        "x_thread": "x.thread", "x_article": "x.article",
        "wechat_channels_live_replays": "wechat_channels.live_replays",
        "tiktok_product_reviews": "tiktok.product_reviews",
        "xiaohongshu_product_reviews": "xiaohongshu.product_reviews",
        "weibo_likers": "weibo.likers",
    }
    for gap, price_key in expected.items():
        platform, action = m.GAP_ENDPOINTS[gap][0]
        assert action == "call:" + price_key
        row = m.match_capability(rows, platform, action)
        assert row and row["price_key"] == price_key


def test_call_plan_uses_v1_call_route():
    cat, sha, path = m.load_catalog()
    row = m.match_capability(m.capabilities(cat), "zhihu", "call:zhihu.question_answers")
    plan = m.build_plan(row, {"id": "55043447"}, None, path, sha, "zhihu_question_answers")
    assert plan["status"] == "planned"
    assert plan["path"] == "/v1/call/zhihu.question_answers"
    assert plan["body"]["id"] == "55043447" and plan["credits"] == 2
    assert plan["complete"] is False and plan["anonymous"] is False


def test_x_following_timeline_still_has_no_endpoint():
    assert m.GAP_ENDPOINTS["x_following_timeline"] == ()
