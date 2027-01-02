"""Offline regression tests for live defects discovered and fixed in DRL 3.1."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL_ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import research_baidu_map_places as bmap  # noqa: E402
import research_bilibili_comments as bili  # noqa: E402
import research_bilibili_wbi_search as bsearch  # noqa: E402
import research_sogou_wechat as sogou  # noqa: E402
import research_weibo_pc_search as wbsearch  # noqa: E402


def test_bilibili_352_classified_and_falls_back_to_wbi_with_metadata():
    assert bili.error_for({"json": {"code": -352, "message": "风控校验失败"}, "error": None})["code"] == "PLATFORM_BLOCKED"

    def fake_get(url, timeout):
        if "/x/web-interface/view" in url:
            return {
                "http_status": 200, "content_type": "application/json", "error": None, "raw_text": None,
                "json": {"code": 0, "data": {
                    "aid": 999, "bvid": "BV1Qm411k7Lw", "title": "手办顺丰理赔实测",
                    "desc": "未当面签收验货被拒赔的完整经过",
                    "owner": {"name": "实测UP主"}, "stat": {"view": 4290, "reply": 12},
                }},
            }
        if "/x/v2/reply/main?" in url:
            return {
                "http_status": 200, "content_type": "application/json", "error": None, "raw_text": None,
                "json": {"code": -352, "message": "风控校验失败"},
            }
        if "/x/web-interface/nav" in url:
            return {
                "http_status": 200, "content_type": "application/json", "error": None, "raw_text": None,
                "json": {"code": 0, "data": {"wbi_img": {
                    "img_url": "https://i0.hdslb.com/bfs/wbi/" + "a" * 32 + ".png",
                    "sub_url": "https://i0.hdslb.com/bfs/wbi/" + "b" * 32 + ".png",
                }}},
            }
        if "/x/v2/reply/wbi/main?" in url:
            assert "w_rid=" in url and "wts=" in url
            return {
                "http_status": 200, "content_type": "application/json", "error": None, "raw_text": None,
                "json": {"code": 0, "data": {
                    "replies": [{
                        "rpid_str": "1001", "root_str": "0", "parent_str": "0", "ctime": 1710000000,
                        "like": 42, "rcount": 0, "member": {"mid": 7, "uname": "网友甲"},
                        "content": {"message": "务必当面开箱验视，破损拒收走邮政申诉"},
                    }],
                    "cursor": {"is_end": True},
                }},
            }
        raise AssertionError(f"unexpected url: {url}")

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "bili"
        with mock.patch.object(bili, "api_get", side_effect=fake_get):
            rc = bili.main(["--input", "BV1Qm411k7Lw", "--output-dir", str(out), "--pages", "1"])
        assert rc == 0
        res = json.loads((out / "bilibili-comments-result.json").read_text(encoding="utf-8"))
        assert res["status"] == "ok"
        assert res["route"] == "x/v2/reply/wbi/main"
        assert res["description"] == "未当面签收验货被拒赔的完整经过"
        assert res["owner"] == "实测UP主"
        assert len(res["items"]) == 1
        assert "邮政申诉" in res["items"][0]["text"]


def test_bilibili_wbi_search_preserves_relevance_order():
    def fake_get(url, timeout):
        if "/x/web-interface/nav" in url:
            return {"http_status": 200, "error": None, "json": {"data": {"wbi_img": {
                "img_url": "https://x/" + "a" * 32 + ".png",
                "sub_url": "https://y/" + "b" * 32 + ".png",
            }}}}
        return {"http_status": 200, "error": None, "json": {"code": 0, "data": {
            "numPages": 1, "numResults": 2,
            "result": [
                {"bvid": "BV9zzzzzzzzz", "aid": 2, "title": "First relevant", "author": "u1", "pubdate": 2, "play": 50000},
                {"bvid": "BV1aaaaaaaaa", "aid": 1, "title": "Second relevant", "author": "u2", "pubdate": 1, "play": 100},
            ],
        }}}

    with tempfile.TemporaryDirectory() as tmp:
        with mock.patch.object(bsearch, "api_get", side_effect=fake_get):
            rc = bsearch.main(["--query", "初音", "--output-dir", tmp, "--pages", "1", "--orders", "default"])
        assert rc == 0
        out = json.loads((Path(tmp) / "bilibili-wbi-search-result.json").read_text(encoding="utf-8"))
        assert [v["bvid"] for v in out["videos"]] == ["BV9zzzzzzzzz", "BV1aaaaaaaaa"]


def test_weibo_pc_search_classifies_minus100_as_login_required():
    with tempfile.TemporaryDirectory() as tmp:
        with mock.patch.object(wbsearch, "ajax_visitor_bootstrap", return_value=("sub", None)), \
             mock.patch.object(wbsearch, "ajax_fetch", return_value={
                 "http_status": 200, "raw": json.dumps({"ok": -100, "msg": "login"}).encode(), "error": None,
             }), \
             mock.patch("requests.Session", side_effect=RuntimeError("offline")), \
             mock.patch("requests.get", side_effect=RuntimeError("offline")):
            rc = wbsearch.main(["--query", "广工快递", "--output-dir", tmp, "--pages", "1", "--sorts", "default"])
        assert rc == 2
        out = json.loads((Path(tmp) / "weibo-pc-search-result.json").read_text(encoding="utf-8"))
        assert out["stop_reason"] == "LOGIN_REQUIRED"
        assert out["pages"][0]["error"]["code"] == "LOGIN_REQUIRED"


def test_sogou_wechat_classifies_zero_byte_as_platform_blocked():
    with tempfile.TemporaryDirectory() as tmp:
        with mock.patch.object(sogou, "fetch_search", return_value={
            "http_status": 200, "raw": b"", "location": None, "error": None, "final_url": "",
        }), mock.patch.object(sogou.subprocess, "run", return_value=mock.Mock(
            returncode=2, stdout="", stderr="")):
            rc = sogou.main(["--query", "广工", "--output-dir", tmp, "--pages", "1"])
        assert rc == 2
        out = json.loads((Path(tmp) / "sogou-wechat-result.json").read_text(encoding="utf-8"))
        assert out["stop_reason"] == "PLATFORM_BLOCKED"
        assert out["pages"][0]["challenge_detected"] is True
        assert out["pages"][0]["error"] == "PLATFORM_BLOCKED"


def test_baidu_map_city_code_mapping_and_recaptcha_classification():
    assert bmap.resolve_city_code("广州") == "257"
    assert bmap.resolve_city_code("佛山市") == "138"
    assert bmap.resolve_city_code("131") == "131"

    captured_urls = []

    def fake_fetch(url, proxy, timeout):
        captured_urls.append(url)
        raw = json.dumps({"content": [[]], "result": {"anti_session": {"need_recaptcha": True}}, "error": 0}).encode()
        return {"http_status": 200, "raw": raw, "error": None}

    with tempfile.TemporaryDirectory() as tmp:
        with mock.patch.object(bmap, "fetch", side_effect=fake_fetch), \
             mock.patch.object(bmap.subprocess, "run", return_value=mock.Mock(
                 returncode=2, stdout="", stderr="")):
            rc = bmap.main(["--query", "菜鸟驿站", "--city", "广州", "--output-dir", tmp, "--pages", "1"])
        assert rc == 2
        assert "c=257" in captured_urls[0]
        out = json.loads((Path(tmp) / "baidu-map-result.json").read_text(encoding="utf-8"))
        assert out["city_code"] == "257"
        assert out["stop_reason"] == "PLATFORM_BLOCKED"
        assert out["pages"][0]["challenge_detected"] is True


def test_drl_start_and_workbench_hint():
    with tempfile.TemporaryDirectory() as tmp:
        missing = Path(tmp) / "missing.sqlite"
        proc_wb = subprocess.run(
            [sys.executable, str(_paths.find_script(SCRIPTS, "research_workbench.py")), "ensure", "--db", str(missing)],
            capture_output=True, text=True, encoding="utf-8",
        )
        assert proc_wb.returncode == 2
        wb_json = json.loads(proc_wb.stdout)
        assert wb_json["status"] == "unavailable"
        assert "drl.py start" in wb_json.get("hint", "")

        task_dir = Path(tmp) / "task1"
        proc_start = subprocess.run(
            [sys.executable, str(SCRIPTS / "drl.py"), "start",
             "--dir", str(task_dir), "--question", "测试问题", "--no-workbench"],
            capture_output=True, text=True, encoding="utf-8", check=True,
        )
        started = json.loads(proc_start.stdout)
        assert started["ok"] is True and started["schema"] == "drl-start-v1"
        assert (task_dir / "runtime.sqlite").is_file()
        assert (task_dir / "research-state.json").is_file()
        assert (task_dir / "manuscript").is_dir()
        assert (task_dir / "receipts").is_dir()


def test_comment_analytics_accepts_likes_alias_from_awr_jsonl():
    import research_comment_analytics as rca
    from datetime import datetime, timezone

    rows, dups = rca.deduplicate_and_normalize([
        {"id": "1", "platform": "bilibili", "author": "a", "text": "高赞评论", "likes": 164, "access_mode": "anonymous"},
        {"id": "2", "platform": "bilibili", "author": "b", "text": "普通评论", "likes": 1, "access_mode": "anonymous"},
    ], datetime.now(timezone.utc))
    assert dups == 0
    assert sorted(r["like_count"] for r in rows) == [1, 164]
    assert rca.gini_coefficient([r["like_count"] for r in rows]) > 0.4


def test_gdelt_short_keyword_auto_quoting_and_error_text():
    import research_global_breadth as rgb
    assert rgb._normalize_gdelt_query("AI regulation") == '"AI regulation"'
    assert rgb._normalize_gdelt_query("US EV tariffs") == '"US EV tariffs"'
    # Already-structured GDELT queries must stay verbatim
    assert rgb._normalize_gdelt_query('"AI regulation" OR semiconductor') == '"AI regulation" OR semiconductor'
    assert rgb._normalize_gdelt_query("semiconductor supply chain") == "semiconductor supply chain"

    # wiki-multilang accepts --query as alias for --title
    ns = rgb.build_parser().parse_args(["wiki-multilang", "--query", "DuckDB", "--output-dir", "."])
    assert ns.title == "DuckDB"


def test_primary_text_diff_splits_chinese_and_english_clauses():
    import research_primary_sources as rps
    old_txt = "第一条 寄件人须配合验视。\n第二条 未保价赔5倍。\n第三条 保价费率5‰。\n"
    new_txt = "第一条 寄件人须当面验视。\n第二条 未保价赔7倍。\n第三条 保价费率5‰。\n第四条 无原包装须加厚缓冲。\n"
    with tempfile.TemporaryDirectory() as tmp:
        p1 = Path(tmp) / "old.txt"
        p2 = Path(tmp) / "new.txt"
        p1.write_text(old_txt, encoding="utf-8")
        p2.write_text(new_txt, encoding="utf-8")
        res = rps.run_text_diff(str(p1), str(p2), Path(tmp) / "out")
        assert res["ok"] is True
        assert res["unchanged_count"] == 1
        assert res["modified_count"] == 2
        assert res["added_count"] == 1


def test_ledger_check_accepts_both_positional_and_flag_state():
    with tempfile.TemporaryDirectory() as tmp:
        task_dir = Path(tmp) / "task_ledger"
        subprocess.run(
            [sys.executable, str(SCRIPTS / "drl.py"), "start",
             "--dir", str(task_dir), "--question", "Ledger flag test", "--no-workbench"],
            capture_output=True, text=True, encoding="utf-8", check=True,
        )
        state_file = task_dir / "research-state.json"
        for argv in ([str(state_file)], ["--state", str(state_file)]):
            proc = subprocess.run(
                [sys.executable, str(_paths.find_script(SCRIPTS, "research_ledger.py")), "check", *argv],
                capture_output=True, text=True, encoding="utf-8", check=True,
            )
            j = json.loads(proc.stdout)
            assert j["mechanical_pass"] is True


def test_drl_start_accepts_all_four_specialized_modes():
    with tempfile.TemporaryDirectory() as tmp:
        for mode in ("forensic", "academic-tech", "due-diligence", "opinion-quant"):
            td = Path(tmp) / mode
            proc = subprocess.run(
                [sys.executable, str(SCRIPTS / "drl.py"), "start",
                 "--dir", str(td), "--question", f"Mode {mode}", "--mode", mode, "--no-workbench"],
                capture_output=True, text=True, encoding="utf-8", check=True,
            )
            j = json.loads(proc.stdout)
            assert j["ok"] is True
            state = json.loads((td / "research-state.json").read_text(encoding="utf-8"))
            assert state["task"]["mode"] == mode


def test_ach_shorthand_ratings_and_confidence_aliases():
    import research_ach as rach
    assert rach.normalize_rating("CC") == "consistent"
    assert rach.normalize_rating("II") == "strongly_inconsistent"
    assert rach.normalize_rating("I") == "inconsistent"
    assert rach.normalize_rating("N") == "neutral"
    assert rach.normalize_rating("N/A") == "not_applicable"
    assert rach.normalize_confidence_band("high") == "high_80_95"
    assert rach.normalize_confidence_band("medium") == "medium_55_75"
    assert rach.normalize_confidence_band("low") == "low_disputed_lt50"


def test_sec_xbrl_freshness_ifrs_and_period_duration_filter():
    import research_primary_sources as rps

    # 1. Multi-tag freshness + backfill + duration filter (drops embedded 90d Q4 footnote in 10-K)
    us_facts = {
        "facts": {
            "us-gaap": {
                "RevenueFromContractWithCustomerExcludingAssessedTax": {
                    "units": {"USD": [
                        {"fy": 2022, "fp": "FY", "form": "10-K", "start": "2021-01-31", "end": "2022-01-30", "filed": "2022-03-18", "val": 26914000000},
                        {"fy": 2021, "fp": "FY", "form": "10-K", "start": "2020-01-27", "end": "2021-01-31", "filed": "2021-02-26", "val": 16675000000},
                    ]}
                },
                "Revenues": {
                    "units": {"USD": [
                        {"fy": 2026, "fp": "FY", "form": "10-K", "start": "2025-01-27", "end": "2026-01-25", "filed": "2026-02-26", "val": 215938000000},
                        {"fy": 2026, "fp": "FY", "form": "10-K", "start": "2025-10-27", "end": "2026-01-25", "filed": "2026-02-26", "val": 60000000000},  # 90d Q4 footnote must be skipped!
                        {"fy": 2025, "fp": "FY", "form": "10-K", "start": "2024-01-29", "end": "2025-01-26", "filed": "2025-02-26", "val": 130497000000},
                        {"fy": 2026, "fp": "FY", "form": "10-K", "start": "2024-01-29", "end": "2025-01-26", "filed": "2026-02-26", "val": 130497000000},  # comparative repeat must dedup!
                    ]}
                },
            }
        }
    }
    res = rps._extract_xbrl_series(us_facts)
    rev = res["revenue"]
    assert rev["tag"] == "Revenues"
    assert rev["taxonomy"] == "us-gaap"
    ends = [r["end"] for r in rev["annual"]]
    assert ends == ["2026-01-25", "2025-01-26", "2022-01-30", "2021-01-31"]
    assert rev["annual"][0]["val"] == 215938000000
    # Comparative prior-year row inside FY2026 10-K must normalize fy to period end year (2025), not 2026
    assert rev["annual"][1]["fy"] == 2025
    assert "gross_profit" in res

    # 2. Foreign private issuer IFRS fallback + primary currency selection (TWD has more FY rows than USD)
    ifrs_facts = {
        "facts": {
            "ifrs-full": {
                "Revenue": {
                    "units": {
                        "USD": [{"fy": 2024, "fp": "FY", "form": "20-F", "start": "2024-01-01", "end": "2024-12-31", "filed": "2025-04-17", "val": 90000000000}],
                        "TWD": [
                            {"fy": 2024, "fp": "FY", "form": "20-F", "start": "2024-01-01", "end": "2024-12-31", "filed": "2025-04-17", "val": 2894307700000},
                            {"fy": 2023, "fp": "FY", "form": "20-F", "start": "2023-01-01", "end": "2023-12-31", "filed": "2024-04-18", "val": 2161735800000},
                        ],
                    }
                }
            }
        }
    }
    res_ifrs = rps._extract_xbrl_series(ifrs_facts)
    assert res_ifrs["revenue"]["taxonomy"] == "ifrs-full"
    assert res_ifrs["revenue"]["unit"] == "TWD"
    assert len(res_ifrs["revenue"]["annual"]) == 2


def test_global_breadth_limit_alias_and_info_gain_round_fallback():
    import research_global_breadth as rgb
    import research_info_gain as rig

    for subcmd in ("gdelt", "arxiv", "pubmed", "hn"):
        ns = rgb.build_parser().parse_args([subcmd, "--query", "test", "--output-dir", ".", "--limit", "12"])
        val = getattr(ns, "max_records", None) if subcmd == "gdelt" else getattr(ns, "max_results", None)
        assert val == 12

    stalled_state = {
        "sources": [
            {"id": "S1", "origin_family": "blog", "measurement_family": "m1", "round": 1, "access": "opened"},
            {"id": "S2", "origin_family": "blog", "measurement_family": "m1", "round": 2, "access": "opened"},
            {"id": "S3", "origin_family": "blog", "measurement_family": "m1", "round": 3, "access": "opened"},
        ],
        "claims": [],
        "actions": [],
    }
    out = rig.compute_info_gain(stalled_state, window=2)
    assert out["stagnant"] is True
    assert len(out["pivot_recommendations"]) >= 2



