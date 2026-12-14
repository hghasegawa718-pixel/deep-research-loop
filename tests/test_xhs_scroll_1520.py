"""Offline checks for the XHS scroll probe adapter."""
import subprocess, sys
from pathlib import Path
S=_paths.find_script(Path(__file__).resolve().parents[1] / "scripts", "research_xhs_browser.py")
def test_scroll_options_present():
    out=subprocess.run([sys.executable,str(S),"--help"],capture_output=True,text=True).stdout
    assert "--scroll-steps" in out and "--scroll-ms" in out
    src=S.read_text(encoding="utf-8")
    assert "scroll_trace" in src and "note-scroller" not in src
