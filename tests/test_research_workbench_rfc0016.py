from __future__ import annotations

import importlib
import round_support as cases
import pytest
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "scripts" / "tools"
SCRIPT = TOOLS / "research_drl_workbench.py"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))


def _wb(tmp_path, monkeypatch, role="main"):
    monkeypatch.setenv("DRL_WORKBENCH_ROOT", str(tmp_path / "tasks"))
    monkeypatch.setenv("DRL_GATEWAY_HOME", str(tmp_path / "gateway"))
    monkeypatch.setenv("DRL_WORKBENCH_ROLE", role)
    import research_drl_workbench as w
    monkeypatch.setattr(w.rounds.public, 'fetch_public', lambda url: cases.BODIES[url].encode())
    return importlib.reload(w)


def test_tool_surface_is_only_semantic_allowlist(tmp_path, monkeypatch):
    w = _wb(tmp_path, monkeypatch, "main")
    names = [t["name"] for t in w.TOOLS]
    assert names == ["task_open", "article_write", "status", "ground", "review_request", "review_bind", "publish", "investigate", "artifact_submit", "source_read", "restart_round", "search"]
    forbidden = {"write", "edit", "pwsh", "bash", "terminal", "subagent", "present", "seal", "publish_any_path"}
    assert not (set(names) & forbidden)
    r = _wb(tmp_path, monkeypatch, "reviewer")
    assert [t["name"] for t in r.TOOLS] == ["review_read", "review_submit"]
    assert not (set(t["name"] for t in r.TOOLS) & forbidden)


def test_semantic_effects_and_seal_gate(tmp_path, monkeypatch):
    w = _wb(tmp_path, monkeypatch)
    r = w.op_task_open("Controlled test question?", "Controlled test", "academic-tech", "2026-12-30")
    assert r["ok"] and r["current_revision"] == "v0001"
    tid = r["task_id"]
    # No caller-controlled path exists in any tool schema; invalid ids are refused.
    assert w.op_status("../outside")["errors"] == ["INVALID_TASK_ID"]
    first_schema_props = set(w.TOOLS[1]["inputSchema"]["properties"])
    assert first_schema_props == {"task_id", "base_revision", "content"}

    draft = "# Controlled draft\n\nThis is a test statement with no cited source.\n"
    wr = w.op_article_write(tid, "v0001", draft)
    assert wr["ok"] and wr["revision"] == "v0002"
    assert len(wr["article_sha256"]) == 64 and wr["gateway_receipt"]["seq"] >= 2
    # Immutable revision chain: old base cannot be overwritten, no caller path can target it.
    stale = w.op_article_write(tid, "v0001", "# overwrite")
    assert stale == {"ok": False, "errors": ["BASE_REVISION_STALE"], "current_revision": "v0002"}
    st = w.op_status(tid)
    assert st["ok"] and st["sealed"] is False and st["accepted"] is False
    assert st["delivery_status"] == "unattested_draft"

    pub = w.op_publish(tid)
    assert pub["ok"] is False and pub["accepted"] is False and pub["enforcement_level"] == "advisory"
    assert pub["delivery_status"] == "unattested_draft"
    assert "LIFECYCLE_SEAL_MISSING" in pub["errors"]
    # Only fixed task files exist; no raw deliverables/manifest can be minted by the model tools.
    assert not list((tmp_path / "tasks").glob("**/lifecycle-manifest.json"))
    assert w.gw.verify_receipts()["ok"] is True


def test_grounding_returns_real_failure_without_publishing(tmp_path, monkeypatch):
    w = _wb(tmp_path, monkeypatch)
    r = w.op_task_open("Grounding test?", title="Grounding test", mode="forensic", as_of="2026-12-30")
    tid = r["task_id"]
    w.op_article_write(tid, "v0001", "# Draft\n\nIn 2004 the first version was released and caused a global wave.\n")
    g = w.op_ground(tid)
    assert g["ok"] and g["tool_ok"] is True
    assert g["hard_pass"] is False
    assert g["uncited_high_risk_count"] >= 1
    assert g["revision"] == "v0002" and len(g["article_sha256"]) == 64
    assert w.op_publish(tid)["accepted"] is False


def test_mcp_stdio_lists_semantic_tools_and_denies_publish(tmp_path, monkeypatch):
    env = os.environ.copy()
    env["DRL_WORKBENCH_ROOT"] = str(tmp_path / "tasks")
    env["DRL_GATEWAY_HOME"] = str(tmp_path / "gateway")
    env["PYTHONUTF8"] = "1"
    env["DRL_WORKBENCH_ROLE"] = "main"
    p = subprocess.Popen([sys.executable, str(SCRIPT)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", env=env)

    def rpc(rid, method, params=None):
        req = {"jsonrpc": "2.0", "method": method}
        if rid is not None:
            req["id"] = rid
        if params is not None:
            req["params"] = params
        p.stdin.write(json.dumps(req, ensure_ascii=False) + "\n")
        p.stdin.flush()
        if rid is None:
            return None
        return json.loads(p.stdout.readline())

    try:
        init = rpc(1, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "pytest", "version": "1"}})
        assert init["result"]["serverInfo"]["name"] == "drl-controlled-workbench"
        assert "no raw filesystem" in init["result"]["instructions"]
        rpc(None, "notifications/initialized", {})
        listed = rpc(2, "tools/list", {})
        assert [t["name"] for t in listed["result"]["tools"]] == ["task_open", "article_write", "status", "ground", "review_request", "review_bind", "publish", "investigate", "artifact_submit", "source_read", "restart_round", "search"]
        opened = rpc(3, "tools/call", {"name": "task_open", "arguments": {"question": "MCP task?", "mode": "forensic"}})
        assert opened["result"]["isError"] is False
        tid = json.loads(opened["result"]["content"][0]["text"])["task_id"]
        denied = rpc(4, "tools/call", {"name": "publish", "arguments": {"task_id": tid}})
        assert denied["result"]["isError"] is True
        payload = json.loads(denied["result"]["content"][0]["text"])
        assert payload["accepted"] is False and payload["delivery_status"] == "unattested_draft"
        absent = rpc(5, "tools/call", {"name": "pwsh", "arguments": {"command": "whoami"}})
        assert absent["result"]["isError"] is True and "TOOL_NOT_FOUND:pwsh" in absent["result"]["content"][0]["text"]
    finally:
        p.stdin.close()
        p.wait(timeout=10)
        assert p.returncode == 0

def test_ticket_bound_review_grounding_and_signed_publish(tmp_path, monkeypatch):
    w = _wb(tmp_path, monkeypatch, "main")
    opened = w.op_task_open("Controlled positive smoke?", "Controlled positive smoke", mode="forensic", as_of="2026-12-30")
    tid = opened["task_id"]
    # This protocol smoke checks mechanics only; hard_pass here is not a truth claim.
    assert w.op_investigate(tid, cases.plan())['ok']
    good = cases.paper()
    wr = w.op_article_write(tid, "v0001", good)
    assert wr["ok"] and wr["revision"] == "v0002"
    g = w.op_ground(tid, packet=cases.packet())
    assert g["ok"] and g["hard_pass"] is True
    req = w.op_review_request(tid)
    assert req["ok"] and req["round"] == "R1" and req["revision"] == "v0002"
    ticket = req["ticket_id"]
    fake_reviewer_session = "11111111-2222-4333-8444-555555555555"
    bound = w.op_review_bind(ticket, fake_reviewer_session)
    assert bound["ok"] and bound["reviewer_session_id"] == fake_reviewer_session
    # Main-role MCP does not expose/submit reviewer opinions. Production uses a separate reviewer process.
    assert w.op_review_submit(ticket, {"verdict": "pass", "summary": "ok", "findings": []})["errors"] == ["TOOL_NOT_ALLOWED_FOR_ROLE"]
    w.ROLE = "reviewer"
    assert w.op_publish(tid)["errors"] == ["TOOL_NOT_ALLOWED_FOR_ROLE"]
    monkeypatch.setenv('DRL_REVIEWER_SESSION_ID', fake_reviewer_session)
    snap = w.op_review_read(ticket)
    assert snap["ok"] and "Smoke test" in snap["snapshot"] and snap["article_sha256"] == wr["article_sha256"]
    denied = w.op_review_submit(ticket, {"verdict": "pass", "summary": "bad", "findings": [{"id": "F1", "severity": "BLOCKER", "claim": "bad"}]})
    assert denied["ok"] is False and denied["errors"] == ["PASS_WITH_BLOCKING_FINDINGS"]
    sub = w.op_review_submit(ticket, {"verdict": "pass", "summary": "protocol smoke only", "claim_checks": cases.checks(), "findings": []})
    assert sub["ok"] and sub["sealed"] is True and sub["verdict"] == "pass"
    audit_path = tmp_path / "gateway" / "workbench-audits" / f"{tid}-R1-{ticket}.json"
    assert audit_path.is_file()
    canon = json.loads(audit_path.read_text(encoding="utf-8"))
    assert canon["review_context"]["subagent_session_id"] == fake_reviewer_session
    assert canon["audited_manuscript"]["manuscript_sha256"] == wr["article_sha256"]
    # Main role is the only role exposing publish.
    w.ROLE = "main"
    pub = w.op_publish(tid)
    assert pub["ok"] and pub["accepted"] is True and pub["delivery_status"] == "sealed"
    assert pub["artifact_text"] == good and pub["article_sha256"] == wr["article_sha256"]
    st = w.op_status(tid)
    assert st["ok"] and st["accepted"] is True and st["workbench_sealed"] is True
    # Any new revision invalidates the old seal until a new review is completed.
    wr2 = w.op_article_write(tid, "v0002", good + "\n追加修订。\n")
    assert wr2["ok"] and wr2["revision"] == "v0003"
    stale = w.op_publish(tid)
    assert stale["ok"] is False and stale["accepted"] is False
    assert "WORKBENCH_SEAL_REVISION_MISMATCH" in stale["errors"]
    assert w.gw.verify_receipts()["ok"] is True


@pytest.mark.parametrize('host', ['generic-cli', 'generic-mcp', 'claude-code', 'codex', 'unknown-client'])
@pytest.mark.parametrize('flag', ['--bind', '--host-bind'])
def test_bind_aliases_enforce_same_reviewer_contract(tmp_path, monkeypatch, host, flag):
    monkeypatch.setenv('DRL_HARNESS', host)
    monkeypatch.delenv('DRL_REVIEWER_SESSION_ID', raising=False)
    w = _wb(tmp_path, monkeypatch, "main")
    opened = w.op_task_open("Host auto-bind test?", "Host auto-bind", mode="forensic", as_of="2026-12-30")
    tid = opened["task_id"]
    assert w.op_investigate(tid, cases.plan())['ok']
    good = cases.paper('Protocol fixture')
    w.op_article_write(tid, "v0001", good)
    assert w.op_ground(tid, packet=cases.packet())["hard_pass"] is True
    req = w.op_review_request(tid)
    assert req['ok'] and 'review_bind' in req['next'] and 'session ID' in req['next']
    ticket = req["ticket_id"]
    child = 'review:worker-01' if flag == '--host-bind' else 'aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee'
    w.ROLE = 'reviewer'
    audit_body = {'claim_checks':cases.checks(), 'verdict': 'pass', 'summary': 'protocol fixture only', 'findings': []}
    assert w.op_review_read(ticket)['errors'] == ['REVIEWER_NOT_BOUND']
    assert w.op_review_submit(ticket, audit_body)['errors'] == ['REVIEWER_NOT_BOUND']
    assert w.op_host_bind(ticket, child)['errors'] == ['TOOL_NOT_ALLOWED_FOR_ROLE']
    w.ROLE = 'main'
    env = os.environ.copy(); env.update({"DRL_WORKBENCH_ROOT": str(tmp_path / "tasks"), "DRL_GATEWAY_HOME": str(tmp_path / "gateway"), "DRL_WORKBENCH_ROLE": "main", "PYTHONUTF8": "1"})
    cp = subprocess.run([sys.executable, str(SCRIPT), flag, ticket, child, "--reviewer-name", "blind-reviewer-auto"], capture_output=True, text=True, encoding="utf-8", env=env, timeout=20)
    assert cp.returncode == 0, cp.stderr + cp.stdout
    out = json.loads(cp.stdout)
    assert out["ok"] and out["reviewer_session_id"] == child and out["binding_source"] == "portable-cli"
    stored, err = w._load_ticket(ticket); assert err is None
    assert stored["reviewer_session_id"] == child and stored["reviewer_name"] == "blind-reviewer-auto"
    assert stored["binding_source"] == "portable-cli"
    # Replayed host event is idempotent; another child cannot steal the ticket.
    again = w.op_host_bind(ticket, child, "blind-reviewer-auto")
    assert again["ok"] and again.get("already_bound") is True
    conflict = w.op_host_bind(ticket, "bbbbbbbb-cccc-4ddd-8eee-ffffffffffff", "blind-reviewer-other")
    assert conflict == {"ok": False, "errors": ["TICKET_ALREADY_BOUND_TO_ANOTHER_REVIEWER"]}
    w.ROLE = 'reviewer'
    monkeypatch.setenv('DRL_REVIEWER_SESSION_ID', 'another-session')
    assert w.op_review_read(ticket)['errors'] == ['SESSION_ID_MISMATCH']
    assert w.op_review_submit(ticket, audit_body)['errors'] == ['SESSION_ID_MISMATCH']
    monkeypatch.setenv('DRL_REVIEWER_SESSION_ID', child)
    assert w.op_review_read(ticket)['snapshot'] == good
    assert w.op_review_submit(ticket, audit_body)['ok'] is True
    audit = json.loads((tmp_path / "gateway" / "workbench-audits" / f"{tid}-R1-{ticket}.json").read_text(encoding="utf-8"))
    assert audit["review_context"]["subagent_session_id"] == child
    assert audit["identity_attestation"] == "unverified" and audit["independence_attestation"] == "unverified"
    assert w.gw.verify_receipts()["ok"] is True
