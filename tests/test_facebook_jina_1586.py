"""Offline tests for the bounded public Facebook Jina reader adapter."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_facebook_jina_comments as fj  # noqa: E402

FIXTURE = """686 comments
Edward Charles Haas V

I've been watching too much I, Claudius.

* [16w](https://www.facebook.com/NASA/posts/1?comment_id=103&__cft__[0]=SECRET&__tn__=R)

2

Jacque Colbert

I can relate after just finishing Rome and Domina

* [16w](https://www.facebook.com/NASA/posts/1?comment_id=103&reply_comment_id=101&__cft__[0]=SECRET)
"""

class FacebookJinaTests(unittest.TestCase):
    def test_parse_root_and_reply(self):
        parsed = fj.parse(FIXTURE)
        self.assertEqual(parsed["comment_count_hint"], 686)
        self.assertEqual(len(parsed["nodes"]), 2)
        root, reply = parsed["nodes"]
        self.assertEqual(root["id"], "103")
        self.assertEqual(root["author"], "Edward Charles Haas V")
        self.assertIsNone(root["parent_id"])
        self.assertEqual(reply["id"], "101")
        self.assertEqual(reply["parent_id"], "103")
        self.assertEqual(reply["author"], "Jacque Colbert")

    def test_redaction_removes_signed_reader_parameters(self):
        redacted = fj.redact(FIXTURE)
        self.assertNotIn("SECRET", redacted)
        self.assertNotIn("__cft__", redacted)
        self.assertIn("I can relate", redacted)

    def test_login_wall_marker(self):
        parsed = fj.parse("Log into Facebook\n\nEmail or mobile number")
        self.assertTrue(parsed["login_wall"])

    def test_canonical_url_rejects_credentials(self):
        with self.assertRaises(ValueError):
            fj.canonical_url("https://u:p@www.facebook.com/NASA/posts/1")
        self.assertEqual(fj.canonical_url("https://m.facebook.com/NASA/posts/1"),
                         "https://m.facebook.com/NASA/posts/1")


if __name__ == "__main__":
    unittest.main()
