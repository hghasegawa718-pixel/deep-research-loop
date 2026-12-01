"""Offline tests for credential-free Tumblr v1 post reads."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_tumblr_readv1 as tr  # noqa: E402


PAYLOAD = 'var tumblr_api_read = ' + json.dumps({
    "tumblelog": {"name": "publicblog", "title": "Public"},
    "posts": [{
        "id": "123456", "tumblelog": {"name": "publicblog"},
        "type": "regular", "unix-timestamp": "1700000000",
        "date": "Tue, 14 Nov 2023 22:13:20", "regular-title": "Title",
        "regular-body": "<p>body</p>", "slug": "title",
        "url-with-slug": "https://publicblog.tumblr.com/post/123456/title",
        "tags": ["one"], "note-count": 7, "format": "html",
    }],
}) + ';'


class TumblrReadV1Tests(unittest.TestCase):
    def test_select_url_canonical_and_blog_pair(self):
        endpoint, post_id = tr.select_url(
            "https://publicblog.tumblr.com/post/123456/title", None, None)
        self.assertEqual(post_id, "123456")
        self.assertIn("publicblog.tumblr.com/api/read/json", endpoint)
        self.assertIn("id=123456", endpoint)
        endpoint2, post_id2 = tr.select_url("", "publicblog", "123456")
        self.assertEqual(endpoint2, endpoint)
        self.assertEqual(post_id2, post_id)

    def test_parse_normalize_and_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            with mock.patch.object(tr, "fetch", return_value=(200, PAYLOAD)):
                code = tr.main(["--url", "https://publicblog.tumblr.com/post/123456/title",
                                "--output-dir", td])
            result = json.loads((root / "tumblr-readv1-result.json").read_text(encoding="utf-8"))
            raw = (root / "v1-raw.js").read_text(encoding="utf-8")
        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["post"]["blog"], "publicblog")
        self.assertEqual(result["post"]["body_html"], "<p>body</p>")
        self.assertEqual(result["post"]["note_count_hint"], 7)
        self.assertFalse(result["pagination"]["complete"])
        self.assertFalse(result["cookies_read"])
        self.assertEqual(raw, PAYLOAD)

    def test_bad_payload_keeps_failed_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(tr, "fetch", return_value=(200, "not jsonp")):
                code = tr.main(["--blog", "publicblog", "--post-id", "123456",
                                "--output-dir", td])
            result = json.loads((Path(td) / "tumblr-readv1-result.json").read_text(encoding="utf-8"))
        self.assertEqual(code, 2)
        self.assertEqual(result["error"], "v1_payload_prefix_missing")


if __name__ == "__main__":
    unittest.main()
