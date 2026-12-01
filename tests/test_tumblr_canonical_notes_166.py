import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
import research_tumblr_canonical_notes as cn  # noqa: E402
import research_tumblr_post as post  # noqa: E402


STATE = json.dumps({
    "PeeprRoute": {"initialTimeline": {"objects": [{
        "idString": "111", "blogName": "reblogger",
        "postUrl": "https://www.tumblr.com/reblogger/111",
        "canonicalUrl": "https://www.tumblr.com/original/222/slug",
        "noteCount": 20, "replyCount": 2, "content": [],
    }]}}
})
HTML = '<script type="application/json" id="___INITIAL_STATE___">' + STATE + "</script>"
RAW_NOTES = {"modes": [
    {"mode": "replies", "notes": [{"type": "reply", "replyText": "hi", "blogName": "a"}],
     "page_receipts": [{"page": 1, "rows": 1}], "counts": {"totalReplies": 2}, "pages_read": 1},
    {"mode": "conversation", "notes": [{"type": "reply", "replyText": "yo", "blogName": "b"}],
     "page_receipts": [{"page": 1, "rows": 1}], "counts": {"totalReplies": 2}, "pages_read": 1},
]}


class TumblrCanonicalNotes166(unittest.TestCase):
    def test_resolve_prefers_canonical_post(self):
        response = {"http_status": 200, "raw": HTML.encode("utf-8"),
                    "content_type": "text/html", "final_url": "https://www.tumblr.com/reblogger/111",
                    "error": None, "truncated": False, "url": "https://www.tumblr.com/reblogger/111"}
        with mock.patch.object(post, "fetch_page", return_value=response):
            value = cn.resolve("https://www.tumblr.com/reblogger/111", None, 20, None)
        self.assertEqual(value["status"], "ok")
        self.assertEqual(value["canonical"]["blog"], "original")
        self.assertEqual(value["canonical"]["post_id"], "222")
        self.assertEqual(value["route"], "https://www.tumblr.com/original/222")
        self.assertEqual(value["post"]["metrics"]["replies"], 2)

    def test_run_writes_receipt_and_keeps_bounded_sample(self):
        response = {"http_status": 200, "raw": HTML.encode("utf-8"),
                    "content_type": "text/html", "final_url": "https://www.tumblr.com/reblogger/111",
                    "error": None, "truncated": False, "url": "https://www.tumblr.com/reblogger/111"}
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "result"
            with mock.patch.object(post, "fetch_page", return_value=response), \
                 mock.patch.object(cn.notes, "run_browser", return_value=RAW_NOTES):
                result = cn.run(cn.argparse.Namespace(
                    url="https://www.tumblr.com/reblogger/111", blog=None,
                    output_dir=str(out), modes=["replies", "conversation"],
                    pages=3, proxy=None, timeout=20))
            receipt = json.loads((out / "tumblr-canonical-notes-result.json").read_text("utf-8"))
            self.assertEqual(result["status"], "ok")
            self.assertTrue(result["canonical_changed_route"])
            self.assertEqual(result["canonical_blog"], "original")
            self.assertEqual(result["notes_returned"], 2)
            self.assertEqual(result["replies_returned"], 2)
            self.assertFalse(result["complete"])
            self.assertFalse(result["cookies_read"])
            self.assertEqual(receipt["ssr_metrics"]["replies"], 2)
            self.assertTrue((out / "tumblr-canonical-ssr.html").is_file())
            self.assertTrue((out / "tumblr-canonical-notes-raw.json").is_file())

    def test_existing_output_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            (out / "tumblr-canonical-notes-result.json").write_text("{}", encoding="utf-8")
            value = cn.run(cn.argparse.Namespace(
                url="https://www.tumblr.com/reblogger/111", blog=None,
                output_dir=str(out), modes=["replies"], pages=1,
                proxy=None, timeout=20))
            self.assertEqual(value["error"], "output_directory_already_consumed")


if __name__ == "__main__":
    unittest.main()
