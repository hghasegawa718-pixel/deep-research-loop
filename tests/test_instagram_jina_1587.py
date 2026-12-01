"""Offline tests for the Instagram Jina reader and three-way union."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_instagram_jina_comments as ij  # noqa: E402
import research_instagram_comment_union as iu  # noqa: E402

PAGE = """Title: Instagram on Instagram
Markdown Content:
[![Image](https://scontent.example/a.jpg?_nc_cat=1&sig=SECRET)]

[alice](https://www.instagram.com/alice/)[3m](https://www.instagram.com/p/ABCDE12345/c/18038320985890120/)

Thala vs king

Like

Reply

[bob](https://www.instagram.com/bob/)[5m](https://www.instagram.com/p/ABCDE12345/c/18078705008775390/)

Yoooo
"""

class InstagramJinaTests(unittest.TestCase):
    def test_parse_public_comment_ids_and_bodies(self):
        parsed = ij.parse(PAGE)
        self.assertEqual(parsed["shortcode"], "ABCDE12345")
        self.assertEqual([row["id"] for row in parsed["comments"]],
                         ["18038320985890120", "18078705008775390"])
        self.assertEqual(parsed["comments"][0]["author"], "alice")
        self.assertEqual(parsed["comments"][1]["text"], "Yoooo")

    def test_redaction_removes_signed_cdn_parameters(self):
        redacted = ij.redact(PAGE)
        self.assertNotIn("SECRET", redacted)
        self.assertNotIn("_nc_cat", redacted)
        self.assertIn("Thala vs king", redacted)

    def test_canonical_url_rejects_credentials(self):
        with self.assertRaises(ValueError):
            ij.canonical_url("https://u:p@www.instagram.com/p/ABCDE12345/")

    def test_union_includes_jina_only_comment(self):
        anon = {"shortcode": "ABCDE12345", "comments": [{"pk": "1", "text": "a"}], "stop_reason": "x"}
        ig = {"shortcode": "ABCDE12345", "comments": [{"id": "2", "text": "b"}],
              "replies": [], "comment_count_hint": 10, "stop_reason": "y"}
        jina = {"shortcode": "ABCDE12345", "comments": [
            {"id": "18038320985890120", "text": "jina"}, {"id": "1", "text": "a"}],
            "stop_reason": "reader_text_received"}
        result = iu.build_union(anon, ig, "a" * 64, "b" * 64, jina, "c" * 64)
        self.assertEqual(result["unique_nodes"], 3)
        self.assertEqual(result["jina_unique"], 2)
        self.assertEqual(result["jina_only"], 1)
        sources = [row["name"] for row in result["sources"]]
        self.assertEqual(sources[-1], "instagram_jina_reader")
        self.assertFalse(result["complete"])


if __name__ == "__main__":
    unittest.main()
