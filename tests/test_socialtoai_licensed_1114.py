"""1.6.114: SocialToAI key-free catalog and plan-only licensed route."""
import sys, json, tempfile, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import research_socialtoai as m


def test_catalog_shape():
    cat, sha, path = m.load_catalog()
    rows = m.capabilities(cat)
    assert len(rows) == 237
    assert cat["price_version"] == "pv_0f22059fed3e"


def test_replies_capability_matches_distinct_price_key():
    rows = m.capabilities(m.load_catalog()[0])
    row = m.match_capability(rows, "wechat_channels", "comments:replies")
    assert row["price_key"] == "wechat_channels.comments:replies"
    assert row["credits"] == 9
    assert [p["name"] for p in row["params"]] == ["id", "reply_of"]


def test_plan_is_sendable_shape_and_incomplete():
    cat, sha, path = m.load_catalog()
    rows = m.capabilities(cat)
    row = m.match_capability(rows, "wechat_channels", "comments")
    plan = m.build_plan(row, {"id": "demo"}, None, path, sha, "wechat_channels_comments")
    assert plan["status"] == "planned" and plan["path"] == "/v1/comments"
    assert plan["credits"] == 12 and plan["complete"] is False
    assert plan["anonymous"] is False and plan["licensed_route"] is True
    bad = m.build_plan(row, {}, None, path, sha, None)
    assert bad["status"] == "incomplete" and bad["missing_required"] == ["id"]


def test_no_key_send_never_calls_network(monkeypatch):
    monkeypatch.delenv("SOCIALTOAI_API_KEY", raising=False)
    import requests
    def forbidden(*a, **k): raise AssertionError("network must not be called without key")
    monkeypatch.setattr(requests, "post", forbidden)
    monkeypatch.setattr(requests, "get", forbidden)
    plan = {"status": "planned", "path": "/v1/comments", "body": {}, "max_cost_credits": 2,
            "idempotency_key": "test", "missing_required": []}
    with tempfile.TemporaryDirectory() as t:
        result = m.send_plan(plan, None, 5, Path(t))
    assert result["status"] == "failed" and result["attempted"] is False
    assert result["error"] == "SOCIALTOAI_API_KEY_not_configured"


def test_key_never_persisted_in_error_text(monkeypatch):
    key = "stai_live_secret123"
    monkeypatch.setenv("SOCIALTOAI_API_KEY", key)
    import requests
    class Resp:
        status_code = 401
        text = "error with " + key
    monkeypatch.setattr(requests, "post", lambda *a, **k: Resp())
    plan = {"status": "planned", "path": "/v1/comments", "body": {}, "max_cost_credits": 2,
            "idempotency_key": "test", "missing_required": []}
    with tempfile.TemporaryDirectory() as t:
        result = m.send_plan(plan, None, 5, Path(t))
        assert result.get("attempted") is True, result
        saved = (Path(t) / "socialtoai-response.json").read_text(encoding="utf-8")
    assert key not in saved and key not in json.dumps(result)
