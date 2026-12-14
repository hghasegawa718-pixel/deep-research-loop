"""Offline checks for bounded Weibo AJAX reply expansion (1.5.43)."""
import subprocess, sys, unittest
from pathlib import Path
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import research_weibo_comments as W


class WeiboAjaxReplyTests(unittest.TestCase):
    def test_help_advertises_ajax_reply_roots(self):
        out = subprocess.run([sys.executable, str(_paths.find_script(SCRIPTS, "research_weibo_comments.py")), "--help"],
                             capture_output=True, text=True).stdout
        self.assertIn("--ajax-reply-roots", out)
        self.assertIn("--ajax-reply-pages", out)

    def test_ajax_reply_rows_dedupes_and_bounds(self):
        payload = {"data": [
            {"idstr": "1", "text": "first"},
            {"idstr": "2", "text": "second"},
            {"idstr": "3", "text": "third"},
        ], "total_number": 70}
        seen = {"2"}
        rows = W.ajax_reply_rows(payload, "post", seen, 2)
        self.assertEqual([row["id"] for row in rows], ["1", "3"])
        self.assertEqual(seen, {"1", "2", "3"})
        self.assertEqual(W.ajax_reply_rows({"data": "not-a-list"}, "post", set(), 5), [])


    def test_reply_cursor_uses_last_id_not_response_max_id(self):
        batch = [{"id": 11}, {"idstr": "22"}, {"id": 33, "text": "last"}]
        self.assertEqual(str(W.ajax_reply_cursor(batch, 0)), "33")
        self.assertIsNone(W.ajax_reply_cursor(batch, 33))
        self.assertIsNone(W.ajax_reply_cursor([], 0))
        self.assertIsNone(W.ajax_reply_cursor("not-a-list", 0))
