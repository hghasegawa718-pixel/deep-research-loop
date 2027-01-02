import json, hashlib
from pathlib import Path
from scripts.tools import research_lifecycle as lc
from scripts.tools import research_gate as rg
SID="406e6cec-5f69-46a8-a7a5-3f69fe55183d"

def _valid_reread(path, round_id):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(rg.make_reread_receipt(rg.DEFAULT_SKILL,None,round_id)),encoding="utf-8")
    return path

def mk(task,round_id="R1",verdict="pass",independent=True,blind=True,prior=False,cont=None,ledger=None,with_reread=False,article="v1"):
    (task/"receipts").mkdir(parents=True,exist_ok=True); art=task/"article.md"; art.write_text(article,encoding="utf-8")
    prompt=task/"prompt.txt"; prompt.write_text("canonical prompt",encoding="utf-8")
    audit=task/f"red-team-audit-r{round_id}.json"
    a={"schema":"redteam-audit-v2","round":"R"+round_id,"verdict":verdict,"findings":[],"review_context":{"subagent_session_id":SID,"independent":independent,"blind":blind,"prior_audit_access":prior,"reviewer_continuation_of":cont,"prompt_sha256":hashlib.sha256(prompt.read_bytes()).hexdigest()},"audited_manuscript":{"manuscript_sha256":hashlib.sha256(art.read_bytes()).hexdigest()}}
    audit.write_text(json.dumps(a),encoding="utf-8")
    lc.issue_prompt(task,"R"+round_id,art,"redteam-r1",prompt)
    r=lc.record_reviewer(task,"R"+round_id,audit,SID); assert r["ok"],r
    if with_reread:
        nxt="R"+str(int(round_id)+1); rr=_valid_reread(task/f"reread-r{int(round_id)+1}.json",nxt); res=lc.record_reread(task,nxt,rr); assert res["ok"],res
    if ledger is not None: (task/"findings-ledger.json").write_text(json.dumps(ledger),encoding="utf-8")
    return audit

def test_prompt_reviewer_event_and_mutation(tmp_path):
    t=tmp_path/"t"; a=mk(t,"1",with_reread=False,ledger={"rounds":["R1"],"findings":[]}); v=lc.verify(t); assert any("REREAD_AFTER_AUDIT_MISSING" in e for e in v["errors"])
    d=json.loads(a.read_text()); d["verdict"]="revise_required"; a.write_text(json.dumps(d),encoding="utf-8"); v=lc.verify(t); assert any("AUDIT_MUTATED:R1" in e for e in v["errors"])

def test_r5_pass_open_findings_blocked(tmp_path):
    t=tmp_path/"t"; mk(t,"5",verdict="pass",with_reread=True,ledger={"rounds":["R1","R2","R3","R4"],"findings":[{"id":"F01","status":"open"}]}); v=lc.verify(t); assert any("FINAL_PASS_WITH_OPEN_FINDINGS" in e for e in v["errors"]) and any("LEDGER_MISSING_AUDIT_ROUND:R5" in e for e in v["errors"])

def test_nonindependent_final_blocked(tmp_path):
    t=tmp_path/"t"; mk(t,"1",verdict="pass",independent=False,blind=False,prior=True,cont="R0",with_reread=True,ledger={"rounds":["R1"],"findings":[]}); v=lc.verify(t); assert any("FINAL_PASS_NOT_INDEPENDENT" in e for e in v["errors"])

def test_verify_path_requires_seal(tmp_path):
    t=tmp_path/"t"; t.mkdir(); f=t/"x.md"; f.write_text("x",encoding="utf-8"); r=lc.verify_path(t,f); assert "LIFECYCLE_SEAL_MISSING" in r["errors"]
    (t/"deliverables").mkdir(); m={"artifact_path":str(f.resolve()),"artifact_sha256":hashlib.sha256(f.read_bytes()).hexdigest()}; (t/"deliverables/lifecycle-manifest.json").write_text(json.dumps(m),encoding="utf-8"); assert lc.verify_path(t,f)["ok"]

def test_events_append_only(tmp_path):
    t=tmp_path/"t"; (t/"receipts").mkdir(parents=True); lc.record_reread(t,"R1",t/"receipts") if False else None
    r1=_valid_reread(tmp_path/"rr1.json","R1"); r2=_valid_reread(tmp_path/"rr2.json","R2")
    assert lc.record_reread(t,"R1",r1)["ok"]; assert lc.record_reread(t,"R2",r2)["ok"]; lines=(t/"receipts/lifecycle-events.jsonl").read_text().splitlines(); assert len(lines)==2


def test_incident_replay_02_to_05(tmp_path):
    # 02-like: closure false / no lifecycle events; cannot seal
    t2=tmp_path/"02"; (t2/"receipts").mkdir(parents=True); v=lc.verify(t2); assert not v["ok"] and any("LIFECYCLE_EVENTS_MISSING" in e for e in v["errors"]) and v["sealed"] is False
    # 04-like: no audit at all
    t4=tmp_path/"04"; t4.mkdir(); v=lc.verify(t4); assert any("AUDIT_MISSING" in e for e in v["errors"])
    # 03-like: mutate audit after delivery -> AUDIT_MUTATED
    t3=tmp_path/"03"; a=mk(t3,"1",with_reread=True,ledger={"rounds":["R1"],"findings":[]}); d=json.loads(a.read_text()); d["findings"]=[{"id":"X"}]; a.write_text(json.dumps(d),encoding="utf-8"); v=lc.verify(t3); assert any("AUDIT_MUTATED:R1" in e for e in v["errors"])
    # 05-like: pass + open findings + missing final round apply
    t5=tmp_path/"05"; mk(t5,"5",verdict="pass",with_reread=True,ledger={"rounds":["R1","R2","R3","R4"],"findings":[{"id":"F01","status":"open"}]}); v=lc.verify(t5); assert any("FINAL_PASS_WITH_OPEN_FINDINGS" in e for e in v["errors"]) and any("LEDGER_MISSING_AUDIT_ROUND:R5" in e for e in v["errors"])


def test_rfc0010_admission_requires_host_journal(tmp_path):
    from scripts.tools import research_e2e_admission as adm
    t=tmp_path/"t"; mk(t,"1",with_reread=True,ledger={"rounds":["R1"],"findings":[]})
    r=adm.admission(t); assert not r["accepted"] and r["enforcement_level"]=="advisory" and r["delivery_status"]=="unattested_draft" and any("HOST_JOURNAL_MISSING" in e for e in r["errors"])
