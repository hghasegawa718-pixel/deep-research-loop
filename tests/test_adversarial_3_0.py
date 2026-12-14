"""Offline pytest suite for deep-research-loop 3.0.0 adversarial verification scripts."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_DIR / "scripts"
ACH_SCRIPT = _paths.find_script(SCRIPTS_DIR, "research_ach.py")
AUDIT_SCRIPT = _paths.find_script(SCRIPTS_DIR, "research_grounding_audit.py")
GAIN_SCRIPT = _paths.find_script(SCRIPTS_DIR, "research_info_gain.py")


def _run(script: Path, *args: str) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.stdout.strip(), f"Empty stdout. stderr={proc.stderr}"
    payload = json.loads(proc.stdout)
    return proc.returncode, payload


# ---------------------------------------------------------------------------
# 1. research_ach.py tests
# ---------------------------------------------------------------------------


def test_ach_init_no_overwrite_and_force(tmp_path: Path) -> None:
    ach_path = tmp_path / "ach.json"
    code, res = _run(ACH_SCRIPT, "init", "--question", "测试问题", "--out", str(ach_path))
    assert code == 0
    assert res["schema"] == "research-ach-v3.0"
    assert ach_path.exists()

    # Refuses overwrite without --force.
    code2, res2 = _run(ACH_SCRIPT, "init", "--question", "覆盖问题", "--out", str(ach_path))
    assert code2 == 2
    assert res2["ok"] is False

    # Overwrites with --force.
    code3, res3 = _run(ACH_SCRIPT, "init", "--question", "覆盖问题", "--out", str(ach_path), "--force")
    assert code3 == 0
    assert res3["question"] == "覆盖问题"


def test_ach_elimination_diagnosticity_calibration_and_md(tmp_path: Path) -> None:
    ach_path = tmp_path / "ach.json"
    md_path = tmp_path / "matrix.md"

    assert _run(ACH_SCRIPT, "init", "--question", "某技术路线为何在2025年市占率下滑？", "--out", str(ach_path))[0] == 0
    assert _run(ACH_SCRIPT, "add-hypothesis", "--file", str(ach_path), "--id", "H1", "--text", "成本过高导致客户流失", "--prior", "0.6")[0] == 0
    assert _run(ACH_SCRIPT, "add-hypothesis", "--file", str(ach_path), "--id", "H2", "--text", "供应链产能受限而非需求不足", "--prior", "0.4")[0] == 0

    # Add 12 evidence items:
    # E01..E10: consistent with H1 (10 consistent); E01..E02 also consistent with H2, E03..E10 neutral for H2.
    # E11..E12: strongly_inconsistent with H1 (2 strongly_inconsistent), neutral for H2.
    # Thus H1 has 10 consistent + 2 strongly_inconsistent (inconsistency_score=4, ach_score=-4).
    # H2 has 2 consistent + 0 inconsistent (inconsistency_score=0, ach_score=0).
    # Heuer ACH rule: H2 MUST beat H1!
    for i in range(1, 13):
        eid = f"E{i:02d}"
        code, _ = _run(
            ACH_SCRIPT,
            "add-evidence",
            "--file",
            str(ach_path),
            "--id",
            eid,
            "--source-id",
            f"S{i:03d}",
            "--text",
            f"证据条目 {i}",
            "--tier",
            "T1_primary_measurement" if i >= 11 else "T3_multi_independent",
            "--origin-family",
            f"org_{i}",
            "--measurement-family",
            f"meas_{i}",
        )
        assert code == 0

    # E01, E02: identical rating (consistent) for both H1 and H2 -> diagnosticity == 0.
    for eid in ("E01", "E02"):
        assert _run(ACH_SCRIPT, "score", "--file", str(ach_path), "--evidence", eid, "--hypothesis", "H1", "--rating", "consistent")[0] == 0
        assert _run(ACH_SCRIPT, "score", "--file", str(ach_path), "--evidence", eid, "--hypothesis", "H2", "--rating", "consistent")[0] == 0

    # E03..E10: consistent for H1, neutral for H2.
    for i in range(3, 11):
        eid = f"E{i:02d}"
        assert _run(ACH_SCRIPT, "score", "--file", str(ach_path), "--evidence", eid, "--hypothesis", "H1", "--rating", "consistent")[0] == 0
        assert _run(ACH_SCRIPT, "score", "--file", str(ach_path), "--evidence", eid, "--hypothesis", "H2", "--rating", "neutral")[0] == 0

    # E11, E12: strongly_inconsistent for H1, neutral for H2 -> separates top hypotheses strongly!
    for eid in ("E11", "E12"):
        assert _run(ACH_SCRIPT, "score", "--file", str(ach_path), "--evidence", eid, "--hypothesis", "H1", "--rating", "strongly_inconsistent", "--note", "一手财报证伪")[0] == 0
        assert _run(ACH_SCRIPT, "score", "--file", str(ach_path), "--evidence", eid, "--hypothesis", "H2", "--rating", "neutral")[0] == 0

    # Evaluate BEFORE calibration -> flags uncalibrated top hypothesis & missing falsification trigger.
    code, ev1 = _run(ACH_SCRIPT, "evaluate", "--file", str(ach_path))
    assert code == 0
    assert ev1["ranking"][0]["id"] == "H2"
    assert ev1["ranking"][0]["ach_score"] == 0
    assert ev1["ranking"][0]["counts"]["consistent"] == 2
    assert ev1["ranking"][1]["id"] == "H1"
    assert ev1["ranking"][1]["ach_score"] == -4
    assert ev1["ranking"][1]["counts"]["consistent"] == 10
    assert ev1["ranking"][1]["counts"]["strongly_inconsistent"] == 2

    # Diagnosticity checks.
    assert "E01" in ev1["flags"]["non_diagnostic_evidence"]
    assert "E02" in ev1["flags"]["non_diagnostic_evidence"]
    diag_map = {d["id"]: d for d in ev1["evidence_diagnostics"]}
    assert diag_map["E01"]["diagnosticity"] == 0.0
    assert diag_map["E11"]["diagnosticity"] > diag_map["E03"]["diagnosticity"]
    assert diag_map["E11"]["separates_top_hypotheses"] is True

    # Calibration flags before calibrating.
    assert "H2" in ev1["flags"]["uncalibrated_top_hypotheses"]
    assert "H2" in ev1["flags"]["missing_falsification_triggers"]

    # Calibrate H2 with empty falsification first -> still flagged in missing_falsification_triggers.
    assert _run(
        ACH_SCRIPT,
        "calibrate",
        "--file",
        str(ach_path),
        "--hypothesis",
        "H2",
        "--tier",
        "T1_primary_measurement",
        "--confidence-band",
        "medium_55_75",
        "--falsification",
        "   ",
    )[0] == 0
    _, ev2 = _run(ACH_SCRIPT, "evaluate", "--file", str(ach_path))
    assert ev2["flags"]["uncalibrated_top_hypotheses"] == []
    assert "H2" in ev2["flags"]["missing_falsification_triggers"]

    # Provide real falsification trigger and export markdown.
    assert _run(
        ACH_SCRIPT,
        "calibrate",
        "--file",
        str(ach_path),
        "--hypothesis",
        "H2",
        "--tier",
        "T1_primary_measurement",
        "--confidence-band",
        "high_80_95",
        "--falsification",
        "若2026年Q1产能利用率低于70%且库存上升，则推翻H2",
    )[0] == 0
    code3, ev3 = _run(ACH_SCRIPT, "evaluate", "--file", str(ach_path), "--out-md", str(md_path))
    assert code3 == 0
    assert ev3["flags"]["missing_falsification_triggers"] == []
    assert ev3["flags"]["missing_cells"] == []
    assert md_path.exists()
    md_text = md_path.read_text(encoding="utf-8")
    assert "ACH 诊断矩阵" in md_text
    assert "H2" in md_text and "II (-2)" in md_text


def test_ach_error_exit_codes(tmp_path: Path) -> None:
    ach_path = tmp_path / "ach.json"
    _run(ACH_SCRIPT, "init", "--question", "Q", "--out", str(ach_path))
    _run(ACH_SCRIPT, "add-hypothesis", "--file", str(ach_path), "--id", "H1", "--text", "A")
    # Duplicate hypothesis ID -> exit 2.
    code, err = _run(ACH_SCRIPT, "add-hypothesis", "--file", str(ach_path), "--id", "H1", "--text", "B")
    assert code == 2
    assert err["ok"] is False
    # Scoring unknown evidence -> exit 2.
    code2, err2 = _run(ACH_SCRIPT, "score", "--file", str(ach_path), "--evidence", "E99", "--hypothesis", "H1", "--rating", "consistent")
    assert code2 == 2
    assert err2["ok"] is False


# ---------------------------------------------------------------------------
# 2. research_grounding_audit.py tests
# ---------------------------------------------------------------------------


def test_grounding_audit_full_pipeline(tmp_path: Path) -> None:
    local_source = tmp_path / "filing.txt"
    local_source.write_text("2025年营收达到 1,250 亿元，毛利率为 3.14%。", encoding="utf-8")

    state = {
        "version": 1,
        "task": {"question": "公司财务表现如何？", "as_of": "2026-01-01", "phase": "review"},
        "questions": [{"id": "Q1", "text": "2025年营收", "critical": True, "status": "answered", "claim_ids": ["C001"]}],
        "sources": [
            {
                "id": "S001",
                "title": "2025年报原文",
                "url": str(local_source),
                "access": "opened",
                "content": "valid",
                "locator": "第12页",
            },
            {
                "id": "S002",
                "title": "未审阅摘要新闻",
                "url": "https://example.com/news",
                "access": "snippet_only",
                "content": "valid",
                "locator": "搜索摘要",
            },
            {
                "id": "S003",
                "title": "官方公告",
                "url": "https://example.com/ann",
                "access": "opened",
                "content": "valid",
                "locator": "第3段",
            },
        ],
        "claims": [
            {
                "id": "C001",
                "kind": "fact",
                "decision": "supported",
                "text": "2025年营收为1250亿元，毛利率3.14%。",
                "resolution": "主Agent内部推理备注不应出现在盲审包中",
                "alternatives": ["主Agent备选解释"],
                "evidence": [
                    {"source_id": "S001", "relation": "supports", "reviewed": True, "locator": "p.12", "note": "营收1250亿元"},
                    {"source_id": "S003", "relation": "supports", "reviewed": True, "locator": "p.3", "note": "同比增长10%"},
                ],
            }
        ],
        "actions": [
            {"id": "A1", "kind": "search", "status": "completed", "summary": "主Agent内部检索链，必须从盲审包剥离"}
        ],
        "delivery": {"status": "draft"},
    }
    state_path = tmp_path / "research-state.json"
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

    manuscript = """# 财务分析报告

```python
# 代码块中的数字 99999 不应被审计
x = 3.14
```

2025年公司营收达到1250亿元，毛利率为3.14%。[S001]
然而2025年净利润暴增88%，证明扩张策略完全成功。
官方公告称营收同比增长42%[S003]。
此外，Dr. Smith (e.g. in Q3) noted a 5.25% gain [S002] and cited an unknown source [S999].

## 参考文献
- [S001] 2025年报原文 999999
"""
    manuscript_path = tmp_path / "report.md"
    manuscript_path.write_text(manuscript, encoding="utf-8")

    calibers = [
        {
            "claim_id": "C001",
            "metric": "毛利率",
            "value": 3.14,
            "unit": "%",
            "denominator": "总营收",
            "population": "合并报表",
            "window": "FY2025",
            "definition": "GAAP",
            "source_id": "S001",
        },
        {
            "claim_id": "C002",
            "metric": "毛利率",
            "value": 5.25,
            "unit": "%",
            "denominator": "净营收",
            "population": "母公司单体",
            "window": "2025Q3",
            "definition": "Non-GAAP",
            "source_id": "S003",
        },
    ]
    calibers_path = tmp_path / "calibers.json"
    calibers_path.write_text(json.dumps(calibers, ensure_ascii=False, indent=2), encoding="utf-8")

    out_json = tmp_path / "audit.json"
    rt_packet_path = tmp_path / "red_team_packet.json"

    code, res = _run(
        AUDIT_SCRIPT,
        "audit",
        "--manuscript",
        str(manuscript_path),
        "--state",
        str(state_path),
        "--calibers",
        str(calibers_path),
        "--out-json",
        str(out_json),
        "--red-team-packet",
        str(rt_packet_path),
    )
    assert code == 0
    assert out_json.exists()
    assert rt_packet_path.exists()

    # Check sentence splitting preserved decimals (3.14, 5.25) and abbreviations (Dr., e.g.) and stripped code/refs.
    all_hr_texts = [s["text"] for s in res["high_risk_sentences"]]
    assert any("3.14%" in t and "[S001]" in t for t in all_hr_texts)
    assert any("Dr. Smith (e.g. in Q3) noted a 5.25%" in t for t in all_hr_texts)
    assert not any("99999" in t for t in all_hr_texts)

    # 1. Uncited high-risk sentence detected (88%, 证明).
    uncited = res["flags"]["uncited_high_risk"]
    assert len(uncited) == 1
    assert "88%" in uncited[0]["text"]

    # 2. Dangling citation S999 detected.
    dangling = res["flags"]["dangling_citations"]
    assert [d["source_id"] for d in dangling] == ["S999"]

    # 3. Unreviewed citation S002 detected (snippet_only + no reviewed edge).
    unreviewed = res["flags"]["unreviewed_citations"]
    assert [u["source_id"] for u in unreviewed] == ["S002"]

    # 4. Numeric drift: S001 sentence has 1250 and 3.14 which ARE in local_source -> NOT flagged!
    #    S003 sentence has 42% which is NOT in S003 note ("10%") -> flagged as needs_blind_check!
    drifts = res["flags"]["numeric_drift_candidates"]
    s003_drifts = [d for d in drifts if "S003" in d["cited_sources"]]
    assert len(s003_drifts) == 1
    assert s003_drifts[0]["status"] == "needs_blind_check"
    assert "42%" in s003_drifts[0]["missing_numbers"]
    assert not any("S001" in d["cited_sources"] for d in drifts)

    # 5. Caliber mismatch detected on denominator, population, window.
    mismatches = res["flags"]["caliber_mismatches"]
    assert len(mismatches) == 1
    assert set(mismatches[0]["fields_differing"]) == {"denominator", "population", "window"}

    # 6. Blind Red-Team packet strips actions and main-agent reasoning.
    rt = json.loads(rt_packet_path.read_text(encoding="utf-8"))
    assert "actions" not in rt
    assert "questions" not in rt
    assert "delivery" not in rt
    assert rt["task"] == {"question": "公司财务表现如何？"}
    assert "resolution" not in rt["claims"][0]
    assert "alternatives" not in rt["claims"][0]
    assert len(rt["flagged_drift_candidates"]) == len(drifts)


# ---------------------------------------------------------------------------
# 3. research_info_gain.py tests
# ---------------------------------------------------------------------------


def test_info_gain_and_stagnation(tmp_path: Path) -> None:
    state = {
        "version": 1,
        "task": {"question": "测试信息增益", "as_of": "2026-01-01", "phase": "researching"},
        "questions": [],
        "sources": [
            # fact_key marks these three as one fact seen three ways. Without it the
            # fact-signature heuristic sees three different titles and (correctly)
            # refuses to call them duplicates — the semantic judgement is the ledger's job.
            {"id": "S001", "title": "一手A", "url": "https://a.example", "access": "opened", "content": "valid", "origin_family": "fam_a", "measurement_family": "meas_1", "fact_key": "fact_a"},
            {"id": "S002", "title": "转述A1", "url": "https://a1.example", "access": "snippet_only", "content": "valid", "origin_family": "fam_a", "measurement_family": "meas_1", "fact_key": "fact_a"},
            {"id": "S003", "title": "转述A2", "url": "https://a2.example", "access": "opened", "content": "valid", "origin_family": "fam_a", "measurement_family": "meas_1", "fact_key": "fact_a"},
        ],
        "claims": [
            {"id": "C001", "kind": "fact", "decision": "supported", "text": "某事实", "evidence": [{"source_id": "S001", "relation": "supports", "reviewed": True}]}
        ],
        "actions": [
            {"id": "A1", "kind": "search", "status": "completed", "result_source_ids": ["S001"]},
            {"id": "A2", "kind": "search", "status": "completed", "result_source_ids": ["S002"]},
            {"id": "A3", "kind": "read", "status": "completed", "result_source_ids": ["S003"]},
        ],
        "delivery": {"status": "draft"},
    }
    state_path = tmp_path / "state.json"
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

    code, res = _run(GAIN_SCRIPT, "gain", "--state", str(state_path), "--window", "2")
    assert code == 0
    assert res["stagnant"] is True
    assert res["stagnant_window_actions"] == ["A2", "A3"]
    assert res["per_action"][0]["marginal"]["new_origin_families"] == 1
    assert res["per_action"][0]["marginal"]["new_measurement_families"] == 1
    assert res["per_action"][1]["marginal"]["new_origin_families"] == 0
    assert res["per_action"][2]["marginal"]["newly_opened_sources"] == 1
    assert res["per_action"][2]["marginal"]["new_origin_families"] == 0

    strategies = {p["strategy"] for p in res["pivot_recommendations"]}
    assert "cross_lingual_primary_query" in strategies
    assert "red_team_counter_search" in strategies
    assert "access_ladder_escalation" in strategies

    # Adding a new contradiction in A4 breaks stagnation.
    state["sources"].append(
        {"id": "S004", "title": "反证源", "url": "https://b.example", "access": "opened", "content": "valid", "origin_family": "fam_a", "measurement_family": "meas_1"}
    )
    state["claims"][0]["evidence"].append(
        {"source_id": "S004", "relation": "contradicts", "reviewed": True, "note": "反证"}
    )
    state["actions"].append(
        {"id": "A4", "kind": "read", "status": "completed", "result_source_ids": ["S004"], "changed_claim_ids": ["C001"]}
    )
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    code2, res2 = _run(GAIN_SCRIPT, "gain", "--state", str(state_path), "--window", "2")
    assert code2 == 0
    assert res2["stagnant"] is False
    assert res2["per_action"][3]["marginal"]["new_contradictions"] == 1


def test_living_research_diff(tmp_path: Path) -> None:
    old_state = {
        "version": 1,
        "task": {"question": "模型基准表现", "as_of": "2026-01-01", "phase": "completed"},
        "questions": [
            {"id": "Q1", "text": "吞吐量是否领先", "critical": True, "status": "answered", "claim_ids": ["C001"]},
            {"id": "Q2", "text": "长上下文衰减", "critical": True, "status": "open", "claim_ids": []},
        ],
        "sources": [
            {"id": "S001", "title": "官方博客", "url": "https://a.example", "access": "opened", "content": "valid"},
            {"id": "S002", "title": "旧报告", "url": "https://old.example", "access": "snippet_only", "content": "valid"},
        ],
        "claims": [
            {
                "id": "C001",
                "kind": "fact",
                "decision": "supported",
                "text": "吞吐量领先20%",
                "evidence": [{"source_id": "S001", "relation": "supports", "reviewed": True}],
            }
        ],
        "actions": [],
        "delivery": {"status": "validated"},
    }
    new_state = {
        "version": 1,
        "task": {"question": "模型基准表现", "as_of": "2026-03-01", "phase": "review"},
        "questions": [
            {"id": "Q1", "text": "吞吐量是否领先", "critical": True, "status": "limited", "claim_ids": ["C001"]},
            {"id": "Q2", "text": "长上下文衰减", "critical": True, "status": "answered", "claim_ids": ["C002"]},
        ],
        "sources": [
            {"id": "S001", "title": "官方博客", "url": "https://a.example", "access": "opened", "content": "valid"},
            {"id": "S003", "title": "第三方复现评测", "url": "https://c.example", "access": "opened", "content": "valid"},
        ],
        "claims": [
            {
                "id": "C001",
                "kind": "fact",
                "decision": "disputed",
                "text": "吞吐量领先20%",
                "evidence": [
                    {"source_id": "S001", "relation": "supports", "reviewed": True},
                    {"source_id": "S003", "relation": "contradicts", "reviewed": True, "note": "同硬件复现仅领先3%"},
                ],
            },
            {
                "id": "C002",
                "kind": "fact",
                "decision": "supported",
                "text": "128k上下文下召回率下降12%",
                "evidence": [{"source_id": "S003", "relation": "supports", "reviewed": True}],
            },
        ],
        "actions": [],
        "delivery": {"status": "partial"},
    }
    old_path = tmp_path / "old.json"
    new_path = tmp_path / "new.json"
    md_path = tmp_path / "diff.md"
    old_path.write_text(json.dumps(old_state, ensure_ascii=False, indent=2), encoding="utf-8")
    new_path.write_text(json.dumps(new_state, ensure_ascii=False, indent=2), encoding="utf-8")

    code, diff = _run(GAIN_SCRIPT, "diff", "--old", str(old_path), "--new", str(new_path), "--out-md", str(md_path))
    assert code == 0
    assert diff["as_of"] == {"old": "2026-01-01", "new": "2026-03-01"}
    assert [s["id"] for s in diff["sources"]["added"]] == ["S003"]
    assert [s["id"] for s in diff["sources"]["removed"]] == ["S002"]
    assert diff["claims"]["decision_transitions"] == [
        {"id": "C001", "text": "吞吐量领先20%", "from": "supported", "to": "disputed"}
    ]
    assert len(diff["contradictions"]["added"]) == 1
    assert diff["contradictions"]["added"][0]["source_id"] == "S003"
    assert [q["id"] for q in diff["critical_questions"]["open"]] == ["Q1"]
    assert [q["id"] for q in diff["critical_questions"]["answered"]] == ["Q2"]

    assert md_path.exists()
    md_text = md_path.read_text(encoding="utf-8")
    assert "Living Research Diff" in md_text
    assert "`supported` -> `disputed`" in md_text
