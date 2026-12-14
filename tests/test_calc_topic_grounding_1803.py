"""计算沙盒溯源双校验（defect 1803）：source_id 存在 ≠ 来源正确。

事故原话：汇率绑到了 `S041`（其实是 B 站评论分析）、承制报价绑到了法规原文，
`all_inputs_grounded: true` 照样通过。这里锁住新的 **主题一致性 + 数值一致性** 校验：
`weak_topic` / `value_conflict` / `source_missing` / `verified` 四态、
`all_inputs_verified`、`unverified_inputs`、sensitivity-table 的两列与警告块，
以及 `--fail-on-mismatch` 的退出码；同时确认 AST 白名单等安全面没有被放松。
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import research_calc_sandbox as rcs  # noqa: E402

CALC_SCRIPT = _paths.find_script(SCRIPTS_DIR, "research_calc_sandbox.py")
MIN_OVERLAP = rcs.DEFAULT_MIN_TOPIC_OVERLAP


# ---------------------------------------------------------------------------
# Fixtures: 一个真实事故形状的 research-state（S041=B 站评论，S078=法规原文）
# ---------------------------------------------------------------------------


def _source(sid: str, title: str, locator: str = "", note: str = "", url: str = "") -> dict:
    return {
        "id": sid,
        "title": title,
        "url": url or f"https://example.com/{sid}",
        "access": "opened",
        "content": "valid",
        "locator": locator,
        "origin_family": f"origin_{sid}",
        "measurement_family": f"measure_{sid}",
        "note": note,
    }


def _accident_sources() -> list[dict]:
    return [
        _source(
            "S041",
            "B站评论分析：AI 副业视频弹幕情绪",
            "弹幕样本 1-2000 条",
            "评论区对 AI 副业课程的整体情绪偏负面，多数人认为是收割。",
            url="https://www.bilibili.com/video/BV1xx411c7mD",
        ),
        _source(
            "S078",
            "中华人民共和国价格法第二十条全文",
            "第二十条",
            "经营者不得在标价之外加价出售商品，不得收取任何未予标明的费用。",
            url="https://www.gov.cn/xinwen/price-law.htm",
        ),
        _source(
            "S090",
            "2026 年 11 月银行间外汇市场人民币汇率中间价公告",
            "表 1 美元/人民币",
            "美元兑人民币中间价 7.1042，较上月下调 0.21%。",
            url="https://www.chinamoney.com.cn/chinese/bkccpr/",
        ),
    ]


def _write_state(tmp_path: Path, sources: list[dict]) -> Path:
    state = {
        "version": 1,
        "schema": "research-state-v1",
        "task": {"question": "承制报价换算", "as_of": "2026-12-10", "phase": "researching"},
        "questions": [],
        "sources": sources,
        "claims": [],
        "actions": [],
        "delivery": {"status": "draft"},
    }
    path = tmp_path / "research-state.json"
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _write_spec(tmp_path: Path, inputs: dict, formulas: list[dict], filename: str = "calc-spec.json") -> Path:
    path = tmp_path / filename
    path.write_text(
        json.dumps({"name": "承制报价与汇率换算", "inputs": inputs, "formulas": formulas}, ensure_ascii=False),
        encoding="utf-8",
    )
    return path


def _accident_inputs() -> dict:
    """事故复现：汇率绑 S041（B 站评论）、承制报价绑 S078（法规原文）。"""
    return {
        "usd_cny_rate": {
            "value": 7.1,
            "low": 7.0,
            "high": 7.2,
            "unit": "CNY/USD",
            "locator": "表 1 美元/人民币中间价",
            "metric": "汇率",
            "source_id": "S041",
        },
        "production_quote": {
            "value": 198000,
            "low": 180000,
            "high": 220000,
            "unit": "CNY/期",
            "locator": "第四段 承制报价",
            "metric": "承制报价",
            "source_id": "S078",
        },
    }


QUOTE_FORMULAS = [
    # 注意：沙盒把常量一律 float 化，round(x, 2) 的 ndigits 会变成 2.0 而报错，
    # 所以这里直接用乘式（这是既有沙盒语义，本次不改）。
    {"name": "quote_cny_total", "expr": "production_quote * usd_cny_rate", "unit": "CNY", "primary": True}
]


def _run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(CALC_SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


# ---------------------------------------------------------------------------
# 事故 A：绑定存在但主题不符 → weak_topic
# ---------------------------------------------------------------------------


def test_exchange_rate_bound_to_bilibili_source_is_weak_topic(tmp_path: Path) -> None:
    state_path = _write_state(tmp_path, _accident_sources())
    spec_path = _write_spec(tmp_path, _accident_inputs(), QUOTE_FORMULAS)
    out_dir = tmp_path / "calc_out"

    summary = rcs.run_calc_sandbox(spec_path, out_dir, state_path=state_path)

    # 旧口径：两个 input 都有 source_id，所以 "grounded" 照样通过（这就是事故点）
    assert summary["all_inputs_grounded"] is True
    assert summary["ungrounded_inputs"] == []

    # 新口径：两个都对不上主题
    assert summary["grounding_enabled"] is True
    assert summary["all_inputs_verified"] is False
    assert summary["unverified_inputs"] == ["usd_cny_rate", "production_quote"]
    assert summary["grounding_ok"] is False

    rate = summary["grounding"]["usd_cny_rate"]
    assert rate["status"] == "weak_topic"
    assert rate["in_state"] is True
    assert rate["source_id"] == "S041"
    assert rate["topic_overlap"] < MIN_OVERLAP
    assert rate["value_found"] is False
    assert rate["matched_terms"] == []
    assert "B站" in (rate["source_title"] or "")
    assert "汇率" in rate["reason"] and "S041" in rate["reason"]

    quote = summary["grounding"]["production_quote"]
    assert quote["status"] == "weak_topic"
    assert "价格法" in (quote["source_title"] or "")

    # 计算本身照旧：校验只报警，不改算法结果
    assert summary["base_primary"] == pytest.approx(198000 * 7.1)
    assert summary["bear_primary"] == pytest.approx(180000 * 7.0)
    assert summary["top_driver"] in {"production_quote", "usd_cny_rate"}

    receipt = json.loads((out_dir / "calc-receipt.json").read_text(encoding="utf-8"))
    assert receipt["grounding_schema"] == rcs.GROUNDING_SCHEMA
    assert receipt["all_inputs_verified"] is False
    assert receipt["all_inputs_grounded"] is True
    assert receipt["min_topic_overlap"] == pytest.approx(MIN_OVERLAP)
    assert receipt["grounding_status_counts"] == {"weak_topic": 2}
    assert receipt["grounding"]["usd_cny_rate"]["status"] == "weak_topic"
    assert receipt["grounding_warnings"][0]["status"] == "weak_topic"

    md = (out_dir / "sensitivity-table.md").read_text(encoding="utf-8")
    # 输入表新增两列
    assert "溯源状态" in md and "主题重合度" in md
    assert "`weak_topic`" in md
    # 非 verified 行带警告块，且把 source 标题摊开（一眼看出"汇率绑到了 B 站评论"）
    assert "### 1.1 溯源一致性告警" in md
    assert "> **警告**" in md
    assert "B站评论分析" in md
    assert "中华人民共和国价格法" in md


# ---------------------------------------------------------------------------
# 正确绑定 → verified；topic_exempt 常量豁免
# ---------------------------------------------------------------------------


def test_correct_binding_is_verified_and_topic_exempt_is_listed(tmp_path: Path) -> None:
    inputs = {
        "usd_cny_mid": {
            "value": 7.1042,
            "low": 7.05,
            "high": 7.15,
            "unit": "CNY per USD",
            "locator": "表 1 美元/人民币",
            "metric": "美元兑人民币中间价",
            "source_id": "S090",
        },
        "monthly_change": {
            "value": 0.21,
            "unit": "%",
            "locator": "note",
            "metric": "环比",
            "source_id": "S090",
            "topic_exempt": True,
        },
    }
    state_path = _write_state(tmp_path, _accident_sources())
    spec_path = _write_spec(
        tmp_path,
        inputs,
        [{"name": "fx_gap", "expr": "usd_cny_mid - monthly_change", "unit": "CNY/USD", "primary": True}],
        filename="ok-spec.json",
    )
    out_dir = tmp_path / "ok_out"

    summary = rcs.run_calc_sandbox(spec_path, out_dir, state_path=state_path)

    assert summary["all_inputs_grounded"] is True
    assert summary["all_inputs_verified"] is True
    assert summary["unverified_inputs"] == []
    assert summary["grounding_ok"] is True

    mid = summary["grounding"]["usd_cny_mid"]
    assert mid["status"] == "verified"
    assert mid["topic_overlap"] >= MIN_OVERLAP
    assert mid["value_found"] is True
    assert mid["matched_terms"]
    assert "汇率" in (mid["source_title"] or "")

    exempt = summary["grounding"]["monthly_change"]
    assert exempt["topic_exempt"] is True
    assert exempt["topic_overlap"] == 0.0  # 主题词完全不重合
    assert exempt["status"] == "verified"  # 靠 topic_exempt + 数值命中
    assert summary["topic_exempt_inputs"] == ["monthly_change"]

    # 同一个 input 去掉 topic_exempt 就会掉成 weak_topic（证明豁免是唯一原因）
    sources = rcs.load_state_sources(json.loads(state_path.read_text(encoding="utf-8")))
    plain = rcs.check_input_grounding(
        "monthly_change",
        {**inputs["monthly_change"], "topic_exempt": False},
        sources,
        min_topic_overlap=MIN_OVERLAP,
    )
    assert plain["status"] == "weak_topic"

    md = (out_dir / "sensitivity-table.md").read_text(encoding="utf-8")
    assert "全部 verified" in md
    assert "主题校验豁免" in md and "monthly_change" in md
    assert "### 1.1 溯源一致性告警" not in md


# ---------------------------------------------------------------------------
# 主题吻合但数值对不上 → value_conflict
# ---------------------------------------------------------------------------


def test_topic_match_without_the_number_is_value_conflict(tmp_path: Path) -> None:
    inputs = {
        "regulatory_fee": {
            "value": 198000,
            "unit": "CNY/期",
            "locator": "第二十条 加价费用",
            "metric": "经营者不得在标价之外加价出售商品",
            "source_id": "S078",
        }
    }
    state_path = _write_state(tmp_path, _accident_sources())
    spec_path = _write_spec(
        tmp_path,
        inputs,
        [{"name": "fee_year", "expr": "regulatory_fee * 12", "unit": "CNY/year", "primary": True}],
        filename="fee-spec.json",
    )
    out_dir = tmp_path / "fee_out"

    summary = rcs.run_calc_sandbox(spec_path, out_dir, state_path=state_path)
    entry = summary["grounding"]["regulatory_fee"]
    assert entry["status"] == "value_conflict"
    assert entry["topic_overlap"] >= MIN_OVERLAP
    assert entry["value_found"] is False
    assert summary["all_inputs_verified"] is False
    assert summary["unverified_inputs"] == ["regulatory_fee"]

    md = (out_dir / "sensitivity-table.md").read_text(encoding="utf-8")
    assert "`value_conflict`" in md
    assert "数值" in md and "中华人民共和国价格法" in md


# ---------------------------------------------------------------------------
# source_missing：state 里没有这个 id / 根本没绑
# ---------------------------------------------------------------------------


def test_missing_source_and_unbound_input_are_reported(tmp_path: Path) -> None:
    inputs = {
        "bad_id": {"value": 1.0, "unit": "%", "locator": "p.1", "source_id": "S999"},
        "no_id": {"value": 2.0, "unit": "%", "locator": "p.2"},
    }
    state_path = _write_state(tmp_path, _accident_sources())
    spec_path = _write_spec(
        tmp_path,
        inputs,
        [{"name": "total", "expr": "bad_id + no_id", "unit": "%", "primary": True}],
        filename="missing-spec.json",
    )

    summary = rcs.run_calc_sandbox(spec_path, tmp_path / "missing_out", state_path=state_path)

    assert summary["grounding"]["bad_id"]["status"] == "source_missing"
    assert summary["grounding"]["bad_id"]["in_state"] is False
    assert summary["grounding"]["no_id"]["status"] == "source_missing"
    assert summary["grounding"]["no_id"]["source_id"] is None
    assert summary["all_inputs_grounded"] is False
    assert summary["ungrounded_inputs"] == ["no_id"]
    assert summary["all_inputs_verified"] is False
    assert sorted(summary["unverified_inputs"]) == ["bad_id", "no_id"]


# ---------------------------------------------------------------------------
# CLI：--fail-on-mismatch 退出码 / 参数校验
# ---------------------------------------------------------------------------


def test_fail_on_mismatch_controls_exit_code(tmp_path: Path) -> None:
    state_path = _write_state(tmp_path, _accident_sources())
    spec_path = _write_spec(tmp_path, _accident_inputs(), QUOTE_FORMULAS)

    # 默认只警告：退出码 0，但结论写进 JSON
    proc = _run_cli("--spec", str(spec_path), "--output-dir", str(tmp_path / "o1"), "--state", str(state_path))
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["ok"] is True
    assert payload["all_inputs_verified"] is False
    assert payload["unverified_inputs"] == ["usd_cny_rate", "production_quote"]

    # --fail-on-mismatch：退出码 1，JSON 仍然完整输出
    proc = _run_cli(
        "--spec", str(spec_path),
        "--output-dir", str(tmp_path / "o2"),
        "--state", str(state_path),
        "--fail-on-mismatch",
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload["ok"] is True
    assert payload["grounding_ok"] is False
    assert payload["unverified_inputs"] == ["usd_cny_rate", "production_quote"]
    assert (tmp_path / "o2" / "calc-receipt.json").is_file()

    # 正确绑定时 --fail-on-mismatch 不炸
    ok_spec = _write_spec(
        tmp_path,
        {
            "usd_cny_mid": {
                "value": 7.1042,
                "unit": "CNY per USD",
                "locator": "表 1 美元/人民币",
                "metric": "美元兑人民币中间价",
                "source_id": "S090",
            }
        },
        [{"name": "mid", "expr": "usd_cny_mid", "unit": "CNY/USD", "primary": True}],
        filename="ok-fail-spec.json",
    )
    proc = _run_cli(
        "--spec", str(ok_spec),
        "--output-dir", str(tmp_path / "o3"),
        "--state", str(state_path),
        "--fail-on-mismatch",
    )
    assert proc.returncode == 0, proc.stdout

    # --fail-on-mismatch 没有 --state → 参数错误 2
    proc = _run_cli("--spec", str(spec_path), "--output-dir", str(tmp_path / "o4"), "--fail-on-mismatch")
    assert proc.returncode == 2
    assert "--state" in json.loads(proc.stdout)["error"]

    # 阈值越界 → 参数错误 2
    proc = _run_cli(
        "--spec", str(spec_path),
        "--output-dir", str(tmp_path / "o5"),
        "--state", str(state_path),
        "--min-topic-overlap", "1.5",
    )
    assert proc.returncode == 2

    # 自定义阈值可以救回被稀释的正确绑定（0.15 → 0.05）
    proc = _run_cli(
        "--spec", str(spec_path),
        "--output-dir", str(tmp_path / "o6"),
        "--state", str(state_path),
        "--min-topic-overlap", "0.0",
    )
    assert proc.returncode == 0
    payload = json.loads(proc.stdout)
    assert payload["grounding"]["usd_cny_rate"]["status"] == "value_conflict"  # 主题放行后卡在数值


# ---------------------------------------------------------------------------
# 本地文件来源：<2MB 读正文，≥2MB 跳过
# ---------------------------------------------------------------------------


def test_local_file_source_text_is_read_under_2mb(tmp_path: Path) -> None:
    small = tmp_path / "quote-notes.txt"
    small.write_text("广告位单价 186 元/千次曝光\n", encoding="utf-8")
    big = tmp_path / "big-notes.txt"
    big.write_text("广告位单价 186 元/千次曝光" + "。" * 1_200_000, encoding="utf-8")
    assert big.stat().st_size > rcs.LOCAL_REF_MAX_BYTES

    sources = [
        _source("S201", "内部测算底稿", "第 3 行", url=str(small)),
        _source("S202", "内部测算底稿（超限）", "第 3 行", url=str(big)),
    ]
    inputs = {
        "cpm_price": {
            "value": 186,
            "unit": "CNY/千次曝光",
            "locator": "第 3 行",
            "metric": "广告位单价",
            "source_id": "S201",
        },
        "cpm_price_big": {
            "value": 186,
            "unit": "CNY/千次曝光",
            "locator": "第 3 行",
            "metric": "广告位单价",
            "source_id": "S202",
        },
    }
    state_path = _write_state(tmp_path, sources)
    spec_path = _write_spec(
        tmp_path,
        inputs,
        [{"name": "cpm_total", "expr": "cpm_price * 1000", "unit": "CNY", "primary": True}],
        filename="file-spec.json",
    )

    summary = rcs.run_calc_sandbox(spec_path, tmp_path / "file_out", state_path=state_path)

    assert summary["grounding"]["cpm_price"]["status"] == "verified"
    assert summary["grounding"]["cpm_price"]["value_found"] is True
    assert summary["grounding"]["cpm_price"]["topic_overlap"] >= MIN_OVERLAP
    # 超限文件不读正文 → 主题与数值都拿不到
    assert summary["grounding"]["cpm_price_big"]["status"] == "weak_topic"
    assert summary["grounding"]["cpm_price_big"]["value_found"] is False


# ---------------------------------------------------------------------------
# 无 --state：校验关闭，旧行为不变
# ---------------------------------------------------------------------------


def test_without_state_grounding_stays_disabled(tmp_path: Path) -> None:
    spec_path = _write_spec(tmp_path, _accident_inputs(), QUOTE_FORMULAS, filename="nostate-spec.json")
    out_dir = tmp_path / "nostate_out"

    summary = rcs.run_calc_sandbox(spec_path, out_dir)

    assert summary["grounding_enabled"] is False
    assert summary["grounding"] == {}
    assert summary["all_inputs_verified"] is None
    assert summary["grounding_ok"] is False
    assert summary["unverified_inputs"] == []
    assert summary["all_inputs_grounded"] is True

    receipt = json.loads((out_dir / "calc-receipt.json").read_text(encoding="utf-8"))
    assert receipt["min_topic_overlap"] == pytest.approx(MIN_OVERLAP)
    assert receipt["state_path"] is None

    md = (out_dir / "sensitivity-table.md").read_text(encoding="utf-8")
    assert "未校验" in md
    assert "未启用" in md


# ---------------------------------------------------------------------------
# 安全面：AST 白名单 / Pow 上限 / 非有限结果 一个都不能松
# ---------------------------------------------------------------------------


def test_security_guards_survive_grounding(tmp_path: Path) -> None:
    for bad in ("__import__('os').listdir('.')", "2 ** 1001", "1 / 0", "exp(10000)", "log(0)"):
        with pytest.raises(rcs.UnsafeExpressionError):
            rcs.safe_eval_expr(bad, {})

    state_path = _write_state(tmp_path, _accident_sources())
    bad_spec = _write_spec(
        tmp_path,
        {"a": {"value": 1, "source_id": "S041"}},
        [{"name": "out", "expr": "__import__('os').listdir('.')"}],
        filename="bad-spec.json",
    )
    with pytest.raises(rcs.UnsafeExpressionError):
        rcs.run_calc_sandbox(bad_spec, tmp_path / "bad_out", state_path=state_path)

    proc = _run_cli("--spec", str(bad_spec), "--output-dir", str(tmp_path / "bad_out2"), "--state", str(state_path))
    assert proc.returncode == 1
    assert "disallowed" in json.loads(proc.stdout)["error"].lower()


# ---------------------------------------------------------------------------
# 纯函数：分词 / 重合度 / 数值形态
# ---------------------------------------------------------------------------


def test_tokenizer_and_value_forms() -> None:
    tokens = rcs.topic_tokens("汇率 exchange_rate 美元/人民币")
    assert {"汇率", "美元", "民币", "exchange", "rate"} <= tokens

    assert rcs.jaccard_overlap(set(), {"a"}) == 0.0
    assert rcs.jaccard_overlap({"a", "b"}, {"b", "c"}) == pytest.approx(1 / 3)

    forms = rcs.number_forms(1_200_000)
    assert "1200000" in forms and "1,200,000" in forms
    assert "12.5" in rcs.number_forms(12.50)

    # 数值必须以"独立数字"出现，不能是更长数字的前缀
    assert rcs.value_in_text(7.1, "中间价 7.1 元") is True
    assert rcs.value_in_text(7.1, "中间价 7.1042 元") is False
    assert rcs.value_in_text(7.1, "中间价 17.1 元") is False
    # 10^k 缩放：198000 元 ≈ 19.8 万元
    assert rcs.value_in_text(198000, "报价 19.8 万元") is True
