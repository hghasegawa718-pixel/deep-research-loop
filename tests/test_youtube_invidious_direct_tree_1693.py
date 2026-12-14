import importlib.util
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
NAME = "research_youtube_invidious_direct_tree"
spec = importlib.util.spec_from_file_location(NAME, _paths.find_script(SCRIPTS, f"{NAME}.py"))
m = importlib.util.module_from_spec(spec)
sys.modules[NAME] = m
spec.loader.exec_module(m)


def args_for(tmp_path, **overrides):
    values = dict(video_id="abc123", instance="example.invalid", root_pages=1,
                  max_roots=50, max_reply_pages=5, pace=0, output_dir=str(tmp_path),
                  proxy=None, timeout=5)
    values.update(overrides)
    return type("Args", (), values)()


def test_node_and_parent_edge():
    root = {"commentId": "r1", "content": "root", "author": "a",
            "replies": {"replyCount": 1, "continuation": "SIGNED"}}
    reply = {"commentId": "c1", "content": "child", "author": "b"}
    assert m.node(root, None)["id"] == "r1"
    assert m.node(reply, "r1")["parent_id"] == "r1"


def test_root_and_reply_tree_without_persisted_continuation(tmp_path, monkeypatch):
    root_page = {"commentCount": 2, "comments": [
        {"commentId": "r1", "content": "root", "author": "a",
         "replies": {"replyCount": 1, "continuation": "SIGNED_ROOT"}}],
        "continuation": "SIGNED_NEXT_ROOT"}
    empty_root_page = {"commentCount": 2, "comments": []}
    reply_page = {"comments": [{"commentId": "c1", "content": "child", "author": "b"}],
                  "continuation": "SIGNED_REPLY"}
    calls = []
    def fake(url, proxy, timeout):
        calls.append(url)
        if "continuation=" not in url:
            data = root_page
        elif "SIGNED_NEXT_ROOT" in url:
            data = empty_root_page
        else:
            data = reply_page
        return data, {"url": url, "status": 200, "bytes": 1, "sha256": "x", "rows": len(data["comments"]), "continuation": True}
    monkeypatch.setattr(m, "fetch_json", fake)
    rc = m.run(args_for(tmp_path))
    assert rc == 0
    result = json.loads((tmp_path / "youtube-direct-tree-result.json").read_text(encoding="utf-8"))
    assert result["unique_ids"] == 2
    assert result["parent_child_edges"] == 1
    assert result["complete"] is False
    assert result["cookies_read"] is False
    assert result["comment_count_hint"] == 2
    assert len(calls) == 3
    for path in (tmp_path / "raw").glob("*.json"):
        assert "SIGNED" not in path.read_text(encoding="utf-8")


def test_http_error_stops_without_retry(tmp_path, monkeypatch):
    calls = []
    def fake(url, proxy, timeout):
        calls.append(url)
        return {}, {"url": url, "status": 429, "bytes": 0, "sha256": "x", "error": "http_429"}
    monkeypatch.setattr(m, "fetch_json", fake)
    rc = m.run(args_for(tmp_path))
    assert rc == 2
    assert len(calls) == 1
    result = json.loads((tmp_path / "youtube-direct-tree-result.json").read_text(encoding="utf-8"))
    assert result["root_stop_reason"] == "http_429"


def test_existing_output_directory_refused(tmp_path):
    (tmp_path / "youtube-direct-tree-result.json").write_text("{}", encoding="utf-8")
    rc = m.run(args_for(tmp_path))
    assert rc == 2


def test_transport_error_is_classified_without_retry(monkeypatch):
    import requests
    calls = []
    def boom(*args, **kwargs):
        calls.append(args)
        raise requests.exceptions.SSLError("simulated")
    monkeypatch.setattr(requests, "get", boom)
    data, meta = m.fetch_json("https://example.invalid/api", None, 5)
    assert data == {}
    assert meta["error"] == "transport_SSLError"
    assert len(calls) == 1
