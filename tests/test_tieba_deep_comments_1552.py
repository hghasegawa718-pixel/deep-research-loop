"""Offline guard for the deep Tieba sub-comment default."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))


class TiebaDeepCommentTests(unittest.TestCase):
    def test_default_subcomment_window_is_200(self):
        src = (_paths.find_script(Path(__file__).resolve().parents[1] / "scripts",
                         "research_tieba_aiotieba.py")).read_text(encoding="utf-8")
        self.assertIn('"--comment-limit", type=int, default=200', src)
        self.assertIn('"--pages", type=int, default=10', src)
        self.assertIn('"--limit", type=int, default=30', src)


if __name__ == "__main__":
    unittest.main()
