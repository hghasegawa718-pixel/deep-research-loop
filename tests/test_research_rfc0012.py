import json, hashlib
from pathlib import Path
from scripts.tools import research_gateway as g

def test_task_open_creates_managed_task(tmp_path):
    t=tmp_path/"task"; r=g.task_open(str(t),"q","title")
    assert r["ok"] and r["gateway_task_opened"]
    s=json.loads((t/"research-state.json").read_text(encoding="utf-8")); assert s.get("gateway_task_id")
    assert (t/"manuscript/drafts/v0001/article.md").is_file()
    assert (t/"manuscript/plan.json").is_file()
    assert r.get("gateway_receipt",{}).get("seq",0)>0

def test_final_guard_rejects_unsealed_report_link(tmp_path):
    t=tmp_path/"task"; t.mkdir(); rep=t/"report.md"; rep.write_text("x",encoding="utf-8")
    r=g.final_guard(f"[report]({rep.as_posix()})", str(t))
    assert not r["ok"] and any("UNSEALED_DELIVERY_LINK" in e for e in r["errors"]) and r["delivery_status"]=="unattested_draft"

def test_reviewer_event_requires_gateway_prompt(tmp_path):
    t=tmp_path/"task"; t.mkdir(); a=t/"red-team-audit-r1.json"
    a.write_text(json.dumps({"schema":"redteam-audit-v2","round":"R1","verdict":"pass","review_context":{"subagent_session_id":"x"},"audited_manuscript":{}}),encoding="utf-8")
    r=g.reviewer_event(str(t),"R1",str(a),"x")
    assert not r["ok"] and any("PROMPT_NOT_ISSUED" in e for e in r["errors"])


def test_target_incident_replay_blocks_legacy_root_report(tmp_path):
    from scripts.tools import research_lifecycle as lc
    import json
    t=tmp_path/"rpg-maker-horror-research"; (t/"receipts").mkdir(parents=True); (t/"manuscript").mkdir()
    # target-like legacy state: no gateway_task_id, draft/researching, sources only
    (t/"research-state.json").write_text(json.dumps({"version":1,"sources":[{"id":"S001"}],"claims":[],"actions":[],"delivery":{"status":"draft"},"task":{"phase":"researching"}}),encoding="utf-8")
    root=tmp_path/"rpg-maker-horror-report.md"; root.write_text("# legacy root report",encoding="utf-8")
    v=lc.verify(t)
    assert not v["ok"]
    for e in ["CASE_NOT_GATEWAY_OPENED","REPORT_OUTSIDE_MANAGED_MANUSCRIPT","HOST_JOURNAL_MISSING","LIFECYCLE_EVENTS_MISSING","AUDIT_MISSING"]:
        assert e in v["errors"], (e,v["errors"])
    fg=g.final_guard(f"[report]({root.as_posix()})",str(t))
    assert not fg["ok"] and any("UNSEALED_DELIVERY_LINK" in e for e in fg["errors"])
    assert fg["delivery_status"]=="unattested_draft"
