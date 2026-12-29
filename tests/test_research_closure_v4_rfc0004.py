import json, hashlib, pytest
from pathlib import Path
from scripts.tools import research_closure_v4 as v4

def test_packet_provenance_and_receipt_hash(tmp_path):
    p=tmp_path/"p.json"; p.write_text(json.dumps({"revision":"v1","manuscript_sha256":"a"*64,"research_state_sha256":"b"*64}),encoding="utf-8")
    r=v4.validate_packet_provenance(p); assert r["ok"] is False and "PACKET_PROVENANCE_MISSING:generated_at" in r["errors"]
    p.write_text(json.dumps({"revision":"v1","manuscript_sha256":"a"*64,"research_state_sha256":"b"*64,"generated_at":"2026-12-29"}),encoding="utf-8")
    rec=tmp_path/"rec.json"; rec.write_text(json.dumps({"packet_sha256":hashlib.sha256(p.read_bytes()).hexdigest()}),encoding="utf-8")
    assert v4.validate_packet_provenance(p,rec)["ok"] is True
    rec.write_text(json.dumps({"packet_sha256":"0"*64}),encoding="utf-8")
    assert any("PACKET_SHA_MISMATCH" in e for e in v4.validate_packet_provenance(p,rec)["errors"])

def test_resolves_bare_and_rationale(tmp_path):
    a=tmp_path/"a.json"; a.write_text(json.dumps({"findings":[],"resolves":{f"F{i}":"confirmed" for i in range(3)}}),encoding="utf-8")
    r=v4.validate_resolves_quality(a); assert "BARE_CONFIRMED_RESOLVE:3" in r["errors"] and any("RESOLVES_EXCEED" in e for e in r["errors"])
    a.write_text(json.dumps({"findings":[1,2,3],"resolves":{"F1":{"rationale":"fixed at L10","final_locator":"L10"}}}),encoding="utf-8")
    assert v4.validate_resolves_quality(a)["ok"] is True

def test_fresh_refetch_fields_and_shared_hash(tmp_path):
    a=tmp_path/"a.json"; a.write_text(json.dumps({"review_context":{"fresh_native_refetch_performed":True,"fresh_refetch":{"sources_refetched":[{"url":"u1","sha256":"a"*64},{"url":"u2","sha256":"a"*64}]}}}),encoding="utf-8")
    r=v4.validate_fresh_refetch(a)
    for e in ("REFTCH_FIELD_MISSING","FRESH_REFETCH_SHARED_HASH"):
        assert any(e in x for x in r["errors"])

def test_claim_quote_and_plan_binding_and_pack(tmp_path):
    st=tmp_path/"s.json"; st.write_text(json.dumps({"claims":[{"id":"C1","evidence":[{"source_id":"S1","relation":"supports"}]}]}),encoding="utf-8")
    r=v4.validate_claim_quotes(st); assert "NO_CLAIM_EDGE_QUOTES" in r["errors"] and "CLAIM_EDGE_QUOTE_MISSING:C1:S1" in r["errors"]
    task=tmp_path/"t"; (task/"manuscript/plan-history").mkdir(parents=True)
    plan={"revision":2,"assemblies":[]}; (task/"manuscript/plan.json").write_text(json.dumps(plan),encoding="utf-8")
    (task/"manuscript/plan-history/v0002.json").write_text(json.dumps(plan),encoding="utf-8")
    res=task/"result.json"; res.write_text(json.dumps({"plan_sha256":hashlib.sha256((task/"manuscript/plan.json").read_bytes()).hexdigest()}),encoding="utf-8")
    assert v4.validate_plan_binding(task,res)["ok"] is True
    pack=task/"evidence-pack.json"; pack.write_text(json.dumps({"files":[{"path":"red-team-audit-r1.json"}]}),encoding="utf-8")
    r=v4.validate_closure_pack_coverage(pack,task); assert "CLOSURE_PACK_MISSING:closure_attestation" in r["errors"]

def test_proofreading_contradiction(tmp_path):
    p=tmp_path/"p.json"; p.write_text(json.dumps({"notes":"不称年龄门","known_limitations":["因年龄门未取得"],"manuscript_sha256":"a"*64}),encoding="utf-8")
    r=v4.validate_proofreading_consistency(p); assert "PROOFREADING_AGE_GATE_CONTRADICTION" in r["errors"]
