"""Offline tests for anonymous Facebook mobile reply adapter."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_facebook_mobile_replies as fb  # noqa: E402


class FacebookMobileReplyTests(unittest.TestCase):
    def test_normalize_url_uses_mobile_host_and_keeps_public_comment_id(self):
        url = fb.normalize_url("https://www.facebook.com/NASA/posts/1587860636042640",
                               "1032857456032245")
        self.assertTrue(url.startswith("https://m.facebook.com/NASA/posts/1587860636042640?"))
        self.assertIn("comment_id=1032857456032245", url)

    def test_normalize_url_rejects_non_facebook_and_credentials(self):
        with self.assertRaises(ValueError):
            fb.normalize_url("https://example.com/posts/1")
        with self.assertRaises(ValueError):
            fb.normalize_url("https://user:pass@www.facebook.com/NASA/posts/1")

    def test_root_ids_accept_repeated_and_comma_separated_values(self):
        class Args:
            comment_id = ["111, 222", "222", "333"]
        self.assertEqual(fb.root_ids(Args()), ["111", "222", "333"])

    def test_parse_block_splits_author_body_and_time(self):
        row = fb.parse_block("\ufeffEdward Charles Haas V\nI’ve been watching too much\n16周\n16")
        self.assertEqual(row["author"], "Edward Charles Haas V")
        self.assertEqual(row["body"], "I’ve been watching too much")
        self.assertEqual(row["time_hint"], "16周")

    def test_parse_block_stops_at_reply_marker(self):
        row = fb.parse_block("Derek Frazier\nNancy Grace?!?\n5\n查看 1 条回复\nOther Person\nreply body")
        self.assertEqual(row["author"], "Derek Frazier")
        self.assertNotIn("reply body", row["body"])


if __name__ == "__main__":
    unittest.main()
