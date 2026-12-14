"""Offline checks for widened 1.5.21 adapter caps."""
import subprocess
import sys
import unittest
from pathlib import Path

P = Path(__file__).resolve().parents[1] / "scripts"


class CapTests(unittest.TestCase):
    def test_weibo_caps(self):
        src = (_paths.find_script(P, "research_weibo_comments.py")).read_text(encoding="utf-8")
        self.assertIn("args.ajax_pages <= 1000", src)
        self.assertIn("args.reply_limit <= 100", src)
        self.assertIn("args.max_child_roots <= 200", src)

    def test_bilibili_child_cap(self):
        src = (_paths.find_script(P, "research_bilibili_union_tree.py")).read_text(encoding="utf-8")
        self.assertIn("args.child_pages <= 50", src)


if __name__ == "__main__":
    unittest.main()
