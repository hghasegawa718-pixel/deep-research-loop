import argparse
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import research_crawlfeed as m


def _args(tmp_path, tool="tiktok_replies", payload=None, send=False, pages=1):
    return argparse.Namespace(
        tool=tool,
        args_json=json.dumps(payload if payload is not None else {
            "post_id": "123", "comment_id": "456"}),
        output_dir=str(tmp_path), key_env="CRAWLFEED_KEY",
        send=send, max_pages=pages, timeout=30,
    )


def test_openapi_paths_and_platform_coverage():
    assert len(m.COMMENT_PLATFORMS) == 29
    assert m.REPLY_PLATFORMS == ("tiktok", "instagram")
    assert m.build_url("tiktok_replies", {"post_id": "a", "comment_id": "b"}) == (
        "https://api.crawlfeed.dev/v1/tiktok/replies?comment_id=b&post_id=a")
    assert m.build_url("instagram_comments", {"post_id": "u", "fresh": "true"}) == (
        "https://api.crawlfeed.dev/v1/instagram/comments?fresh=true&post_id=u")
    with pytest.raises(ValueError, match="unknown_tool"):
        m.build_url("weibo_comments", {"post_id": "x"})


def test_plan_makes_no_network_call(monkeypatch, tmp_path):
    def forbidden(*a, **k):
        raise AssertionError("plan must not call the network")
    monkeypatch.setattr(m, "fetch", forbidden)
    assert m.run(_args(tmp_path)) == 0
    plan = json.loads((tmp_path / "crawlfeed-plan.json").read_text(encoding="utf-8"))
    assert plan["status"] == "planned" and plan["complete"] is False
    assert plan["responses"] == [] and plan["platform"] == "tiktok"
    assert plan["key_present"] is False or plan["key_present"] is True


def test_missing_comment_id_rejected(tmp_path):
    assert m.run(_args(tmp_path, payload={"post_id": "123"})) == 2
    result = json.loads((tmp_path / "crawlfeed-result.json").read_text(encoding="utf-8"))
    assert result["status"] == "failed"
    assert "missing_arguments:comment_id" in result["error"]


def test_send_without_key_does_not_call_network(monkeypatch, tmp_path):
    monkeypatch.delenv("CRAWLFEED_KEY", raising=False)

    def forbidden(*a, **k):
        raise AssertionError("no key means no network")
    monkeypatch.setattr(m, "fetch", forbidden)
    assert m.run(_args(tmp_path, send=True)) == 2
    result = json.loads((tmp_path / "crawlfeed-result.json").read_text(encoding="utf-8"))
    assert result["error"] == "api_key_missing"
    assert result["attempted"] if "attempted" in result else True
    assert "SECRET_VALUE" not in (tmp_path / "crawlfeed-result.json").read_text(encoding="utf-8")


def test_cursor_paging_and_no_key_leak(monkeypatch, tmp_path):
    key = "sk_TEST_SECRET_VALUE_1120"
    monkeypatch.setenv("CRAWLFEED_KEY", key)
    pages = []

    def fake_fetch(url, supplied_key, timeout):
        pages.append((url, supplied_key))
        if len(pages) == 1:
            body = {"data": [{"id": "c1"}], "meta": {"next_cursor": "cur2"}}
        else:
            body = {"data": [{"id": "c2", "reply_to_id": "c1"}], "meta": {"next_cursor": None}}
        return {"http_status": 200, "raw": json.dumps(body).encode("utf-8"),
                "error": None, "url": url}
    monkeypatch.setattr(m, "fetch", fake_fetch)
    assert m.run(_args(tmp_path, send=True, pages=2)) == 0
    assert len(pages) == 2 and all(k == key for _, k in pages)
    assert "cursor=cur2" in pages[1][0]
    result = json.loads((tmp_path / "crawlfeed-result.json").read_text(encoding="utf-8"))
    assert result["complete"] is False and result["status"] == "ok"
    assert result["automatic_retries"] == 0
    for path in tmp_path.iterdir():
        assert key not in path.read_bytes().decode("utf-8", errors="replace")
