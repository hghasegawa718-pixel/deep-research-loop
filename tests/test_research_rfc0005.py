import json, hashlib, time
from pathlib import Path
from scripts.tools import research_rfc0005 as v5

SID="406e6cec-5f69-46a8-a7a5-3f69fe55183d"

def audit(round="R1", sid=SID, ind=True, blind=True, prior=False, cont=None, composite="a"*64):
    rc={"reviewer_id":"redteam-r1","subagent_session_id":sid,"independent":ind,"blind":blind,"prior_audit_access":prior,"reviewer_continuation_of":cont,"prompt_sha256":"b"*64,"roles_sha256":"c"*64,"fresh_refetch":{"performed":False,"scope":"limited"},"fresh_native_refetch_performed":False}
    return {"schema":"redteam-audit-v2","round":round,"audited_manuscript":{"path":"a.md","revision":1,"manuscript_sha256":"d"*64,"ledger_sha256":"e"*64,"evidence_pack_sha256":"f"*64,"findings_ledger_sha256":"1"*64,"composite_sha256":composite},"verdict":"pass","overall_assessment":"x","argument_map":[],"findings":[],"open_logical_gaps":[],"accepted_evidence_gaps":[],"missing_crucial_tests":[],"review_context":rc,"resolves":{"F1":"resolved"},"resolve_notes":{"F1":"done"}}

def write(p,obj):
    p.write_text(json.dumps(obj),encoding="utf-8"); return p

def test_strict_audit_uuid_composite_roles(tmp_path):
    p=write(tmp_path/"r1.json",audit()); r=v5.validate_audit_strict(p); assert r["ok"]
    bad=audit(sid="redteam-r1"); bad["review_context"]["roles_sha256"]="0"*64; bad["audited_manuscript"].pop("composite_sha256")
    p=write(tmp_path/"bad.json",bad); r=v5.validate_audit_strict(p); assert "SUBAGENT_SESSION_ID_NOT_UUID" in r["errors"] and "AUDITED_COMPOSITE_MISSING" in r["errors"]

def test_handoff_immutability(tmp_path):
    td=tmp_path/"task"; td.mkdir(); a=write(td/"red-team-audit-r1.json",audit()); r=v5.append_handoff(td,a,"redteam-r1",SID); assert r["ok"]
    assert v5.verify_handoff(td,a)["ok"]
    d=json.loads(a.read_text()); d["verdict"]="revise_required"; a.write_text(json.dumps(d),encoding="utf-8")
    assert "AUDIT_MUTATED_AFTER_DELIVERY" in v5.verify_handoff(td,a)["errors"]
    assert "HANDOFF_ALREADY_EXISTS" in v5.append_handoff(td,a,"redteam-r1",SID)["errors"]

def test_final_independence(tmp_path):
    a=write(tmp_path/"r1.json",audit()); assert v5.final_independence(a)["independent_final_pass"] is True
    b=write(tmp_path/"r2.json",audit(round="R2",ind=False,blind=False,prior=True,cont="redteam-r1")); r=v5.final_independence(b); assert not r["ok"] and "FINAL_PASS_NOT_INDEPENDENT" in r["errors"]

def test_grounding_binding(tmp_path):
    res=tmp_path/"result.json"; res.write_text(json.dumps({"sha256":"a"*64,"ledger_sha256":"b"*64,"version":12}),encoding="utf-8"); rs=hashlib.sha256(res.read_bytes()).hexdigest(); g=tmp_path/"g.json"; g.write_text(json.dumps({"manuscript_sha256":"a"*64,"result_sha256":rs,"research_state_sha256":"b"*64,"revision":12}),encoding="utf-8"); assert v5.grounding_binding(g,res)["ok"]
    g.write_text(json.dumps({"manuscript_sha256":"a"*64}),encoding="utf-8"); assert "GROUNDING_BINDING_MISSING:result_sha256" in v5.grounding_binding(g,res)["errors"]

def test_references_orphans_and_gaps(tmp_path):
    md=tmp_path/"a.md"; md.write_text("# x\n\n## 参考文献\n\n[1] A [S001]\n\n[3] B [S002]\n",encoding="utf-8"); st=tmp_path/"s.json"; st.write_text(json.dumps({"sources":[{"id":"S001"},{"id":"S002"},{"id":"S003"}]}),encoding="utf-8"); r=v5.references_audit(md,st); assert "REFERENCES_NUMBER_GAPS" in r["errors"] and "ORPHAN_SOURCES:S003" in r["errors"]

def test_pack_closure_dynamic(tmp_path):
    td=tmp_path/"t"; td.mkdir(); (td/"red-team-audit-r1.json").write_text("{}",encoding="utf-8"); (td/"grounding.json").write_text("{}",encoding="utf-8"); (td/"proofreading-v1.json").write_text("{}",encoding="utf-8"); (td/"closure-attestation.json").write_text("{}",encoding="utf-8"); (td/"findings-ledger.json").write_text("{}",encoding="utf-8"); (td/"result.json").write_text("{}",encoding="utf-8"); (td/"plan.json").write_text("{}",encoding="utf-8")
    files=[]
    for name in ["red-team-audit-r1.json","grounding.json","proofreading-v1.json","closure-attestation.json","findings-ledger.json","result.json","plan.json"]:
        q=td/name; files.append({"path":name,"sha256":hashlib.sha256(q.read_bytes()).hexdigest(),"bytes":q.stat().st_size})
    pack=td/"evidence-pack.json"; pack.write_text(json.dumps({"files":files}),encoding="utf-8"); assert v5.evidence_pack_closure(td,1,pack)["ok"]
