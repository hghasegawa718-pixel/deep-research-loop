import json, hashlib, pytest
from pathlib import Path
from scripts.tools import research_closure_v3 as v3

def test_independence_blind_claim_contradicts_session(tmp_path):
    audit={"round":"R2","review_context":{"reviewer_id":"r2","subagent_session_id":"s2","independent":True,"blind":True,"prior_audit_access":False,"reviewer_continuation_of":None,"prompt_sha256":"a"*64}}
    assert v3.validate_independence(audit)["ok"] is True
    sess=tmp_path/"s.jsonl"
    sess.write_text(json.dumps({"type":"tool/call","data":{"name":"pwsh","arguments":{"description":"Read prior round audit for context"}}})+"\n", encoding="utf-8")
    r=v3.validate_independence(audit,sess); assert r["ok"] is False and "INDEPENDENCE_CLAIM_CONTRADICTS_SESSION_HISTORY" in r["errors"]

def test_self_recheck_must_not_be_independent(tmp_path):
    audit={"round":"R6","review_context":{"reviewer_id":"r5","subagent_session_id":"s5","independent":True,"blind":False,"prior_audit_access":False,"reviewer_continuation_of":"R5","prompt_sha256":"a"*64}}
    r=v3.validate_independence(audit); assert "SELF_RECHECK_MISLABELED_AS_INDEPENDENT" in r["errors"]

def test_reread_after_first_retrieval_fails(tmp_path):
    sess=tmp_path/"s.jsonl"; rows=[{"type":"tool/call","data":{"name":"web_search","arguments":{}}},{"type":"tool/call","data":{"name":"pwsh","arguments":{"command":"python awr.py find x"}}},{"type":"tool/call","data":{"name":"pwsh","arguments":{"command":"python drl.py gate reread --round R1 --out r.json"}}}]
    sess.write_text("\n".join(json.dumps(x) for x in rows), encoding="utf-8")
    r=v3.check_reread_timing(sess); assert r["ok"] is False and "REREAD_NOT_PRECEDING_FIRST_RETRIEVAL" in r["errors"]

def test_final_grounding_must_bind_final_sha(tmp_path):
    md=tmp_path/"a.md"; md.write_text("body",encoding="utf-8"); sha=hashlib.sha256(md.read_bytes()).hexdigest()
    g=tmp_path/"g.json"; g.write_text(json.dumps({"summary":{"hard_pass":True,"strict_pass":False}}),encoding="utf-8")
    r=v3.check_final_grounding(md,g); assert r["ok"] is False and "GROUNDING_NOT_BOUND_TO_FINAL" in r["errors"]
    g.write_text(json.dumps({"manuscript_sha256":sha,"summary":{"hard_pass":True,"strict_pass":False}}),encoding="utf-8")
    assert v3.check_final_grounding(md,g)["ok"] is True

def test_state_requires_settled_sources_and_claims(tmp_path):
    st=tmp_path/"s.json"; st.write_text(json.dumps({"delivery":{"status":"draft"},"task":{"phase":"researching"},"sources":[{"id":"S1","url":"x"}],"claims":[],"actions":[],"open_gaps":[],"questions":[]}),encoding="utf-8")
    r=v3.check_research_state_v3(st); assert r["ok"] is False
    for e in ("FINAL_STATE_NOT_SETTLED","STATE_CLAIMS_EMPTY","INVALID_SOURCE_ACCESS","MISSING_SOURCE_LOCAL_PATH","MISSING_SOURCE_SHA256"):
        assert any(e in x for x in r["errors"]), (e, r["errors"])

def test_evidence_manifest_flags_challenge_utf16_derived_and_false_success(tmp_path):
    root=tmp_path/"case"; (root/"raw").mkdir(parents=True)
    (root/"raw/err.json").write_text("<html><title>Wikimedia Error</title></html>",encoding="utf-8")
    (root/"raw/u16.json").write_bytes(b"\xff\xfe{\x00}\x00")
    (root/"raw/r.json").write_text(json.dumps({"ok":True,"empty":False,"unique":0,"returned":0,"routes":[{"ok":False,"status":"empty"}]}),encoding="utf-8")
    (root/"raw/a.txt").write_text("log",encoding="utf-8")
    files=[]
    for rel,kind in [("raw/err.json","json"),("raw/u16.json","json"),("raw/r.json","json"),("raw/a.txt","text")]:
        p=root/rel; files.append({"path":rel,"kind":kind,"bytes":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()})
    m=root/"raw/final-evidence-manifest.json"; m.write_text(json.dumps({"files":files}),encoding="utf-8")
    r=v3.check_evidence_manifest_v3(m,root)
    for e in ("ERROR_OR_CHALLENGE_PAGE_MISLABELED","EVIDENCE_ENCODING_UNDECLARED_UTF16","SEMANTIC_FALSE_SUCCESS","ALL_ROUTES_FAILED","DERIVED_OR_TEXT_PROVENANCE_MISSING"):
        assert any(e in x for x in r["errors"]), (e,r["errors"])


def test_full_closure_manifest_requires_all_artifacts_and_tracks_changes(tmp_path):
    task=tmp_path/"case"; (task/"manuscript").mkdir(parents=True)
    final=task/"final.md"; final.write_text("final",encoding="utf-8")
    (task/"manuscript/result.json").write_text(json.dumps({"sha256":hashlib.sha256(final.read_bytes()).hexdigest()}),encoding="utf-8")
    (task/"research-state.json").write_text("{}",encoding="utf-8")
    (task/"findings-ledger.json").write_text(json.dumps({"findings":[]}),encoding="utf-8")
    (task/"closure-attestation.json").write_text("{}",encoding="utf-8")
    g=task/"grounding.json"; g.write_text("{}",encoding="utf-8")
    (task/"red-team-audit-r1.json").write_text("{}",encoding="utf-8")
    out=task/"closure-manifest.json"
    m=v3.build_closure_manifest_v3(task,final,g,out)
    assert m["manifest_type"]=="closure" and v3.check_closure_manifest_v3(out,task)["ok"] is True
    (task/"red-team-audit-r1.json").write_text("changed",encoding="utf-8")
    assert "CLOSURE_MEMBER_CHANGED:red-team-audit-r1.json" in v3.check_closure_manifest_v3(out,task)["errors"]

def test_truthful_report_rejects_overclaims():
    status={"delivery_grade":"bounded","red_team_independence":"self_recheck","grounding_hard_pass":False,"grounding_strict_pass":False,"quality_status":"not_semantically_validated"}
    r=v3.check_final_report_text("研究已完成，通过独立红队复核，full grounding", status)
    assert r["ok"] is False
    for e in ("FINAL_REPORT_FIELD_MISSING:delivery_grade","FINAL_REPORT_OVERCLAIMS_INDEPENDENT_REDTEAM","FINAL_REPORT_OVERCLAIMS_FULL_GROUNDING","FINAL_REPORT_HIDES_UNVALIDATED_QUALITY"):
        assert e in r["errors"]


def test_joint_closure_delivery_requires_all_v3_subgates(tmp_path):
    # minimal real task with an unbound grounding: should fail grounding and state without crashing
    task=tmp_path/"t"; (task/"manuscript").mkdir(parents=True)
    (task/"research-state.json").write_text(json.dumps({"delivery":{"status":"draft"},"task":{"phase":"researching"},"sources":[],"claims":[],"actions":[],"open_gaps":[],"questions":[]}),encoding="utf-8")
    md=task/"a.md"; md.write_text("body",encoding="utf-8")
    res=task/"manuscript/result.json"; res.write_text(json.dumps({"sha256":hashlib.sha256(md.read_bytes()).hexdigest(),"quality_status":"not_semantically_validated"}),encoding="utf-8")
    g=task/"g.json"; g.write_text(json.dumps({"summary":{"hard_pass":False,"strict_pass":False}}),encoding="utf-8")
    a=task/"a.json"; a.write_text(json.dumps({"schema":"redteam-audit-v1","verdict":"pass","findings":[],"review_context":{"independent":False,"blind":False,"prior_audit_access":False,"reviewer_continuation_of":"R5","prompt_sha256":"a"*64,"reviewer_id":"r5","subagent_session_id":"s"}}),encoding="utf-8")
    att=task/"att.json"; att.write_text("{}",encoding="utf-8")
    r=v3.check_closure_delivery_v3(task,a,att,g,res,md)
    assert r["ok"] is False and r["grounding_hard_pass"] is False and r["state_ok"] is False and "DELIVERY_REQUIRES_CANONICAL_V2_AUDIT" in r["errors"]
