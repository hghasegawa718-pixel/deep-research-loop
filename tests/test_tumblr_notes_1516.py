import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
import research_tumblr_notes as notes


class TumblrAnonymousNotes1516(unittest.TestCase):
    def test_parse_blog_post_url(self):
        self.assertEqual(notes.parse_post("https://www.tumblr.com/staff/123456789012345678"),
                         ("staff", "123456789012345678"))
        self.assertEqual(notes.parse_post("https://staff.tumblr.com/post/123456789012345678"),
                         ("staff", "123456789012345678"))

    def test_parse_bare_post_id_requires_blog(self):
        with self.assertRaises(ValueError):
            notes.parse_post("123456789012345678")

    def test_normalize_dedupes_and_compares_hint(self):
        payload = {"modes": [{
            "mode": "replies", "pages_read": 2,
            "counts": {"totalNotes": 10, "totalReplies": 2},
            "notes": [
                {"type": "reply", "blogName": "a", "replyText": "hello"},
                {"type": "reply", "blogName": "b", "replyText": "world"},
                {"type": "reply", "blogName": "a", "replyText": "hello"},
            ],
            "page_receipts": [{"page": 1, "rows": 3, "next": "/v2/..."}],
        }]}
        result = notes.normalize(payload)
        self.assertEqual(result["notes_returned"], 2)
        self.assertEqual(result["replies_returned"], 2)
        self.assertTrue(result["reply_sample_matches_hint"])

    def test_evaluate_js_reads_both_sort_directions(self):
        js = notes.evaluate_js("staff", "123456789012345678", ["replies"], 5)
        self.assertIn('"desc", "asc"', js)
        self.assertIn("sort=${sort}", js)
        self.assertIn("out.push({ mode, sort,", js)

    def test_run_writes_bounded_receipt_without_user_state(self):
        payload = {"modes": [{"mode": "replies", "pages_read": 1,
                              "counts": {"totalReplies": 1},
                              "notes": [{"type": "reply", "replyText": "x"}],
                              "page_receipts": []}]}
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "result"
            with mock.patch.object(notes, "run_browser", return_value=payload):
                result = notes.run(notes.argparse.Namespace(
                    post="https://www.tumblr.com/staff/123456789012345678",
                    output_dir=str(out), modes=["replies"], pages=2, timeout=30))
            marker = json.loads((out / "tumblr-notes-result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "ok")
            self.assertFalse(marker["complete"])
            self.assertFalse(marker["cookies_read"])
            self.assertTrue((out / "tumblr-notes-raw.json").is_file())


if __name__ == "__main__":
    unittest.main()
