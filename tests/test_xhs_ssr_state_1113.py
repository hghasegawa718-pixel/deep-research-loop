"""1.6.113: XHS/rednote inline SSR state adapter."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import research_xhs_ssr_state as m


def test_json_like_handles_js_literals():
    raw = '{"a":undefined,"b":new Set([]),"c":new Map(),"d":"x"}'
    out = json.loads(m.json_like(raw))
    assert out == {"a": None, "b": [], "c": {}, "d": "x"}


def test_decode_note_from_real_state():
    state = json.loads(Path(__file__).resolve().parent.parent.joinpath(
        "assets/live-receipts-1.6.112/xhs-ssr-state/initial-state.json").read_text(encoding="utf-8"))
    decoded = m.decode_note(state)
    assert decoded["note_count"] == 1
    note = decoded["notes"][0]
    assert note["note_id"] == "6a84ee4f000000002202f196"
    assert note["description"] and note["interact_info"]["commentCount"] == "147"
    assert note["comments"]["list_len"] == 0
    assert note["comments"]["has_more"] is True
    assert note["comments"]["complete"] is False


def test_login_shell_has_no_note_body():
    state = json.loads('{"note":{}}')
    assert m.decode_note(state)["note_count"] == 0
