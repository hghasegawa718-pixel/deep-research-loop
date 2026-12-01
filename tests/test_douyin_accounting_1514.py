"""Douyin total-hint accounting stays honest about roots and embedded replies."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from research_douyin_comments import comment_accounting


class DouyinAccountingTest(unittest.TestCase):
    def test_embedded_reply_accounts_for_total_hint(self):
        comments = [
            {"cid": "1", "embedded_replies": [], "reply_count": 0},
            {"cid": "2", "embedded_replies": [{"cid": "3", "text": "x"}], "reply_count": 1},
        ]
        result = comment_accounting(comments, {"total_hint": 3, "has_more": 0})
        self.assertTrue(result["total_hint_accounted"])
        self.assertEqual(result["returned_items"], 3)
        self.assertEqual(result["embedded_replies_returned"], 1)

    def test_missing_reply_does_not_count_as_covered(self):
        comments = [{"cid": "2", "embedded_replies": [], "reply_count": 1}]
        result = comment_accounting(comments, {"total_hint": 2, "has_more": 0})
        self.assertFalse(result["total_hint_accounted"])

    def test_has_more_never_counts_as_covered(self):
        comments = [{"cid": "1", "embedded_replies": [], "reply_count": 0}]
        result = comment_accounting(comments, {"total_hint": 1, "has_more": 1})
        self.assertFalse(result["total_hint_accounted"])


if __name__ == "__main__":
    unittest.main()
