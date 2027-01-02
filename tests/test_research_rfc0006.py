import json, hashlib
from scripts.tools import research_rfc0006 as v6
from scripts.tools import research_gate as rg
SID="406e6cec-5f69-46a8-a7a5-3f69fe55183d"

def test_free_text_prompt_rejected(tmp_path):
    p=tmp_path/"p.txt"; p.write_text("请做一次续审（非独立、非盲审），逐条简短回复。不要修改文件，只返回审查意见。",encoding="utf-8")
    r=v6.validate_prompt(p); assert "PROMPT_NOT_CANONICAL:输出路径" in r["errors"] and "PROMPT_FORBIDS_AUDIT_JSON:只返回审查意见" in r["errors"]
    p.write_text("输出路径：a.json\n输出 schema：s\n只输出符合 schema 的 UTF-8 JSON\naudited_manuscript\nreview_context",encoding="utf-8"); assert v6.validate_prompt(p)["ok"]

def test_missing_audit_and_bad_uuid(tmp_path):
    p=tmp_path/"p.txt"; p.write_text("输出路径\n输出 schema\n只输出符合 schema 的 UTF-8 JSON\naudited_manuscript\nreview_context",encoding="utf-8"); assert "AUDIT_MISSING" in v6.validate_prompt(p,tmp_path/"a.json")["errors"]
    a=tmp_path/"a.json"; a.write_text(json.dumps({"schema":"redteam-audit-v2","review_context":{"subagent_session_id":"redteam-r0"}}),encoding="utf-8"); assert "AUDIT_SESSION_NOT_UUID" in v6.validate_prompt(p,a)["errors"]

def test_reread_chain_requires_after_redteam(tmp_path):
    def valid(path,round_id):
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(rg.make_reread_receipt(rg.DEFAULT_SKILL,None,round_id)),encoding="utf-8")
        return path
    td=tmp_path/"t"; receipts=td/"receipts"; valid(receipts/"reread-r0.json","R0"); r=v6.reread_chain(td,["0"]); assert "REREAD_AFTER_REDTEAM_MISSING:R1" in r["errors"] and r["have"]==[0]
    valid(receipts/"reread-r1.json","R1"); assert v6.reread_chain(td,["0"])["ok"]

def test_post_review_edit_detected(tmp_path):
    td=tmp_path/"t"; td.mkdir(); md=td/"a.md"; md.write_text("v1",encoding="utf-8"); a=td/"audit.json"; a.write_text(json.dumps({"audited_manuscript":{"manuscript_sha256":hashlib.sha256(md.read_bytes()).hexdigest()}}),encoding="utf-8"); assert v6.post_review(td,a,md)["ok"]
    md.write_text("v2 changed",encoding="utf-8"); assert "POST_REVIEW_EDIT_UNVERIFIED" in v6.post_review(td,a,md)["errors"]

def test_managed_manuscript_empty_state(tmp_path):
    td=tmp_path/"t"; (td/"manuscript").mkdir(parents=True); (td/"research-state.json").write_text(json.dumps({"sources":[],"claims":[],"actions":[],"delivery":{"status":"draft"},"task":{"phase":"researching"}}),encoding="utf-8"); r=v6.managed_manuscript(td); assert "STATE_EMPTY:sources" in r["errors"] and "STATE_NOT_SETTLED" in r["errors"] and "PLAN_MISSING" in r["errors"]

def test_reviewer_coverage_single_continuation(tmp_path):
    td=tmp_path/"t"; td.mkdir(); base={"schema":"redteam-audit-v2","round":"R0","verdict":"revise_required","review_context":{"reviewer_id":"r","subagent_session_id":SID,"independent":True,"blind":True,"prior_audit_access":False,"reviewer_continuation_of":None}}
    (td/"red-team-audit-r0.json").write_text(json.dumps(base),encoding="utf-8")
    b=dict(base); b["round"]="R1"; b["verdict"]="pass"; b["review_context"]={"reviewer_id":"r","subagent_session_id":SID,"independent":False,"blind":False,"prior_audit_access":True,"reviewer_continuation_of":"R0"}
    (td/"red-team-audit-r1.json").write_text(json.dumps(b),encoding="utf-8"); r=v6.reviewer_coverage(td); assert "FINAL_PASS_NOT_INDEPENDENT" in r["errors"] and "SINGLE_REVIEWER_CONTINUATION_ONLY" in r["errors"]

def test_delivery_preflight_missing(tmp_path):
    td=tmp_path/"t"; td.mkdir(); r=v6.delivery_preflight(td,tmp_path/"missing.md"); assert any("DELIVERY_PREFLIGHT_MISSING:redteam_audits" in e for e in r["errors"]) and any("DELIVERY_PREFLIGHT_MISSING:closure" in e for e in r["errors"])
