import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import research_zocialcomment_comments as z


class ZocialChildHints168(unittest.TestCase):
    def test_child_count_hints_are_preserved(self):
        row = {"pk": "1", "text": "root", "child_comment_count": 7,
               "preview_child_comments": [{"pk": "2"}], "has_more_head_child_comments": True}
        out = z.normalize_comment(row, "https://www.instagram.com/p/x/", "instagram")
        self.assertEqual(out["reply_count"], 7)
        self.assertEqual(out["child_preview_count"], 1)
        self.assertTrue(out["has_more_child_preview"])


if __name__ == "__main__":
    unittest.main()
