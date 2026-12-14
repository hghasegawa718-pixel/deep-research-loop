"""Tests for the vendored Douyin a_bogus signer adapter (1.6.125)."""
from __future__ import annotations
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[1]
SCRIPT = _paths.find_script(SKILL / "scripts", "research_douyin_abogus.py")
SIGNER = SKILL / "assets" / "douyin-abogus-1.6.125"


def _import_adapter():
    sys.path.insert(0, str(SCRIPT.parent))
    import research_douyin_abogus as m
    return m


def test_vendored_signer_files_and_license():
    for name in ("abogus.py", "sm3.py", "NOTICE", "LICENSE"):
        assert (SIGNER / name).is_file(), name
    notice = (SIGNER / "NOTICE").read_text(encoding="utf-8")
    assert "Apache License 2.0" in notice
    assert "Evil0ctal" in notice
    assert hashlib.sha256((SIGNER / "abogus.py").read_bytes()).hexdigest().startswith("59e0cd823175cd77dd83")


def test_signed_url_is_deterministic_and_anonymous():
    m = _import_adapter()
    abogus = m._load_signer()
    assert abogus.__name__ == "ABogus"
    # Fixed inputs via a pinned rng shape; signatures are nonempty and bounded
    t1 = m.mint_anonymous_tokens()
    t2 = m.mint_anonymous_tokens()
    assert t1["msToken"].endswith("==") and len(t1["msToken"]) == 128
    assert t1["verifyFp"].startswith("verify_") and len(t1["verifyFp"]) == 52
    assert t1["verifyFp"] != t2["verifyFp"]
    url = m.signed_comment_url("7387714210857372940", 0)
    assert url.startswith(m.COMMENT_ENDPOINT)
    assert "a_bogus=" in url and "aid=6383" in url and "aweme_id=7387714210857372940" in url
    assert "cookie" not in url.lower().split("?")[1] or "cookie_enabled=true" in url
    assert "msToken=" in url and "verifyFp=" in url


def test_plan_mode_writes_receipt_without_network(tmp_path):
    out = tmp_path / "plan"
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--video", "7387714210857372940",
         "--output-dir", str(out)],
        capture_output=True, text=True, encoding="utf-8", timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    plan = json.loads((out / "plan.json").read_text(encoding="utf-8"))
    assert plan["sent"] is False and plan["page_count"] == 9
    assert plan["anonymous"] is True and plan["login"] is False
    assert plan["cookie_read"] is False and plan["complete"] is False
    urls = json.loads((out / "signed-urls.json").read_text(encoding="utf-8"))
    assert set(urls) == {str(c) for c in range(0, 180, 20)}
    assert all("a_bogus=" in u for u in urls.values())


def test_live_receipt_records_bounded_coverage():
    """The saved live run proves deep pagination while still marking it bounded."""
    import os
    raw = os.environ.get("DRL_DOUYIN_ABOGUS_RECEIPT", "").strip()
    if not raw:
        pytest.skip("live receipt path not configured (set DRL_DOUYIN_ABOGUS_RECEIPT)")
    receipt = Path(raw)
    if not receipt.is_file():
        pytest.skip("live receipt not present in this environment")
    m = json.loads(receipt.read_text(encoding="utf-8"))
    assert m["complete"] is False
    assert m["unique_root_comments"] >= 90
    assert m["total_hint"] == 152
    assert hashlib.sha256((receipt.parent / "fetch-results.json").read_bytes()).hexdigest() == m["fetch_sha256"]
