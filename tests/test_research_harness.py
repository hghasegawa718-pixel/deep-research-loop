"""Offline contract tests for the portable DRL harness."""
import json
from pathlib import Path

import pytest

from scripts.tools import research_harness as h


@pytest.mark.parametrize(("env", "expected"), [
    ({}, "generic-cli"),
    ({"EXAMPLE_INSTALL_DIR": "/installed", "EXAMPLE_HOME": "/installed", "CODEX_HOME": "/installed"}, "generic-cli"),
    ({"CLAUDECODE": "0", "EXAMPLE_PROFILE": " "}, "generic-cli"),
    ({"CLAUDECODE": "1"}, "claude-code"),
    ({"CODEX_THREAD_ID": "thread_17"}, "codex"),
    ({"EXAMPLE_SESSION_ID": "child"}, "generic-cli"),
    ({"DRL_HARNESS": "generic-mcp"}, "generic-mcp"),
    ({"EXAMPLE_PROFILE": "desktop", "DRL_HARNESS": "generic-cli"}, "generic-cli"),
    ({"CODEX_SESSION_ID": "thread", "DRL_HARNESS": " CLAUDE_CODE "}, "claude-code"),
    ({"DRL_HARNESS": "codex-rollout"}, "codex"),
    ({"DRL_HARNESS": "../other", "EXAMPLE_PROFILE": "desktop"}, "generic-cli"),
])
def test_detection_uses_runtime_not_installation(env, expected):
    assert h.detect_harness(env) == expected


@pytest.mark.parametrize('host', [*h.PROFILE_NAMES, 'unknown-client'])
def test_state_resolution_is_lazy_read_only_and_host_independent(monkeypatch, tmp_path, host):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    for key in ("DRL_STATE_HOME", "DRL_GATEWAY_HOME", "DRL_WORKBENCH_ROOT"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("DRL_HARNESS", host)
    monkeypatch.setenv("EXAMPLE_PROFILE", "desktop")
    assert h.state_home() == tmp_path / ".drl"
    assert h.gateway_home() == tmp_path / ".drl/gateway"
    assert h.workbench_root() == tmp_path / ".drl/workbench/tasks"

    monkeypatch.setenv("DRL_STATE_HOME", str(tmp_path / "state"))
    assert h.gateway_home() == tmp_path / "state/gateway"
    assert h.workbench_root() == tmp_path / "state/workbench/tasks"
    monkeypatch.setenv("DRL_GATEWAY_HOME", str(tmp_path / "gw"))
    monkeypatch.setenv("DRL_WORKBENCH_ROOT", str(tmp_path / "tasks"))
    assert h.gateway_home() == tmp_path / "gw"
    assert h.workbench_root() == tmp_path / "tasks"
    assert h.state_home() == tmp_path / "state"
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize('host', [*h.PROFILE_NAMES, 'unknown-client'])
def test_id_validation_checks_syntax_without_rewriting_ids(monkeypatch, host):
    monkeypatch.setenv('DRL_HARNESS', host)
    assert h.stable_id("11111111-2222-4333-8444-555555555555")
    assert not h.stable_id("-" * 36)
    assert h.stable_id("thread_1")
    assert h.stable_id("thread_1", "codex")
    assert h.stable_id("agent:session-1.42", "claude-code")
    for invalid in (None, 42, "", " ", " x", "x\n", "a b", "..", "./id", "a\\b", "C:foo",
                    "redteam-r0", "Red-Team-R17", "red-team-rN", "x" * 256):
        assert not h.stable_id(invalid, host) and not h.stable_id(invalid)


@pytest.mark.parametrize(("host", "journal"), [
    ("generic-cli", "generic"), ("claude-code", "claude"), ("codex", "codex"), ("generic-mcp", "generic"),
])
def test_profiles_are_isolated_advisory_and_renderable(host, journal):
    profile = h.harness_profile(host)
    assert "fallback_reason" not in profile
    assert profile["name"] == profile["harness"] == host
    assert profile["journal_schema"] == journal
    assert profile["enforcement_level"] == "advisory" and profile["e2e_evidence"] == "none"
    text = h.render_profile(host)
    channels = profile["channels"]
    for action in ("article_write", "review_read", "review_submit", "publish"):
        assert channels[action] in text
    if host == "generic-cli":
        assert channels["review_read"] == "python scripts/drl.py cworkbench --call review_read --payload -"
        assert "DRL_WORKBENCH_ROLE=reviewer" in text and "mcp__" not in text
    else:
        assert channels["review_submit"] == "mcp__drlrev__review_submit"
    assert 'review_bind' in channels['next'] and 'session ID' in channels['next']
    assert channels['binding_source'] == host + '-host-bind'
    channels.clear()
    assert h.channel_templates(host)["publish"]


def test_missing_profile_keeps_actual_host_id_policy(monkeypatch, tmp_path):
    monkeypatch.setattr(h, "_PROFILE_DIR", tmp_path)
    monkeypatch.setenv("DRL_HARNESS", "generic-mcp")
    profile = h.harness_profile()
    assert profile["requested_harness"] == "generic-mcp" and profile["name"] == "generic-cli"
    assert profile["fallback_reason"] == "descriptor_unavailable"
    assert "cworkbench --call review_submit" in h.render_profile()
    assert h.stable_id("child_1") and not h.stable_id("../child_1")


def test_invalid_descriptors_cannot_grant_enforcement_or_swap_roles(monkeypatch):
    profile = h.harness_profile("codex")
    monkeypatch.setattr(Path, "read_text", lambda *a, **kw: json.dumps(profile))
    profile["enforcement_level"] = "host-enforced"
    assert h.harness_profile("codex")["enforcement_level"] == "advisory"
    profile["enforcement_level"] = "advisory"
    profile["channels"]["review_submit"] = "mcp__drl__publish"
    assert h.harness_profile("codex")["fallback_reason"] == "descriptor_invalid"
    assert "mcp__" not in h.render_profile("codex")


def test_cli_json_and_render_do_not_expose_session_values(monkeypatch, capsys):
    monkeypatch.setenv("DRL_HARNESS", "codex")
    monkeypatch.setenv("CODEX_THREAD_ID", "private-thread-284")
    assert h.main([]) == 0
    out = capsys.readouterr().out
    assert "private-thread-284" not in out
    assert json.loads(out) == h.harness_profile("codex")
    assert h.main(["--harness", "generic-cli", "--render"]) == 0
    assert capsys.readouterr().out.strip() == h.render_profile("generic-cli")
