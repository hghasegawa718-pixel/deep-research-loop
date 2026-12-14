"""Offline pytest suite for deep-research-loop 3.0.0 quantitative analytics & calc sandbox."""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import research_calc_sandbox as rcs  # noqa: E402
import research_comment_analytics as rca  # noqa: E402


# ---------------------------------------------------------------------------
# Comment Analytics Tests
# ---------------------------------------------------------------------------


def test_gini_coefficient_bounds():
    assert rca.gini_coefficient([]) == 0.0
    assert rca.gini_coefficient([0, 0, 0]) == 0.0
    assert rca.gini_coefficient([10, 10, 10, 10]) == 0.0
    # Extreme concentration: [0, 0, 0, 100] -> G = (n-1)/n = 0.75
    assert rca.gini_coefficient([0, 0, 0, 100]) == pytest.approx(0.75, abs=1e-5)


def test_deduplication_and_receipt_tolerance(tmp_path: Path):
    jsonl_path = tmp_path / "c1.jsonl"
    receipt_path = tmp_path / "receipt.json"
    out_dir = tmp_path / "out"

    # Write JSONL with duplicates and a malformed line
    lines = [
        json.dumps({"id": "1", "parent_id": None, "platform": "youtube", "author": "a1", "text": "Great battery life on this laptop", "created_at": "2026-10-01T10:00:00Z", "like_count": 5}),
        json.dumps({"id": "1", "parent_id": None, "platform": "youtube", "author": "a1", "text": "Great battery life on this laptop", "created_at": "2026-10-01T10:00:00Z", "like_count": 20}),
        "{not valid json",
        json.dumps({"id": "2", "parent_id": "1", "platform": "youtube", "author": "a2", "text": "Battery drains fast under gaming", "created_at": "bad-timestamp", "like_count": 2}),
    ]
    jsonl_path.write_text("\n".join(lines), encoding="utf-8")

    # JSON receipt with `comments` array and one overlapping ID + one new ID
    receipt = {
        "platform": "youtube",
        "access_mode": "official_api",
        "comments": [
            {"id": "2", "parent_id": "1", "author": "a2", "text": "Battery drains fast under gaming", "created_at": "bad-timestamp", "like_count": 1},
            {"id": "3", "parent_id": None, "author": "a3", "text": "Awesome screen quality and keyboard", "created_at": 1790852400, "like_count": 10},
        ],
    }
    receipt_path.write_text(json.dumps(receipt), encoding="utf-8")

    summary = rca.run_analytics([jsonl_path, receipt_path], out_dir, sample_size=10, seed=7)
    assert summary["ok"] is True
    assert summary["total_unique_comments"] == 3
    assert summary["roots"] == 2
    assert summary["replies"] == 1

    analytics = json.loads((out_dir / "analytics.json").read_text(encoding="utf-8"))
    cm = analytics["corpus_metrics"]
    assert cm["malformed_lines"] == 1
    assert cm["duplicate_records_removed"] == 2
    assert cm["like_stats"]["max"] == 20  # kept higher like_count on dedup
    assert analytics["temporal_evolution"]["unparsed_timestamps"] == 1
    assert analytics["temporal_evolution"]["parsed_timestamps"] == 2
    assert len(analytics["input_hashes"]) == 2


def test_burst_detection_and_svg_generation(tmp_path: Path):
    jsonl_path = tmp_path / "burst.jsonl"
    out_dir = tmp_path / "out_burst"

    records = []
    cid = 1
    # 9 quiet hours with 1 comment each, 1 burst hour with 15 comments -> z > 2.0 and count >= 5
    for hr in range(10):
        n_items = 15 if hr == 6 else 1
        for _ in range(n_items):
            records.append(
                {
                    "id": str(cid),
                    "platform": "x",
                    "author": f"u{cid}",
                    "text": f"Discussion about launch event #{cid}",
                    "created_at": f"2026-10-05T{hr:02d}:15:00Z",
                    "like_count": cid % 5,
                }
            )
            cid += 1

    jsonl_path.write_text("\n".join(json.dumps(r) for r in records), encoding="utf-8")
    summary = rca.run_analytics([jsonl_path], out_dir, sample_size=12, seed=42, bucket="auto")
    assert summary["burst_count"] == 1

    analytics = json.loads((out_dir / "analytics.json").read_text(encoding="utf-8"))
    temp = analytics["temporal_evolution"]
    assert temp["bucket_granularity"] == "hour"  # span <= 72h
    assert len(temp["bursts"]) == 1
    assert temp["bursts"][0]["bucket"] == "2026-10-05 06:00"
    assert temp["bursts"][0]["z_score"] >= 2.0

    svg_text = (out_dir / "timeline.svg").read_text(encoding="utf-8")
    assert "<svg" in svg_text and "</svg>" in svg_text
    assert "#ef4444" in svg_text  # burst highlight bar


def test_cjk_en_keywords_clusters_stance_and_bot_anomalies(tmp_path: Path):
    jsonl_path = tmp_path / "mixed.jsonl"
    out_dir = tmp_path / "out_mixed"

    records = []
    # Cluster 1: Chinese AI pricing / subscription comments (with stopwords that should be filtered)
    for i in range(6):
        records.append({
            "id": f"zh_price_{i}",
            "platform": "bilibili",
            "author": f"user_zh_{i}",
            "text": f"这个订阅价格真的太贵了，性价比完全不如以前，真的是割韭菜吗？第{i}条",
            "created_at": f"2026-10-01T10:0{i}:00Z",
            "like_count": (i + 1) * 10,
        })
    # Cluster 2: English battery/performance comments
    for i in range(6):
        records.append({
            "id": f"en_bat_{i}",
            "platform": "youtube",
            "author": f"user_en_{i}",
            "text": f"Amazing battery efficiency and thermal performance, love this upgrade #{i}",
            "created_at": f"2026-10-01T11:0{i}:00Z",
            "like_count": (i + 1) * 15,
        })
    # Bot / Astroturfing cluster: 5 near-duplicate comments within 10 minutes + rapid repeat author
    for i in range(5):
        records.append({
            "id": f"bot_{i}",
            "platform": "bilibili",
            "author": "spam_bot_01",
            "author_id": "bot_uid_1",
            "text": "强烈推荐点击主页链接领取限时福利！！！",
            "created_at": f"2026-10-01T12:0{i}:00Z",
            "like_count": 0,
        })

    jsonl_path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records), encoding="utf-8")
    summary = rca.run_analytics([jsonl_path], out_dir, sample_size=10, seed=123)
    assert summary["ok"] is True

    analytics = json.loads((out_dir / "analytics.json").read_text(encoding="utf-8"))
    kw_terms = {k["term"] for k in analytics["top_keywords"]}
    # Stopword phrases like "的是", "这个", "真的" must NOT appear
    assert "的是" not in kw_terms
    assert "这个" not in kw_terms
    assert "真的" not in kw_terms
    # Meaningful EN & ZH terms should be extracted
    assert "battery" in kw_terms or "performance" in kw_terms
    assert any(t in kw_terms for t in ("订阅价格", "性价比", "限时福利"))

    # Topic clusters must include both highest_like_quote and median_like_quote
    clusters = analytics["topic_clusters"]
    assert len(clusters) >= 2
    for cl in clusters:
        assert "highest_like_quote" in cl and "median_like_quote" in cl
        assert cl["highest_like_quote"]["like_count"] >= cl["median_like_quote"]["like_count"]

    # Stance method caveat
    assert analytics["stance_signals"]["method"] == "lexicon_heuristic_not_ground_truth"
    assert analytics["stance_signals"]["unweighted_counts"]["supportive"] >= 6

    # Anomaly detection: near-duplicate bursty cluster + rapid repeat author
    an = analytics["anomaly_signals"]
    assert an["near_duplicate_cluster_count"] >= 1
    assert an["bursty_duplicate_cluster_count"] >= 1
    assert an["rapid_repeat_author_count"] >= 1
    assert an["anomaly_level"] == "high"


def test_stratified_sample_determinism(tmp_path: Path):
    jsonl_path = tmp_path / "det.jsonl"
    records = [
        {
            "id": f"c_{i}",
            "platform": "youtube",
            "author": f"u_{i}",
            "text": f"Comment body number {i} with meaningful words",
            "created_at": f"2026-10-{(i % 20) + 1:02d}T12:00:00Z",
            "like_count": i * i,
        }
        for i in range(40)
    ]
    jsonl_path.write_text("\n".join(json.dumps(r) for r in records), encoding="utf-8")

    out1 = tmp_path / "run1"
    out2 = tmp_path / "run2"
    rca.run_analytics([jsonl_path], out1, sample_size=15, seed=99)
    rca.run_analytics([jsonl_path], out2, sample_size=15, seed=99)

    s1 = (out1 / "stratified-sample.jsonl").read_text(encoding="utf-8")
    s2 = (out2 / "stratified-sample.jsonl").read_text(encoding="utf-8")
    assert s1 == s2
    rows = [json.loads(ln) for ln in s1.splitlines() if ln.strip()]
    assert len(rows) == 15
    assert len({r["id"] for r in rows}) == 15
    strata = {r["_sample_stratum"] for r in rows}
    assert {"top_liked", "median_liked", "recent_or_tail"}.issubset(strata)


# ---------------------------------------------------------------------------
# Calculation & Tornado Sensitivity Sandbox Tests
# ---------------------------------------------------------------------------


def test_safe_ast_evaluator_accepts_math_and_rejects_unsafe():
    env = {"x": 16.0, "y": 4.0}
    assert rcs.safe_eval_expr("sqrt(x) + log10(100) * y - 1", env) == pytest.approx(11.0)
    assert rcs.safe_eval_expr("max(x, y) / min(x, y) + pow(2, 3)", env) == pytest.approx(12.0)

    unsafe_exprs = [
        "__import__('os').system('echo pwn')",
        "x.__class__",
        "open('secret.txt')",
        "eval('1+1')",
        "(lambda a: a)(x)",
        "[i for i in range(3)]",
        "2 ** 5000",
        "x / 0",
    ]
    for bad in unsafe_exprs:
        with pytest.raises(rcs.UnsafeExpressionError):
            rcs.safe_eval_expr(bad, env)


def test_calc_sandbox_scenarios_tornado_grounding_and_outputs(tmp_path: Path):
    spec = {
        "name": "SaaS TAM Model",
        "inputs": {
            "users": {
                "value": 1000000,
                "low": 800000,
                "high": 1300000,
                "unit": "users",
                "source_id": "S001",
                "locator": "p.12",
                "as_of": "2026-09-30",
            },
            "arpu": {
                "value": 120,
                "low": 90,
                "high": 160,
                "unit": "USD/year",
                "source_id": "S002",
                "locator": "Table 3",
                "as_of": "2026-Q3",
            },
            "conversion": {
                "value": 0.10,
                "low": 0.08,
                "high": 0.12,
                "unit": "ratio",
                # Intentionally missing source_id to test ungrounded flagging
            },
        },
        "formulas": [
            {"name": "arr_usd", "expr": "users * arpu * conversion", "unit": "USD/year", "primary": True},
            {"name": "arr_million", "expr": "arr_usd / 1e6", "unit": "M USD/year"},
        ],
    }
    spec_path = tmp_path / "calc-spec.json"
    out_dir = tmp_path / "calc_out"
    spec_path.write_text(json.dumps(spec), encoding="utf-8")

    summary = rcs.run_calc_sandbox(spec_path, out_dir)
    assert summary["ok"] is True
    assert summary["base_primary"] == pytest.approx(12_000_000.0)
    assert summary["bear_primary"] == pytest.approx(800_000 * 90 * 0.08)
    assert summary["bull_primary"] == pytest.approx(1_300_000 * 160 * 0.12)
    assert summary["ungrounded_inputs"] == ["conversion"]
    assert summary["all_inputs_grounded"] is False

    # OAT swings:
    # arpu: (160 - 90) * 1e6 * 0.10 = 7,000,000
    # users: (1.3e6 - 0.8e6) * 120 * 0.10 = 6,000,000
    # conversion: (0.12 - 0.08) * 1e6 * 120 = 4,800,000
    receipt = json.loads((out_dir / "calc-receipt.json").read_text(encoding="utf-8"))
    ranked_inputs = [r["input"] for r in receipt["tornado"]]
    assert ranked_inputs == ["arpu", "users", "conversion"]
    assert receipt["tornado"][0]["swing"] == pytest.approx(7_000_000.0)
    assert receipt["scenarios"]["base"]["arr_million"] == pytest.approx(12.0)

    md_text = (out_dir / "sensitivity-table.md").read_text(encoding="utf-8")
    assert "conversion" in md_text and "tornado.svg" in md_text
    svg_text = (out_dir / "tornado.svg").read_text(encoding="utf-8")
    assert "<svg" in svg_text and "SaaS TAM Model" in svg_text and "arpu" in svg_text


def test_cli_entrypoints_emit_valid_json(tmp_path: Path):
    spec_path = tmp_path / "bad-spec.json"
    spec_path.write_text(
        json.dumps({
            "name": "Bad Spec",
            "inputs": {"a": {"value": 1, "source_id": "S1"}},
            "formulas": [{"name": "out", "expr": "__import__('os').listdir('.')"}],
        }),
        encoding="utf-8",
    )
    proc = subprocess.run(
        [sys.executable, str(_paths.find_script(SCRIPTS_DIR, "research_calc_sandbox.py")), "--spec", str(spec_path), "--output-dir", str(tmp_path / "o")],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload["ok"] is False
    assert "disallowed" in payload["error"].lower()
