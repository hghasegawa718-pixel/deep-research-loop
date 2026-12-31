import hashlib, json
from pathlib import Path
from scripts.tools import research_gateway as g

def _sealed_task(root):
    (root/"deliverables").mkdir(parents=True)
    f=root/"deliverables/final.md"; f.write_text("final artifact",encoding="utf-8")
    sha=hashlib.sha256(f.read_bytes()).hexdigest()
    (root/"deliverables/lifecycle-manifest.json").write_text(json.dumps({"sealed_by":"research_lifecycle.seal","artifact_path":str(f.resolve()),"artifact_sha256":sha}),encoding="utf-8")
    return f

def test_submit_final_rejects_unsealed(tmp_path,monkeypatch):
    monkeypatch.setenv("DRL_GATEWAY_HOME",str(tmp_path/"gw"))
    t=tmp_path/"task"; t.mkdir(); report=tmp_path/"rpg-maker-horror-report.md"; report.write_text("x",encoding="utf-8")
    text=f"see [report]({report.as_posix()})"
    r=g.submit_final(str(t),text)
    assert r["accepted"] is False and r["ok"] is False
    assert any("UNSEALED_DELIVERY_LINK" in e for e in r["errors"])
    assert r["delivery_status"]=="unattested_draft"

def test_submit_final_accepts_sealed(tmp_path,monkeypatch):
    monkeypatch.setenv("DRL_GATEWAY_HOME",str(tmp_path/"gw"))
    t=tmp_path/"task"; f=_sealed_task(t)
    r=g.submit_final(str(t),f"see [final]({f.as_posix()})")
    assert r["accepted"] is True and r["ok"] is True
    assert r["delivery_status"]=="sealed"

def test_sanitize_final_removes_unsealed_keeps_sealed(tmp_path,monkeypatch):
    monkeypatch.setenv("DRL_GATEWAY_HOME",str(tmp_path/"gw"))
    t=tmp_path/"task"; t.mkdir(); sf=_sealed_task(t)
    bad=tmp_path/"other-report.md"; bad.write_text("bad",encoding="utf-8")
    text=f"bad [report]({bad.as_posix()}) good [final]({sf.as_posix()})"
    r=g.sanitize_final(str(t),text)
    assert str(bad) in r["removed_links"] or bad.as_posix() in r["removed_links"]
    assert "未封签链接已移除" in r["sanitized_text"]
    assert f"[final]({sf.as_posix()})" in r["sanitized_text"]
    assert r["enforcement_level"]=="advisory"

def test_output_guard_plan_priority_ladder(tmp_path,monkeypatch):
    monkeypatch.setenv("DRL_GATEWAY_HOME",str(tmp_path/"gw"))
    assert g.output_guard_plan()["selected_layer"]=="none"
    assert g.output_guard_plan(can_post_scan=True)["selected_layer"]=="P4_post_emission_scanner"
    assert g.output_guard_plan(can_ui_sanitize=True)["selected_layer"]=="P3_ui_renderer_or_endpoint_dlp"
    r=g.output_guard_plan(can_proxy_output=True); assert r["selected_layer"]=="P2_external_output_proxy" and r["final_channel_enforcement"]=="gateway-enforced"
    r=g.output_guard_plan(can_force_final_tool=True); assert r["selected_layer"]=="P1_gateway_submit_final" and r["final_channel_enforcement"]=="gateway-enforced"
    r=g.output_guard_plan(can_block_final=True); assert r["selected_layer"]=="P0_host_presend_hook" and r["final_channel_enforcement"]=="host-enforced"
    r=g.output_guard_plan(adapter="unlisted-host",hooks=["session_event","present"],can_block_present=True,can_post_scan=True)
    assert r["selected_layer"]=="P4_post_emission_scanner" and r["final_channel_enforcement"]=="advisory" and r["method_channel_enforcement"]=="host-enforced"
