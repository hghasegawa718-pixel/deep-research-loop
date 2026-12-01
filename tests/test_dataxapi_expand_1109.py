"""1.6.109: expanded DataXAPI contracts and new named gaps."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import research_dataxapi as m


def test_expanded_contracts_present():
    cat, sha, path = m.load_catalog()
    contracts = m.load_contracts(Path(path).parent)
    assert len(contracts) >= 37
    for eid in ("wechat_channels.videos.search", "wechat_mp.articles.get",
                "linkedin.posts.search", "kuaishou.videos.comments.list"):
        assert eid in contracts
        assert "required" in contracts[eid]


def test_new_gaps_resolve():
    for gap in ("wechat_mp_article", "wechat_channels_search",
                "kuaishou_comments", "linkedin_posts"):
        assert m.GAP_ENDPOINTS[gap]
        for eid in m.GAP_ENDPOINTS[gap]:
            assert eid in m.capabilities(m.load_catalog()[0]), eid


def test_new_gap_plan_is_sendable_shape():
    cat, sha, path = m.load_catalog()
    contracts = m.load_contracts(Path(path).parent)
    row = dict(m.capabilities(cat)["wechat_channels.videos.search"])
    row.update(contracts["wechat_channels.videos.search"])
    plan = m.build_plan(row, {"query": "test"}, None, path, sha, "wechat_channels_search")
    assert plan["status"] == "planned"
    assert plan["method"] == "GET"
    assert "required" not in plan or plan["missing_required"] == []
    assert plan["complete"] is False and plan["anonymous"] is False


def test_x_following_still_empty():
    assert m.GAP_ENDPOINTS["x_following_timeline"] == ()
