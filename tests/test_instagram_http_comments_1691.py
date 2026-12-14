import importlib.util
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(name, _paths.find_script(SCRIPTS, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


m = load("research_instagram_http_comments")


def test_parse_ssr_comments_and_cursor():
    connection = {
        "comments_connection": {
            "edges": [
                {"node": {"pk": "11", "text": "first", "user": {"username": "alice", "pk": "7"},
                          "created_at": 100, "comment_like_count": 2, "child_comment_count": 1}},
                {"node": {"pk": "12", "text": "second", "user": {"username": "bob"},
                          "parent_comment_id": "11"}},
            ],
            "page_info": {"end_cursor": "cursor1", "has_next_page": True},
        }
    }
    html = '<html><script type="application/json">' + json.dumps(connection) + '</script></html>'
    parsed = m.parse_ssr_html(html)
    assert [row["id"] for row in parsed["comments"]] == ["11", "12"]
    assert parsed["comments"][0]["author"] == "alice"
    assert parsed["comments"][1]["parent_id"] == "11"
    assert parsed["connections"][0]["page_info"]["end_cursor"] == "cursor1"


def test_parse_ignores_broken_scripts_and_non_post_html():
    html = '<script type="application/json">{broken</script><script type="application/json">{"x":1}</script>'
    assert m.parse_ssr_html(html) == {"comments": [], "connections": []}


def test_run_writes_receipt_and_marks_bounded(tmp_path, monkeypatch):
    connection = {"comments_connection": {
        "edges": [{"node": {"pk": "9", "text": "hello", "user": {"username": "u"}}}],
        "page_info": {"end_cursor": "c", "has_next_page": True}}}
    html = '<script type="application/json">' + json.dumps(connection) + '</script>'
    monkeypatch.setattr(m, "fetch_html", lambda *a: (200, html.encode("utf-8"), a[0]))
    rc = m.run(type("Args", (), {
        "url": "https://www.instagram.com/reel/ABC123/?igsh=1",
        "output_dir": str(tmp_path), "proxy": None, "timeout": 5,
    })())
    assert rc == 0
    result = json.loads((tmp_path / "instagram-http-comments-result.json").read_text(encoding="utf-8"))
    assert result["status"] == "ok"
    assert result["shortcode"] == "ABC123"
    assert result["comments_returned"] == 1
    assert result["complete"] is False
    assert result["cookies_read"] is False
    assert result["files"][0]["sha256"]


def test_rejects_non_instagram_url(tmp_path, capsys):
    rc = m.run(type("Args", (), {
        "url": "https://example.com/p/ABC", "output_dir": str(tmp_path),
        "proxy": None, "timeout": 5,
    })())
    assert rc == 2
    assert "public_instagram_post_url_required" in capsys.readouterr().out
