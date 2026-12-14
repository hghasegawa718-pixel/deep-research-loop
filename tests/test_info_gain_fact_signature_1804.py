"""信息增益事实签名（defect 1804）：同一事实的三家转述不算三条证据。

事故原话：`info_gain` 按 `origin_family` / `measurement_family` 的**字符串新颖度**计数，
只要记录任何新来源就重置计数器；现实是每轮都能找到"新的媒体转述同一事实"，
"连续 N 轮无新证据"永远触发不了，最后只能靠空动作收敛。

这里锁住：事实签名去重、`duplicate_transcriptions`、`new_fact_signatures`、
`stagnant` 新口径、`totals.unique_fact_signatures` / `duplicate_source_count`、
`--ignore-duplicates` 的旧语义回滚，以及 `diff` 子命令行为不变。
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import research_info_gain as rig  # noqa: E402

GAIN_SCRIPT = _paths.find_script(SCRIPTS_DIR, "research_info_gain.py")

SAME_FACT_TITLES = [
    "宁德时代第三季度净利润同比增长32% - 36氪",
    "宁德时代第三季度净利润同比增长32%_新浪财经",
    "宁德时代第三季度净利润同比增长32% | TechCrunch",
]
DIFFERENT_FACT_TITLE = "宁德时代第三季度净利润同比下降12% - 财新"


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _source(sid: str, title: str, origin_family: str, measurement_family: str, access: str = "opened") -> dict:
    return {
        "id": sid,
        "title": title,
        "url": f"https://example.com/{sid}",
        "access": access,
        "content": "valid",
        "locator": "正文第 2 段",
        "origin_family": origin_family,
        "measurement_family": measurement_family,
    }


def _syndication_state(include_second_fact: bool = False) -> dict:
    """三家媒体转发同一事实：标题不同（媒体前后缀）、数字相同（32%）。"""
    sources = [
        _source("S101", SAME_FACT_TITLES[0], "36kr_news", "reported_net_profit"),
        _source("S102", SAME_FACT_TITLES[1], "sina_finance", "media_repost"),
        _source("S103", SAME_FACT_TITLES[2], "techcrunch", "media_repost"),
    ]
    actions = [
        {"id": "A1", "kind": "search", "status": "completed", "result_source_ids": ["S101"]},
        {"id": "A2", "kind": "read", "status": "completed", "result_source_ids": ["S102"]},
        {"id": "A3", "kind": "read", "status": "completed", "result_source_ids": ["S103"]},
    ]
    if include_second_fact:
        sources.append(_source("S104", DIFFERENT_FACT_TITLE, "caixin", "reported_net_profit"))
        actions.append({"id": "A4", "kind": "read", "status": "completed", "result_source_ids": ["S104"]})
    return {
        "version": 1,
        "task": {"question": "宁德时代三季度利润", "as_of": "2026-12-10", "phase": "researching"},
        "questions": [],
        "sources": sources,
        "claims": [],
        "actions": actions,
        "delivery": {"status": "draft"},
    }


def _legacy_state() -> dict:
    """旧测试 test_adversarial_3_0::test_info_gain_and_stagnation 的三条来源。"""
    return {
        "version": 1,
        "task": {"question": "测试信息增益", "as_of": "2026-01-01", "phase": "researching"},
        "questions": [],
        "sources": [
            _source("S001", "一手A", "fam_a", "meas_1"),
            _source("S002", "转述A1", "fam_a", "meas_1", access="snippet_only"),
            _source("S003", "转述A2", "fam_a", "meas_1"),
        ],
        "claims": [
            {
                "id": "C001",
                "kind": "fact",
                "decision": "supported",
                "text": "某事实",
                "evidence": [{"source_id": "S001", "relation": "supports", "reviewed": True}],
            }
        ],
        "actions": [
            {"id": "A1", "kind": "search", "status": "completed", "result_source_ids": ["S001"]},
            {"id": "A2", "kind": "search", "status": "completed", "result_source_ids": ["S002"]},
            {"id": "A3", "kind": "read", "status": "completed", "result_source_ids": ["S003"]},
        ],
        "delivery": {"status": "draft"},
    }


def _write_state(tmp_path: Path, state: dict) -> Path:
    path = tmp_path / "research-state.json"
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _run_cli(*args: str) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, str(GAIN_SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    payload = json.loads(proc.stdout) if proc.stdout.strip() else {}
    return proc.returncode, payload


# ---------------------------------------------------------------------------
# fact_signature：标题噪声抹平，数字不同则不同事
# ---------------------------------------------------------------------------


def test_fact_signature_collapses_media_transcriptions() -> None:
    signatures = {rig.fact_signature({"title": title}) for title in SAME_FACT_TITLES}
    assert len(signatures) == 1, signatures
    assert signatures.pop() == rig.fact_signature({"title": SAME_FACT_TITLES[0]})

    # 同一事实换个写法（全角括号噪声 / URL / 【】前缀）仍是同一签名
    variants = [
        "宁德时代第三季度净利润同比增长32%（附链接）",
        "【36氪】宁德时代第三季度净利润同比增长 32%",
        "https://36kr.com/p/123 宁德时代第三季度净利润同比增长32%",
    ]
    assert {rig.fact_signature({"title": v}) for v in variants} == {rig.fact_signature({"title": SAME_FACT_TITLES[0]})}

    # 数字不同 → 不同事实
    assert rig.fact_signature({"title": DIFFERENT_FACT_TITLE}) != rig.fact_signature({"title": SAME_FACT_TITLES[0]})

    parts = rig.fact_signature_parts({"title": SAME_FACT_TITLES[1]})
    assert parts["numbers"] == ["32"]
    assert parts["title_core"] == "宁德时代第三季度净利润同比增长 32"
    assert parts["ngrams"] == sorted(parts["ngrams"])
    assert 0 < len(parts["ngrams"]) <= 8


# ---------------------------------------------------------------------------
# 三家里只有一条算新事实
# ---------------------------------------------------------------------------


def test_only_one_fact_out_of_three_transcriptions() -> None:
    out = rig.compute_info_gain(_syndication_state(), window=2)

    assert out["fact_signature_mode"] == "enabled"
    assert out["totals"]["unique_fact_signatures"] == 1
    assert out["totals"]["duplicate_source_count"] == 2
    assert len(out["duplicate_transcriptions"]) == 2

    first, second, third = out["per_action"]
    assert first["marginal"]["new_fact_signatures"] == 1
    assert first["marginal"]["fact_signatures_added"] == ["S101"]
    assert first["marginal"]["duplicate_transcriptions"] == []
    # 三个来源即便家族字符串不同，也只有一个事实
    assert second["marginal"]["new_fact_signatures"] == 0
    assert third["marginal"]["new_fact_signatures"] == 0
    assert second["marginal"]["new_distinct_sources"] == 1

    # duplicate_of 指回第一家
    dup2 = second["marginal"]["duplicate_transcriptions"][0]
    assert dup2["source_id"] == "S102"
    assert dup2["duplicate_of"] == "S101"
    assert dup2["action_id"] == "A2"
    assert out["duplicate_transcriptions"][1]["source_id"] == "S103"
    assert out["duplicate_transcriptions"][1]["duplicate_of"] == "S101"
    assert dup2["signature"] == out["fact_signatures"]["S101"] == out["fact_signatures"]["S102"]

    # 转载带来的新家族字符串被降级：只进 syndicated_*，不进 origin_families_added
    assert second["marginal"]["origin_families_added"] == []
    assert second["marginal"]["new_origin_families"] == 0
    assert second["marginal"]["syndicated_origin_families"] == ["sina_finance"]
    assert second["marginal"]["new_measurement_families"] == 0
    assert second["marginal"]["syndicated_measurement_families"] == ["media_repost"]


# ---------------------------------------------------------------------------
# 窗口内全是转载 → stagnant
# ---------------------------------------------------------------------------


def test_stagnant_when_window_is_all_syndication() -> None:
    out = rig.compute_info_gain(_syndication_state(), window=2)
    assert out["stagnant"] is True
    assert out["stagnant_window_actions"] == ["A2", "A3"]

    strategies = {p["strategy"] for p in out["pivot_recommendations"]}
    assert "de_duplicate_syndication" in strategies
    dedup = next(p for p in out["pivot_recommendations"] if p["strategy"] == "de_duplicate_syndication")
    assert "转载" in dedup["reason"] or "转述" in dedup["reason"]
    assert "证据谱系" in dedup["action"]

    # window=3 把 A1（那一轮真的带来了新事实）算进来 → 不判空转
    wide = rig.compute_info_gain(_syndication_state(), window=3)
    assert wide["stagnant"] is False
    assert wide["stagnant_window_actions"] == []
    assert "de_duplicate_syndication" not in {p["strategy"] for p in wide["pivot_recommendations"]}

    # 窗口里混入一条真正的新事实 → 立刻解除空转
    mixed = rig.compute_info_gain(_syndication_state(include_second_fact=True), window=2)
    assert mixed["stagnant"] is False
    assert mixed["totals"]["unique_fact_signatures"] == 2
    assert mixed["totals"]["duplicate_source_count"] == 2
    assert mixed["per_action"][3]["marginal"]["new_fact_signatures"] == 1


# ---------------------------------------------------------------------------
# --ignore-duplicates 回退旧语义
# ---------------------------------------------------------------------------


def test_ignore_duplicates_restores_legacy_string_novelty(tmp_path: Path) -> None:
    state = _syndication_state()
    strict = rig.compute_info_gain(state, window=2)
    legacy = rig.compute_info_gain(state, window=2, ignore_duplicates=True)

    assert strict["stagnant"] is True
    assert legacy["stagnant"] is False
    assert legacy["fact_signature_mode"] == "disabled"
    assert legacy["ignore_duplicates"] is True
    assert legacy["duplicate_transcriptions"] == []
    assert legacy["totals"]["duplicate_source_count"] == 0
    assert all(item["marginal"]["new_fact_signatures"] is None for item in legacy["per_action"])
    # 旧语义下"新媒体家族"仍然重置计数器（这正是事故来源）
    assert legacy["per_action"][1]["marginal"]["new_origin_families"] == 1
    assert legacy["per_action"][1]["marginal"]["origin_families_added"] == ["sina_finance"]

    state_path = _write_state(tmp_path, state)
    code, payload = _run_cli("gain", "--state", str(state_path), "--window", "2")
    assert code == 0
    assert payload["stagnant"] is True
    assert payload["fact_signature_mode"] == "enabled"

    code, payload = _run_cli("gain", "--state", str(state_path), "--window", "2", "--ignore-duplicates")
    assert code == 0
    assert payload["stagnant"] is False
    assert payload["fact_signature_mode"] == "disabled"
    assert payload["totals"]["duplicate_source_count"] == 0


def test_legacy_title_trio_is_a_new_fact_per_title_and_flag_restores_old_verdict() -> None:
    """旧测试的三条标题在事实签名口径下是三条不同事实（迁移提示）。

    `tests/test_adversarial_3_0.py::test_info_gain_and_stagnation` 断言的"这些轮次空转"
    是 *纯字符串新颖度* 下的结论；要保留该断言，给它加 `--ignore-duplicates` 即可。
    """
    state = _legacy_state()

    strict = rig.compute_info_gain(state, window=2)
    assert strict["stagnant"] is False
    assert strict["totals"]["unique_fact_signatures"] == 3
    assert strict["totals"]["duplicate_source_count"] == 0
    assert [item["marginal"]["new_fact_signatures"] for item in strict["per_action"]] == [1, 1, 1]
    # 家族计数口径没变
    assert strict["per_action"][0]["marginal"]["new_origin_families"] == 1
    assert strict["per_action"][1]["marginal"]["new_origin_families"] == 0
    assert strict["per_action"][2]["marginal"]["newly_opened_sources"] == 1

    legacy = rig.compute_info_gain(state, window=2, ignore_duplicates=True)
    assert legacy["stagnant"] is True
    assert legacy["stagnant_window_actions"] == ["A2", "A3"]
    strategies = {p["strategy"] for p in legacy["pivot_recommendations"]}
    assert {"cross_lingual_primary_query", "red_team_counter_search", "access_ladder_escalation"} <= strategies
    assert "de_duplicate_syndication" not in strategies


# ---------------------------------------------------------------------------
# 已知碰撞边界（写进签名契约，防止悄悄回归）
# ---------------------------------------------------------------------------


def test_signature_collision_boundaries() -> None:
    # 标题自带数字时，数字以标题为准，note 不参与 → 同标题同数字即同签名（已知碰撞）
    a = {"title": "某公司 2026 年第三季度业绩公告", "note": "净利润 32 亿元，毛利率 18%"}
    b = {"title": "某公司 2026 年第三季度业绩公告", "note": "净利润 32 亿元，毛利率 12%"}
    assert rig.fact_signature(a) == rig.fact_signature(b)

    # 标题不带数字时退到 note/quote 取数字 → 能区分"同名不同事"
    c = {"title": "某公司发布季度业绩公告", "note": "净利润 32 亿元"}
    d = {"title": "某公司发布季度业绩公告", "note": "净利润 33 亿元"}
    assert rig.fact_signature(c) != rig.fact_signature(d)

    # 没有 title / note 的占位来源会互相同签名（回溯到同一"未知事实"），
    # 因此账本里必须给来源写 title。
    assert rig.fact_signature({}) == rig.fact_signature({"id": "S2"})
    assert rig.fact_signature({"title": "   "}) == rig.fact_signature({})


# ---------------------------------------------------------------------------
# 兜底路径（round 标记的轻量 state）与新口径兼容
# ---------------------------------------------------------------------------


def test_round_fallback_still_uses_fact_signatures() -> None:
    state = {
        "sources": [
            {"id": "S1", "title": SAME_FACT_TITLES[0], "origin_family": "fam", "measurement_family": "m1", "round": 1, "access": "opened"},
            {"id": "S2", "title": SAME_FACT_TITLES[1], "origin_family": "fam2", "measurement_family": "m2", "round": 2, "access": "opened"},
            {"id": "S3", "title": SAME_FACT_TITLES[2], "origin_family": "fam3", "measurement_family": "m3", "round": 3, "access": "opened"},
        ],
        "claims": [],
        "actions": [],
    }
    out = rig.compute_info_gain(state, window=2)
    assert [a["action_id"] for a in out["per_action"]] == ["R1", "R2", "R3"]
    assert out["stagnant"] is True
    assert out["totals"]["unique_fact_signatures"] == 1
    assert out["totals"]["duplicate_source_count"] == 2


# ---------------------------------------------------------------------------
# diff 子命令行为不变
# ---------------------------------------------------------------------------


def test_diff_subcommand_unchanged(tmp_path: Path) -> None:
    old_state = {
        "task": {"as_of": "2026-12-01"},
        "sources": [{"id": "S001", "title": "旧来源", "access": "snippet_only"}],
        "claims": [{"id": "C001", "text": "旧结论", "decision": "pending", "evidence": []}],
        "questions": [{"id": "Q1", "text": "关键问题", "critical": True, "status": "open"}],
    }
    new_state = {
        "task": {"as_of": "2026-12-10"},
        "sources": [
            {"id": "S001", "title": "旧来源", "access": "opened"},
            {"id": "S002", "title": "新来源", "access": "opened"},
        ],
        "claims": [{"id": "C001", "text": "旧结论", "decision": "supported", "evidence": []}],
        "questions": [{"id": "Q1", "text": "关键问题", "critical": True, "status": "answered"}],
    }

    diff = rig.compute_diff(old_state, new_state)
    assert diff["schema"] == "research-living-diff-v3.0"
    assert diff["as_of"] == {"old": "2026-12-01", "new": "2026-12-10"}
    assert [s["id"] for s in diff["sources"]["added"]] == ["S002"]
    assert [s["id"] for s in diff["sources"]["access_changed"]] == ["S001"]
    assert [t["id"] for t in diff["claims"]["decision_transitions"]] == ["C001"]
    assert diff["critical_questions"]["answered"][0]["id"] == "Q1"
    assert diff["summary"]["sources_added"] == 1
    # diff 不掺和事实签名
    assert "fact_signature_mode" not in diff

    old_path = tmp_path / "old.json"
    new_path = tmp_path / "new.json"
    old_path.write_text(json.dumps(old_state, ensure_ascii=False), encoding="utf-8")
    new_path.write_text(json.dumps(new_state, ensure_ascii=False), encoding="utf-8")
    out_md = tmp_path / "diff.md"

    code, payload = _run_cli(
        "diff", "--old", str(old_path), "--new", str(new_path), "--out-md", str(out_md)
    )
    assert code == 0
    assert payload["summary"]["sources_added"] == 1
    assert payload["out_md"] == str(out_md)
    assert "Living Research Diff" in out_md.read_text(encoding="utf-8")
