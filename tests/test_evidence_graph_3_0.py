import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = _paths.find_script(ROOT / "scripts", "research_evidence_graph.py")


def test_evidence_graph_generates_self_contained_html(tmp_path):
    state = {
        "version": 1,
        "task": {"question": "测试证据图谱", "as_of": "2026-11-25", "phase": "review"},
        "questions": [{"id": "Q001", "text": "核心问题", "critical": True, "status": "answered", "claim_ids": ["C001"]}],
        "sources": [
            {"id": "S001", "title": "原始财报", "url": "https://example.org/10k", "access": "opened",
             "content": "valid", "origin_family": "sec", "measurement_family": "gaap"}
        ],
        "claims": [
            {"id": "C001", "text": "营收增长 20%", "kind": "fact", "decision": "supported",
             "confidence_band": "high_80_95", "falsification_trigger": "若审计重述营收低于 10%",
             "evidence": [{"source_id": "S001", "relation": "supports", "reviewed": True, "locator": "p.4", "note": "20% YoY"}]}
        ],
        "actions": [],
    }
    state_p = tmp_path / "state.json"
    state_p.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    svg_p = tmp_path / "timeline.svg"
    svg_p.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="40"><rect width="50" height="20"/></svg>', encoding="utf-8")
    out_p = tmp_path / "evidence-graph.html"

    proc = subprocess.run([sys.executable, str(SCRIPT), "--state", str(state_p), "--svg", str(svg_p), "--out", str(out_p)],
                          capture_output=True, text=True, encoding="utf-8", check=True)
    res = json.loads(proc.stdout.strip())
    assert res["ok"] is True
    assert res["claims"] == 1 and res["sources"] == 1 and res["embedded_svgs"] == 1
    html_text = out_p.read_text(encoding="utf-8")
    assert "测试证据图谱" in html_text
    assert "high_80_95" in html_text
    assert "<svg" in html_text
    # Ensure script-closing tags inside JSON are safely escaped
    assert "</script>" in html_text
