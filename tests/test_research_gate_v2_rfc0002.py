import hashlib, json, pytest
from scripts.tools import research_gate as rg
from pathlib import Path

def _sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def _v2_task(tmp_path):
    (tmp_path/"article.md").write_text("# article\nbody\n", encoding="utf-8")
    (tmp_path/"research-state.json").write_text(json.dumps({"claims":[{"id":"C1","kind":"fact","evidence":[{"source_id":"S1","relation":"supports","reviewed":True}]}]}), encoding="utf-8")
    ev=tmp_path/"evidence.txt"; ev.write_text("evidence body\n", encoding="utf-8")
    pack={"files":[{"path":"evidence.txt","sha256":_sha(ev),"bytes":ev.stat().st_size}]}
    ep=tmp_path/"evidence-pack.json"; ep.write_text(json.dumps(pack), encoding="utf-8")
    fl=tmp_path/"findings-ledger.json"; fl.write_text(json.dumps({"rounds":["R1"],"findings":[]}), encoding="utf-8")
    hs={n:_sha(tmp_path/n) for n in ("article.md","research-state.json","evidence-pack.json","findings-ledger.json")}
    comp=hashlib.sha256("|".join([hs["article.md"],hs["research-state.json"],hs["evidence-pack.json"],hs["findings-ledger.json"]]).encode()).hexdigest()
    a={"schema":"redteam-audit-v2","round":"R1","auditor":"rt-test","audited_manuscript":{"path":"article.md","revision":1,"manuscript_sha256":hs["article.md"],"ledger_sha256":hs["research-state.json"],"evidence_pack_sha256":hs["evidence-pack.json"],"findings_ledger_sha256":hs["findings-ledger.json"],"composite_sha256":comp},"verdict":"pass","overall_assessment":"bounded","argument_map":{"c":["s"]},"findings":[],"open_logical_gaps":[],"accepted_evidence_gaps":[{"id":"G1","kind":"scope_limitation","summary":"bounded"}],"missing_crucial_tests":[],"review_context":{"fresh_native_refetch_performed":True,"live_recheck_limited":True,"fresh_refetch":{"performed":True,"scope":"limited","sources_refetched":[{"url":"https://example.org","http_status":200,"sha256":"a"*64,"bytes":1}]},"skill_sha256":_sha(rg.DEFAULT_SKILL),"roles_sha256":_sha(rg.DEFAULT_ROLES)}}
    ap=tmp_path/"red-team-audit-r1.json"; ap.write_text(json.dumps(a), encoding="utf-8")
    return ap,a

def test_v2_evidence_member_tamper_and_skill_hash(tmp_path):
    ap,a=_v2_task(tmp_path)
    assert rg.validate_audit(a,audit_path=ap,task_dir=tmp_path)["ok"] is True
    (tmp_path/"evidence.txt").write_text("tampered\n", encoding="utf-8")
    assert any("EVIDENCE_MEMBER_HASH_MISMATCH" in e for e in rg.validate_audit(a,audit_path=ap,task_dir=tmp_path)["errors"])
    a["review_context"]["skill_sha256"]="a"*64
    assert "SKILL_SHA256_MISMATCH" in rg.validate_audit(a,audit_path=ap,task_dir=tmp_path)["errors"]

def test_v2_rejects_process_gap_and_empty_refetch(tmp_path):
    ap,a=_v2_task(tmp_path)
    a["accepted_evidence_gaps"]=[{"id":"G1","kind":"process_integrity","summary":"ledger open"}]
    assert any("ACCEPTED_GAP_FORBIDDEN_KIND" in e for e in rg.validate_audit(a,audit_path=ap,task_dir=tmp_path)["errors"])
    a["accepted_evidence_gaps"]=[{"id":"G1","kind":"scope_limitation","summary":"bounded"}]
    a["review_context"]["fresh_refetch"]["sources_refetched"]=[]
    assert "REFTCH_EVIDENCE_MISSING" in rg.validate_audit(a,audit_path=ap,task_dir=tmp_path)["errors"]

def test_quote_check_rejects_zero_quotes(tmp_path):
    st=tmp_path/"research-state.json"; st.write_text(json.dumps({"sources":[{"id":"S1","local_path":"x.txt"}],"claims":[{"id":"C1","kind":"fact","evidence":[{"source_id":"S1","relation":"supports"}]}]}), encoding="utf-8")
    r=rg.check_quotes(st); assert r["ok"] is False and "NO_QUOTES_CHECKED" in r["errors"]

def test_findings_check_requires_every_audit_round(tmp_path):
    (tmp_path/"findings-ledger.json").write_text(json.dumps({"rounds":["R1"],"findings":[]}), encoding="utf-8")
    (tmp_path/"red-team-audit-r1.json").write_text(json.dumps({"round":"R1","findings":[]}), encoding="utf-8")
    (tmp_path/"red-team-audit-r2.json").write_text(json.dumps({"round":"R2","findings":[{"id":"X1","severity":"MODERATE"}]}), encoding="utf-8")
    r=rg.check_findings(tmp_path); assert r["ok"] is False and any("AUDIT_NOT_INGESTED" in e for e in r["errors"])


def test_closure_attestation_binds_settled_findings_ledger(tmp_path):
    ap,a=_v2_task(tmp_path)
    out=tmp_path/"closure-attestation.json"
    att=rg.attest_closure(tmp_path, ap, out)
    assert att["schema"]=="drl-closure-attestation-v1"
    assert att["findings_ledger_sha256_settled"]==_sha(tmp_path/"findings-ledger.json")
    assert rg.check_closure_attestation(tmp_path, out)["ok"] is True
    # after attestation, changing findings-ledger invalidates closure
    fl=tmp_path/"findings-ledger.json"; d=json.loads(fl.read_text(encoding="utf-8")); d["revision"]=999; fl.write_text(json.dumps(d), encoding="utf-8")
    r=rg.check_closure_attestation(tmp_path, out); assert r["ok"] is False and "CLOSURE_SETTLED_FINDINGS_LEDGER_CHANGED" in r["errors"]


def test_status_generator_recomputes_and_joint_delivery(tmp_path):
    ap,a=_v2_task(tmp_path)
    att=tmp_path/"closure-attestation.json"; rg.attest_closure(tmp_path, ap, att)
    g=tmp_path/"grounding.json"; g.write_text(json.dumps({"summary":{"hard_pass":True,"strict_pass":False,"snippet_level_citation_count":2,"unreviewed_citation_count":0}}), encoding="utf-8")
    res=tmp_path/"result.json"; res.write_text(json.dumps({"length":{"target_met":True,"actual":100,"target":100},"status":"assembled_full"}), encoding="utf-8")
    out=tmp_path/"status.json"; rg.write_closure_status(tmp_path,out,grounding_path=g,attestation_path=att)
    st=json.loads(out.read_text(encoding="utf-8")); assert st["redteam_findings"]==0 and st["findings_open"]==0 and st["redteam_verdict"]=="pass"
    assert rg.check_closure_status(tmp_path,out)["ok"] is True
    jd=rg.check_closure_delivery(tmp_path,ap,att,g,res,"bounded")
    assert jd["ok"] is True and jd["grounding_strict_pass"] is False
    full=rg.check_closure_delivery(tmp_path,ap,att,g,res,"full"); assert full["ok"] is False
    # stale hand-written count is rejected
    st["findings_open"]=9; out.write_text(json.dumps(st),encoding="utf-8")
    assert any("findings_open" in e for e in rg.check_closure_status(tmp_path,out)["errors"])
