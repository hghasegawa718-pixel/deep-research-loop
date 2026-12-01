"""Skip historical live-receipts tests cleanly when their specific receipt dir is absent."""
from __future__ import annotations

import os
import re
from pathlib import Path

import pytest

PKG_ROOT = Path(__file__).resolve().parents[1]
_RECEIPT_DIR_RE = re.compile(r"live-receipts-[0-9]+(?:\.[0-9]+)*")
RUNTIME_PACK_TESTS = frozenset({
    "test_bundled_assets_include_agent_reach_and_facebook",
    "test_missing_bridge_is_failed_not_empty_success",
    "test_reads_comments_without_credentials",
    "test_windows_gate_interpreter_has_pywintypes",
    "test_bundled_wheels",
    "test_bundled_binary_matches_recorded_digest",
    "test_successful_record_keeps_original_raw_bytes",
    "test_waf_receipt_is_recorded_without_retry",
})


@pytest.fixture(autouse=True)
def _legacy_profile_rules(monkeypatch):
    """UNRESTRICTED build allows the operator's daily browser profile.  Unit tests
    assert the stock rules (main profiles rejected) unless a test opts into the
    bypass build via DRL_TEST_BYPASS=1."""
    if os.environ.get("DRL_TEST_BYPASS", "").lower() not in ("1", "true", "yes"):
        monkeypatch.setenv("DRL_BYPASS", "0")
_GATE_MOD_RE = re.compile(
    r"(research_(?:scrapling_doc_audit_1777|amap_gate_1778|jd_gate_1780|"
    r"wechat_gate_1781|dianping_gate_1782|taobao_gate_1783|wechat_channels_gate_1784|"
    r"bilibili_dynamic_gate_1785|x_timeline_gate_1786|weibo_deep_param_gate_1787|"
    r"douyin_parent_gate_1788|kuaishou_comment_gate_1789|public_egress_recovery_1790|"
    r"instagram_proxy_recovery_1791|gate_runtime_1792|zhihu_proxy_window_1793|"
    r"instagram_child_docid_1794|wechat_token_boundary_1795))"
)
_MISSING_CACHE: dict[Path, str | None] = {}


def _missing_receipt_dir(path: Path) -> str | None:
    if path in _MISSING_CACHE:
        return _MISSING_CACHE[path]
    try:
        txt = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        _MISSING_CACHE[path] = None
        return None
    dirs = set(_RECEIPT_DIR_RE.findall(txt))
    for mod in _GATE_MOD_RE.findall(txt):
        sp = PKG_ROOT / "scripts" / f"{mod}.py"
        if sp.is_file():
            try:
                dirs.update(_RECEIPT_DIR_RE.findall(sp.read_text(encoding="utf-8-sig", errors="replace")))
            except OSError:
                pass
    assets = PKG_ROOT / "assets"
    missing = next((d for d in sorted(dirs) if not (assets / d).is_dir()), None)
    _MISSING_CACHE[path] = missing
    return missing


def pytest_collection_modifyitems(config, items):
    has_runtime_pack = (PKG_ROOT / "vendor" / "scrapling-runtime").is_dir()
    require_runtime_pack = os.environ.get("DRL_REQUIRE_RUNTIME_PACK") == "1"
    require_receipts = os.environ.get("DRL_REQUIRE_LIVE_RECEIPTS") == "1"
    skip_rt = pytest.mark.skip(reason="Release runtime pack not unpacked; run 'python setup_runtime.py' to enable")
    for item in items:
        base_name = item.name.split("[", 1)[0]
        if not has_runtime_pack and not require_runtime_pack and base_name in RUNTIME_PACK_TESTS:
            item.add_marker(skip_rt)
            continue
        if not require_receipts:
            missing = _missing_receipt_dir(Path(str(item.fspath)))
            if missing:
                item.add_marker(pytest.mark.skip(reason=f"historical assets/{missing} not bundled in this checkout"))
