"""Offline behavior checks for the non-WBI B站 main comment adapter."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path


SCRIPT = _paths.find_script(Path(__file__).resolve().parents[1] / "scripts", "research_bilibili_main_roots.py")


def load_module():
    spec = importlib.util.spec_from_file_location("bilibili_main_roots", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def response(payload):
    return {"status": 200}, payload, json.dumps(payload, ensure_ascii=False).encode("utf-8")


def root_payload(rows, next_value=None, is_end=False, hint=10):
    return {"code": 0, "data": {"replies": rows, "cursor": {
        "next": next_value, "is_end": is_end, "all_count": hint}}}


def row(rpid, rcount=0):
    return {"rpid": rpid, "rcount": rcount, "content": {"message": f"msg-{rpid}"}}


def test_union_modes_and_child_dedupe(tmp_path, monkeypatch):
    module = load_module()
    calls = []

    def fake(url, timeout, retries, referer):
        calls.append(url)
        if "mode=0" in url and "next=0" in url:
            return response(root_payload([row(1, 1), row(2)], next_value=2))
        if "mode=0" in url and "next=2" in url:
            return response(root_payload([row(3)], is_end=True))
        if "mode=2" in url:
            return response(root_payload([row(2), row(3)], is_end=True))
        if "/x/v2/reply/reply" in url and "root=1" in url:
            return response({"code": 0, "data": {"replies": [row(11)]}})
        raise AssertionError("unexpected URL: " + url)

    monkeypatch.setattr(module, "fetch_json", fake)
    out = tmp_path / "out"
    rc = module.run(type("Args", (), {"aid": "123", "oid": None, "type": 1, "output_dir": str(out),
                                      "modes": "0,2", "max_pages": 5,
                                      "child_pages": 5, "timeout": 5, "retries": 0})())
    assert rc == 0
    result = json.loads((out / "bilibili-main-roots-result.json").read_text(encoding="utf-8"))
    assert result["status"] == "ok"
    assert result["roots_returned"] == 3
    assert result["children_returned"] == 1
    assert result["nodes"] == 4
    assert result["comment_total_hint"] == 10
    assert result["complete"] is False
    assert result["cookies_read"] is False
    assert len(result["receipts"]) == 4
    assert all((out / r["file"]).stat().st_size > 0 for r in result["receipts"])
    assert any("root=1" in u for u in calls)
    assert all("type=1" in u for u in calls)


def test_aid_validation_and_existing_output(tmp_path):
    module = load_module()
    try:
        module.run(type("Args", (), {"aid": "BV1xx411c7mD", "oid": None, "type": 1, "output_dir": str(tmp_path / "o"),
                                     "modes": "0", "max_pages": 1, "child_pages": 1,
                                     "timeout": 5, "retries": 0})())
    except ValueError as exc:
        assert str(exc) == "numeric_aid_required"
    else:
        raise AssertionError("numeric aid validation missing")
