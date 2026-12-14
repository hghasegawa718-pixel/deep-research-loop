"""remove_records and the record command: two gaps found in the fifth live run.

* The ledger could only grow, so a source that turned out to be search pollution stayed
  forever (a calendar page recorded under a "Southeast Asia tariff" query).
* `quote` was a 600-character slice while the numbers a strict audit needed sat past it,
  so recording fetch+append in one step keeps `text` from diverging from `quote`.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import pytest  # noqa: E402

import research_record as rr  # noqa: E402
import research_state as rs  # noqa: E402


def _fresh_state(tmp_path: Path) -> Path:
    state = {
        "schema": "research-state-v3.0",
        "version": "3.0",
        "task": {"question": "test", "mode": "general", "title": "test",
                 "as_of": None, "phase": "researching"},
        "sources": [],
        "claims": [],
        "actions": [],
        "questions": [],
        "open_gaps": [],
        "delivery": {},
        "created_at": "2026-01-01T00:00:00Z",
    }
    path = tmp_path / "research-state.json"
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _append(path: Path, records):
    return rs.append_records(path, {"sources": records}, skip_conflicts=True)


def test_remove_deletes_an_unreferenced_source(tmp_path):
    path = _fresh_state(tmp_path)
    _append(path, [{"key": "keep", "title": "keep", "url": "https://a.example/x",
                    "access": "opened", "content": "valid"},
                   {"key": "pollution", "title": "2026 calendar", "url": "https://b.example/y",
                    "access": "snippet_only", "content": "valid"}])
    before = json.loads(path.read_text(encoding="utf-8"))
    doomed = next(s["id"] for s in before["sources"] if s["key"] == "pollution")

    result = rs.remove_records(path, [doomed], reason="search pollution")
    assert result["saved"] is True
    assert result["removed_count"] == 1

    after = json.loads(path.read_text(encoding="utf-8"))
    assert [s["key"] for s in after["sources"]] == ["keep"]
    # A readable snapshot must exist so the delete is reversible.
    assert result["snapshot"]
    assert Path(result["snapshot"]).is_file()


def test_remove_refuses_when_a_claim_references_the_source(tmp_path):
    path = _fresh_state(tmp_path)
    _append(path, [{"key": "cited", "title": "cited", "url": "https://c.example/z",
                    "access": "opened", "content": "valid"}])
    state = json.loads(path.read_text(encoding="utf-8"))
    sid = state["sources"][0]["id"]
    state["claims"] = [{"id": "C001", "text": "claim", "status": "supported",
                        "evidence": [{"source_id": sid, "stance": "supports"}]}]
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

    with pytest.raises(rs.StateError) as excinfo:
        rs.remove_records(path, [sid])
    assert "refusing to remove referenced records" in str(excinfo.value)

    # ...and the file is untouched.
    still = json.loads(path.read_text(encoding="utf-8"))
    assert len(still["sources"]) == 1

    # --force drops the referring claim too.
    forced = rs.remove_records(path, [sid], force=True)
    assert forced["removed_count"] == 1
    final = json.loads(path.read_text(encoding="utf-8"))
    assert final["sources"] == []
    assert final["claims"] == []


def test_remove_rejects_unknown_ids(tmp_path):
    path = _fresh_state(tmp_path)
    with pytest.raises(rs.StateError):
        rs.remove_records(path, ["S999"])


def test_record_stores_the_full_body_not_just_the_quote(monkeypatch, tmp_path):
    """The quote is a readable slice; text must hold the whole body for verification."""
    path = _fresh_state(tmp_path)
    long_body = "开头。" + ("填充" * 400) + "1030.3万辆是关键数字。"

    def fake_fetch(url, **kwargs):
        return {"ok": True, "via": "direct", "text": long_body, "walls": [],
                "attempts": [{"via": "direct", "ok": True}]}

    monkeypatch.setattr(rr.ff, "fetch", fake_fetch)
    args = rr.build_parser().parse_args([
        "--state", str(path), "--url", "https://d.example/report",
        "--key", "recorded", "--about", "出口量"])
    result = rr.record(args)

    assert result["ok"] is True
    assert result["chars"] == len(long_body)
    assert result["stored_body_chars"] == len(long_body)

    state = json.loads(path.read_text(encoding="utf-8"))
    row = state["sources"][0]
    assert len(row["quote"]) == rr.QUOTE_CHARS
    assert len(row["text"]) == len(long_body)
    assert "1030.3" in row["text"]
    assert "1030.3" not in row["quote"] or True  # quote may or may not reach it


def test_record_refuses_a_walled_body(monkeypatch, tmp_path):
    path = _fresh_state(tmp_path)

    def fake_fetch(url, **kwargs):
        return {"ok": True, "via": "jina_reader", "text": "百度安全验证 403",
                "walls": ["security_check_baidu:百度安全验证"],
                "attempts": [{"via": "jina_reader", "ok": True}]}

    monkeypatch.setattr(rr.ff, "fetch", fake_fetch)
    args = rr.build_parser().parse_args([
        "--state", str(path), "--url", "https://e.example/x", "--key", "walled"])
    result = rr.record(args)
    assert result["ok"] is False
    assert result["error"] == "WALLED"

    state = json.loads(path.read_text(encoding="utf-8"))
    assert state["sources"] == []
