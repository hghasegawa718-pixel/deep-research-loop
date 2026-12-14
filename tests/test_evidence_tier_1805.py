"""Evidence-tier semantics for research_ledger.py and research_grounding_audit.py (stdlib only).

Covers the 1.8.05 change set: snippet/metadata tiers for reviewed edges, evidence
grades, hard-vs-soft citation gates, and the three numeric-drift classes.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_DIR / "scripts"
LEDGER_SCRIPT = _paths.find_script(SCRIPTS_DIR, "research_ledger.py")
AUDIT_SCRIPT = _paths.find_script(SCRIPTS_DIR, "research_grounding_audit.py")

sys.path.insert(0, str(SCRIPTS_DIR))

import research_grounding_audit as grounding_audit  # noqa: E402
import research_ledger as ledger  # noqa: E402


def _run(script: Path, *args: str) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.stdout.strip(), f"Empty stdout. stderr={proc.stderr}"
    return proc.returncode, json.loads(proc.stdout)


def _ledger_state(sources, claims):
    return {
        "version": 1,
        "task": {"question": "承制报价与市场规模", "as_of": "2026-01-01", "phase": "review"},
        "questions": [],
        "sources": sources,
        "claims": claims,
        "actions": [],
        "delivery": {"status": "draft"},
    }


def _snippet_source():
    return {
        "id": "S001",
        "title": "B站评论区摘要（匿名可见）",
        "url": "https://www.bilibili.com/video/BV1xx411c7mD",
        "access": "snippet_verified",
        "content": "valid",
        "locator": "搜索摘要第2条",
    }


def _snippet_claim(quote="承制报价约 432 万元，含素材授权", about="支持“承制报价约 432 万元”这一具体判断"):
    edge = {
        "source_id": "S001",
        "relation": "supports",
        "reviewed": True,
        "locator": "搜索摘要第2条",
        "note": "摘要给出承制报价区间",
    }
    if quote is not None:
        edge["quote"] = quote
    if about is not None:
        edge["about"] = about
    return {
        "id": "C001",
        "kind": "fact",
        "decision": "supported",
        "text": "承制报价约 432 万元",
        "evidence": [edge],
    }


def _fulltext_source(sid="S001", note="原文 12.5 亿元", title="行业报告"):
    return {
        "id": sid,
        "title": title,
        "url": f"https://example.com/{sid.lower()}",
        "access": "opened",
        "content": "valid",
        "locator": "第5页",
        "note": note,
    }


def _fulltext_claim(cid="C001", sid="S001", text="市场规模"):
    return {
        "id": cid,
        "kind": "fact",
        "decision": "supported",
        "text": text,
        "evidence": [
            {
                "source_id": sid,
                "relation": "supports",
                "reviewed": True,
                "locator": "p.5",
                "note": "原文口径",
            }
        ],
    }


# ---------------------------------------------------------------------------
# (a) snippet-level reviewed edge with quote/about passes and grades B
# ---------------------------------------------------------------------------


def test_ledger_snippet_reviewed_edge_with_quote_and_about_grades_b() -> None:
    result = ledger.audit(_ledger_state([_snippet_source()], [_snippet_claim()]))

    assert result["errors"] == []
    assert result["mechanical_pass"] is True
    assert result["claims_grade"] == {"C001": "B"}
    assert result["evidence_mix"] == {"full_text": 0, "snippet": 1, "metadata": 0, "none": 0}
    assert result["snippet_only_supported_claims"] == 1
    assert result["full_text_supported_claims"] == 0
    assert any("supported on snippet/metadata-level evidence only; residual risk must be stated in the manuscript" in w
               for w in result["warnings"])

    # A self-declared stronger grade never overrides the reviewed evidence.
    claim = _snippet_claim()
    claim["evidence_grade"] = "A"
    result = ledger.audit(_ledger_state([_snippet_source()], [claim]))
    assert result["claims_grade"] == {"C001": "B"}
    assert any("declared evidence_grade A is stronger than the reviewed evidence supports (B)" in w
               for w in result["warnings"])

    # A deliberately weaker (conservative) grade is honoured.
    claim = _snippet_claim()
    claim["evidence_grade"] = "c"
    assert ledger.audit(_ledger_state([_snippet_source()], [claim]))["claims_grade"] == {"C001": "C"}


# ---------------------------------------------------------------------------
# (b) snippet-level reviewed edge without quote/about is rejected
# ---------------------------------------------------------------------------


def test_ledger_snippet_reviewed_edge_requires_quote_and_about() -> None:
    for quote, about in ((None, "支持具体判断"), ("摘要原文", None), (None, None)):
        result = ledger.audit(_ledger_state([_snippet_source()], [_snippet_claim(quote=quote, about=about)]))
        assert result["mechanical_pass"] is False
        assert any("snippet evidence needs quote and about" in e for e in result["errors"])

    # Over-long "quote" is not the source's own summary text either.
    result = ledger.audit(_ledger_state([_snippet_source()], [_snippet_claim(quote="摘要" * 400)]))
    assert result["mechanical_pass"] is False
    assert any("snippet evidence needs quote and about" in e for e in result["errors"])


# ---------------------------------------------------------------------------
# (c) metadata-level evidence may not be used to support a claim
# ---------------------------------------------------------------------------


def test_ledger_metadata_level_reviewed_edge_cannot_support() -> None:
    source = {"id": "S001", "title": "视频页元数据", "url": "https://example.com/v", "access": "metadata_only",
              "content": "valid", "locator": "搜索结果页"}
    claim = {
        "id": "C001",
        "kind": "fact",
        "decision": "supported",
        "text": "该视频发布于 2025 年",
        "evidence": [{"source_id": "S001", "relation": "supports", "reviewed": True, "note": "发布日期"}],
    }
    result = ledger.audit(_ledger_state([source], [claim]))

    assert result["mechanical_pass"] is False
    metadata_errors = [e for e in result["errors"] if "metadata_only evidence cannot be used" in e]
    assert len(metadata_errors) == 1
    assert "context" in metadata_errors[0]
    assert "support or contradict" in metadata_errors[0]
    # The rejected edge cannot upgrade the claim: no reviewed evidence remains.
    assert result["claims_grade"] == {"C001": "D"}
    assert any("lacks reviewed support" in e for e in result["errors"])

    # context is the one allowed relation; it grades C, and a context-only claim
    # still cannot satisfy decision="supported".
    claim["evidence"][0]["relation"] = "context"
    result = ledger.audit(_ledger_state([source], [claim]))
    assert result["claims_grade"] == {"C001": "C"}
    assert result["errors"] == ["C001: supported claim lacks reviewed support or explicit premises"]


# ---------------------------------------------------------------------------
# (d)/(e) audit: snippet-only citation is soft; hard_pass follows hard items only
# ---------------------------------------------------------------------------


def _audit_fixture(tmp_path: Path, manuscript_body: str, sources, claims):
    state_path = tmp_path / "research-state.json"
    state_path.write_text(json.dumps(_ledger_state(sources, claims), ensure_ascii=False, indent=2), encoding="utf-8")
    manuscript_path = tmp_path / "report.md"
    manuscript_path.write_text("# 报告\n\n" + manuscript_body, encoding="utf-8")
    return state_path, manuscript_path


def test_audit_snippet_citation_is_soft_not_hard(tmp_path: Path) -> None:
    state_path, manuscript_path = _audit_fixture(
        tmp_path,
        "承制报价按摘要口径约为 432 万元。[S001]\n",
        [_snippet_source()],
        [_snippet_claim()],
    )
    code, res = _run(AUDIT_SCRIPT, "audit", "--manuscript", str(manuscript_path), "--state", str(state_path))
    assert code == 0

    assert res["summary"]["hard_pass"] is True
    assert res["summary"]["strict_pass"] is False
    assert res["summary"]["hard_pass_mode"] == "hard_only"
    assert res["flags"]["inaccessible_citations"] == []
    assert res["flags"]["dangling_citations"] == []
    assert res["flags"]["uncited_high_risk"] == []
    assert res["flags"]["caliber_mismatches"] == []

    soft = res["flags"]["snippet_level_citations"]
    assert [s["source_id"] for s in soft] == ["S001"]
    assert soft[0]["severity"] == "soft" and soft[0]["tier"] == "snippet"
    # Old key keeps working: it is the union of hard + soft, never a second gate.
    assert [u["source_id"] for u in res["flags"]["unreviewed_citations"]] == ["S001"]
    assert res["summary"]["unreviewed_citation_count"] == 1
    assert res["summary"]["snippet_level_citation_count"] == 1
    assert res["summary"]["inaccessible_citation_count"] == 0
    assert res["summary"]["full_text_ratio"] == 0.0
    assert res["summary"]["evidence_mix"] == {"full_text": 0, "snippet": 1, "metadata": 0, "none": 0}


def test_audit_strict_fulltext_flag_restores_old_gate(tmp_path: Path) -> None:
    state_path, manuscript_path = _audit_fixture(
        tmp_path,
        "承制报价按摘要口径约为 432 万元。[S001]\n",
        [_snippet_source()],
        [_snippet_claim()],
    )
    code, res = _run(
        AUDIT_SCRIPT, "audit", "--manuscript", str(manuscript_path), "--state", str(state_path), "--strict-fulltext"
    )
    assert code == 0
    assert res["summary"]["hard_pass"] is False
    assert res["summary"]["strict_pass"] is False
    assert res["summary"]["hard_pass_mode"] == "strict_fulltext"
    assert "strict_fulltext" in res["summary"]["scope"]


# ---------------------------------------------------------------------------
# (f) derived expressions are recompute-required, not blind-check
# ---------------------------------------------------------------------------


def test_audit_derived_expression_is_flagged_as_derived_recompute_required(tmp_path: Path) -> None:
    state_path, manuscript_path = _audit_fixture(
        tmp_path,
        "按 1715×10000÷3.97 折算，承制报价折合约 432 万元。[S001]\n",
        [_fulltext_source()],
        [_fulltext_claim()],
    )
    code, res = _run(AUDIT_SCRIPT, "audit", "--manuscript", str(manuscript_path), "--state", str(state_path))
    assert code == 0

    assert res["summary"]["hard_pass"] is True
    drifts = res["flags"]["numeric_drift_candidates"]
    assert len(drifts) == 1
    entry = drifts[0]
    assert entry["status"] == "derived_recompute_required"
    assert entry["hint"] == "句内含派生标记，应按算式复核而非按原文比对"
    assert {"×", "÷"} <= set(entry["derived_markers"])
    assert entry["matched_formula"] is None
    assert [d["index"] for d in res["flags"]["derived_numeric_check"]] == [entry["index"]]


# ---------------------------------------------------------------------------
# (g) calc receipts turn formula outputs into computed_ok (and demand cited inputs)
# ---------------------------------------------------------------------------


def _calc_receipt() -> dict:
    return {
        "schema": "drl-calc-receipt-v1",
        "name": "承制报价换算",
        "primary_formula": "承制报价",
        "inputs": {
            "单价": {"value": 1715, "low": 1500, "high": 1800, "source_id": "S001"},
            "汇率": {"value": 3.97, "source_id": "S002"},
        },
        "scenarios": {
            "bear": {"承制报价": 4000000.0},
            "base": {"承制报价": 4319899.24},
            "bull": {"承制报价": 4600000.0},
        },
    }


def test_audit_calc_receipt_marks_computed_numbers(tmp_path: Path) -> None:
    receipt_path = tmp_path / "calc-receipt.json"
    receipt_path.write_text(json.dumps(_calc_receipt(), ensure_ascii=False, indent=2), encoding="utf-8")
    sources = [_fulltext_source("S001", note="单价 1715 元"), _fulltext_source("S002", note="汇率 3.97"),
               _fulltext_source("S003", note="第三方媒体口径")]
    claims = [_fulltext_claim("C001", "S001"), _fulltext_claim("C002", "S002"), _fulltext_claim("C003", "S003")]
    state_path, manuscript_path = _audit_fixture(
        tmp_path,
        "承制报价按收据口径为 4,320,000 元。[S001]\n"
        "承制报价按收据口径为 4,320,000 元。[S003]\n",
        sources,
        claims,
    )
    code, res = _run(
        AUDIT_SCRIPT, "audit", "--manuscript", str(manuscript_path), "--state", str(state_path),
        "--calc-receipt", str(receipt_path),
    )
    assert code == 0
    assert res["summary"]["calc_receipt_count"] == 1

    drifts = {d["cited_sources"][0]: d for d in res["flags"]["numeric_drift_candidates"]}
    cited = drifts["S001"]
    assert cited["status"] == "computed_ok"
    assert cited["number_status"]["4,320,000"] == "computed_ok"
    assert cited["matched_formula"] == "承制报价"

    uncited = drifts["S003"]
    assert uncited["status"] == "computed_but_uncited_inputs"
    assert uncited["number_status"]["4,320,000"] == "computed_but_uncited_inputs"
    assert uncited["matched_formula"] == "承制报价"

    # Receipt evidence never hides the sentence from the blind reviewer.
    assert {d["index"] for d in res["flags"]["derived_numeric_check"]} == {
        d["index"] for d in res["flags"]["numeric_drift_candidates"]
    }


# ---------------------------------------------------------------------------
# (h)/(i) unit-scale variants vs genuinely wrong numbers
# ---------------------------------------------------------------------------


def test_audit_unit_scale_variant_for_tenfold_difference(tmp_path: Path) -> None:
    state_path, manuscript_path = _audit_fixture(
        tmp_path,
        "国内承制市场规模为 125 亿元。[S001]\n",
        [_fulltext_source()],
        [_fulltext_claim()],
    )
    code, res = _run(AUDIT_SCRIPT, "audit", "--manuscript", str(manuscript_path), "--state", str(state_path))
    assert code == 0

    entries = {tuple(d["missing_numbers"]): d for d in res["flags"]["numeric_drift_candidates"]}
    scaled = entries[("125",)]
    assert scaled["status"] == "unit_scale_variant"
    assert scaled["unit_scale_k"] == {"125": 1}
    assert scaled["hint"] == "疑似单位/量级换算，需人工确认 万/千/百万 口径"
    assert scaled["number_status"] == {"125": "unit_scale_variant"}


def test_audit_genuinely_wrong_number_still_needs_blind_check(tmp_path: Path) -> None:
    state_path, manuscript_path = _audit_fixture(
        tmp_path,
        "国内承制市场规模为 77 亿元。[S001]\n",
        [_fulltext_source()],
        [_fulltext_claim()],
    )
    code, res = _run(AUDIT_SCRIPT, "audit", "--manuscript", str(manuscript_path), "--state", str(state_path))
    assert code == 0

    drifts = res["flags"]["numeric_drift_candidates"]
    assert len(drifts) == 1
    wrong = drifts[0]
    assert wrong["missing_numbers"] == ["77"]
    assert wrong["status"] == "needs_blind_check"
    assert wrong["number_status"] == {"77": "needs_blind_check"}
    assert "unit_scale_k" not in wrong
    assert res["flags"]["derived_numeric_check"] == []
