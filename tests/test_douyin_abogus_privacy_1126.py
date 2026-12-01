"""Regression test: Douyin a_bogus browser task must be ephemeral (1.6.126)."""
from __future__ import annotations
import json
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))


def test_fetch_signed_uses_ephemeral_browser_context(monkeypatch):
    import research_douyin_abogus as m

    captured = {}

    class Proc:
        returncode = 0
        stderr = ""
        stdout = json.dumps({
            "results": [{"label": "abogus_comments", "value": "{}"}]
        })

    def fake_run(cmd, **kwargs):
        captured["cmd"] = cmd
        captured["input"] = kwargs["input"]
        captured["env"] = kwargs["env"]
        return Proc()

    monkeypatch.setattr(m, "_node_exe", lambda: "node")
    monkeypatch.setattr(m.subprocess, "run", fake_run)

    result = m.fetch_signed({"0": "https://example.invalid/?cursor=0"}, "123", timeout=5)

    task = json.loads(captured["input"])
    assert task["persist"] is False
    assert "userDataDir" not in task
    assert "RESEARCH_PUBLIC_BROWSER_PROFILE" not in captured["env"]
    assert captured["env"]["PLAYWRIGHT_NODE_MODULES"]
    assert result == {}
