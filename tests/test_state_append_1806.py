"""Regression tests for key-stable appends (dangling evidence edges C011/C015)."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
STATE_TOOL = _paths.find_script(SCRIPTS, "research_state.py")


def run(*args, stdin=None):
    return subprocess.run(
        [sys.executable, str(STATE_TOOL), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        input=stdin,
    )


@pytest.fixture()
def state_file(tmp_path):
    path = tmp_path / "research-state.json"
    path.write_text(
        json.dumps(
            {
                "version": 1,
                "task": {"question": "q", "as_of": None, "phase": "researching"},
                "questions": [],
                "sources": [],
                "claims": [],
                "actions": [],
                "delivery": {"status": "draft"},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return path


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def test_append_assigns_ids_and_persists_keys(state_file):
    batch = {
        "sources": [
            {
                "key": "bili_comment_analysis",
                "title": "B站评论分析",
                "url": "https://example.invalid/a",
                "access": "opened",
                "content": "valid",
                "locator": "第3段",
            }
        ]
    }
    proc = run("append", str(state_file), "--payload", json.dumps(batch, ensure_ascii=False))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    result = json.loads(proc.stdout)
    assert result["saved"] is True
    state = load(state_file)
    assert state["sources"][0]["id"] == "S001"
    assert state["sources"][0]["key"] == "bili_comment_analysis"


def test_cross_batch_reference_by_key_resolves(state_file):
    run(
        "append",
        str(state_file),
        "--payload",
        json.dumps({"sources": [{"key": "reg_doc", "title": "法规", "url": "u1", "access": "opened",
                                 "content": "valid", "locator": "第2条"}]}, ensure_ascii=False),
    )
    claim_batch = {
        "claims": [
            {
                "id": "C001",
                "kind": "fact",
                "decision": "supported",
                "text": "法规要求披露",
                "evidence": [
                    {"source_id": "@reg_doc", "relation": "supports", "reviewed": True,
                     "locator": "第2条", "note": "原文一致"}
                ],
            }
        ]
    }
    proc = run("append", str(state_file), "--payload", json.dumps(claim_batch, ensure_ascii=False))
    assert proc.returncode == 0, proc.stdout
    state = load(state_file)
    assert state["claims"][0]["evidence"][0]["source_id"] == "S001"
    assert json.loads(proc.stdout)["references_resolved"] == 1


def test_unknown_key_aborts_without_writing(state_file):
    before = Path(state_file).read_text(encoding="utf-8")
    bad = {"claims": [{"id": "C001", "kind": "fact", "decision": "supported", "text": "x",
                       "evidence": [{"source_id": "@missing_key", "relation": "supports"}]}]}
    proc = run("append", str(state_file), "--payload", json.dumps(bad, ensure_ascii=False))
    assert proc.returncode == 1
    assert "unknown key" in proc.stdout
    assert Path(state_file).read_text(encoding="utf-8") == before


def test_dangling_literal_id_aborts(state_file):
    before = Path(state_file).read_text(encoding="utf-8")
    bad = {"claims": [{"id": "C011", "kind": "fact", "decision": "supported", "text": "x",
                       "evidence": [{"source_id": "S999", "relation": "supports"}]}]}
    proc = run("append", str(state_file), "--payload", json.dumps(bad, ensure_ascii=False))
    assert proc.returncode == 1
    assert "unknown sources id" in proc.stdout
    assert Path(state_file).read_text(encoding="utf-8") == before


def test_stdin_payload_avoids_heredoc(tmp_path, state_file):
    payload = json.dumps({"sources": [{"key": "k1", "title": "t", "url": "u", "access": "opened",
                                       "content": "valid", "locator": "l"}]}, ensure_ascii=False)
    proc = run("append", str(state_file), "--payload", "-", stdin=payload)
    assert proc.returncode == 0, proc.stdout
    assert load(state_file)["sources"][0]["key"] == "k1"


def test_duplicate_id_requires_upsert(state_file):
    run("append", str(state_file), "--payload",
        json.dumps({"sources": [{"id": "S001", "title": "a", "url": "u", "access": "opened",
                                 "content": "valid", "locator": "l"}]}, ensure_ascii=False))
    dup = json.dumps({"sources": [{"id": "S001", "title": "b", "url": "u", "access": "opened",
                                   "content": "valid", "locator": "l"}]}, ensure_ascii=False)
    assert run("append", str(state_file), "--payload", dup).returncode == 1
    ok = run("append", str(state_file), "--payload", dup, "--upsert")
    assert ok.returncode == 0, ok.stdout
    assert load(state_file)["sources"][0]["title"] == "b"


def test_backfills_keys_on_legacy_state(state_file):
    legacy = load(state_file)
    legacy["sources"] = [{"id": "S001", "title": "t", "url": "u", "access": "opened",
                          "content": "valid", "locator": "l"}]
    Path(state_file).write_text(json.dumps(legacy, ensure_ascii=False), encoding="utf-8")
    proc = run("append", str(state_file), "--payload", json.dumps({"sources": []}))
    assert proc.returncode == 0
    assert json.loads(proc.stdout)["keys_backfilled"] == 1
    assert load(state_file)["sources"][0]["key"] == "S#S001"
