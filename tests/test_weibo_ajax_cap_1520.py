"""Offline check for the widened Weibo AJAX page cap."""
import subprocess, sys
from pathlib import Path
S=_paths.find_script(Path(__file__).resolve().parents[1] / "scripts", "research_weibo_comments.py")
def test_help_advertises_100_pages():
    out=subprocess.run([sys.executable,str(S),"--help"],capture_output=True,text=True).stdout
    assert "0-100" in out
