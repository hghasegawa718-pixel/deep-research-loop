"""Offline check for the widened YouTube comment cap."""
import subprocess
import sys
import unittest
from pathlib import Path
P=_paths.find_script(Path(__file__).resolve().parents[1] / "scripts", "research_video_ytdlp.py")
class YouTubeCap(unittest.TestCase):
    def test_cap_raised(self):
        src=P.read_text(encoding="utf-8")
        self.assertIn("comment_limit <= 10000",src)
if __name__=="__main__": unittest.main()
