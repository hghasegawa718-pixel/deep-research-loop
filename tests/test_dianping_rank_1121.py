import argparse
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import research_dianping_rank as m


FIXTURE = (Path(__file__).resolve().parent.parent / "assets"
           / "dianping-rank-1.6.121" / "ranklist.html")


def test_decode_real_ranklist_state():
    text = FIXTURE.read_text(encoding="utf-8")
    match = m.STATE_RE.search(text)
    assert match
    decoded = m.decode_state(json.loads(match.group(1)))
    assert decoded["shop_id_count"] >= 150
    assert len(decoded["shop_rows"]) >= 10
    row = decoded["shop_rows"][0]
    assert row["shop_id"] and row["shop_name"] and row["category"]
    assert isinstance(row["price"], (int, float))
    assert row["recommend_reasons"]
    assert decoded["review"]["available"] is False
    assert decoded["review"]["complete"] is False


def test_rank_type_and_no_login_flags():
    assert m.rank_type("https://m.dianping.com/an/ranklist/musteat2023/page/index?cityid=1&ranktype=10") == "must_stay"
    assert m.rank_type(m.DEFAULT_URL) == "must_eat"
    assert m.SCHEMA == "research-dianping-rank-v1"


def test_run_parses_fixture_without_network(monkeypatch, tmp_path):
    raw = FIXTURE.read_bytes()
    monkeypatch.setattr(m, "fetch", lambda *a, **k: (200, raw, m.DEFAULT_URL))
    args = argparse.Namespace(url=m.DEFAULT_URL, output_dir=str(tmp_path),
                              proxy=None, timeout=30)
    assert m.run(args) == 0
    result = json.loads((tmp_path / "dianping-rank-result.json").read_text(encoding="utf-8"))
    assert result["status"] == "ok" and result["complete"] is False
    assert result["discovery"]["shop_id_count"] >= 150
    assert result["page"]["sha256"] == m.sha256(raw)
    assert result["cookies_read"] is False and result["login_or_profile_read"] is False
    assert (tmp_path / "initial-state.json").exists()


def test_run_classifies_verify_shell(monkeypatch, tmp_path):
    body = b"<html><title>verify</title></html>"
    monkeypatch.setattr(m, "fetch", lambda *a, **k: (
        200, body, "https://verify.meituan.com/v2/app/general_page"))
    args = argparse.Namespace(url=m.DEFAULT_URL, output_dir=str(tmp_path),
                              proxy=None, timeout=30)
    assert m.run(args) == 1
    result = json.loads((tmp_path / "dianping-rank-result.json").read_text(encoding="utf-8"))
    assert result["status"] == "failed"
    assert result["error"] == "initial_state_not_found"
    assert result["classified_as"] == "verify_or_login_shell"


def test_output_directory_consumed(monkeypatch, tmp_path):
    (tmp_path / "dianping-rank-result.json").write_text("{}", encoding="utf-8")
    def forbidden(*a, **k):
        raise AssertionError("must not fetch into consumed directory")
    monkeypatch.setattr(m, "fetch", forbidden)
    args = argparse.Namespace(url=m.DEFAULT_URL, output_dir=str(tmp_path),
                              proxy=None, timeout=30)
    assert m.run(args) == 2
