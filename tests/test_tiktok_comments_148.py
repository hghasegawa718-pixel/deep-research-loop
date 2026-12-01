"""Offline regression checks for the 1.4.8 TikTok public comment adapter."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_tiktok_comments as tc  # noqa: E402


class TikTokCommentsTests(unittest.TestCase):
    def test_parse_video_accepts_numeric_id_and_public_url(self):
        self.assertEqual(tc.parse_video("7566511546436685087"), "7566511546436685087")
        self.assertEqual(
            tc.parse_video("https://www.tiktok.com/@user/video/7566511546436685087?x=1"),
            "7566511546436685087")

    def test_parse_video_rejects_non_public_or_credentials(self):
        for value in ["https://example.com/video/123", "https://u:p@tiktok.com/video/123",
                      "https://www.tiktok.com/@user"]:
            with self.assertRaises(ValueError):
                tc.parse_video(value)

    def test_classify_distinguishes_upstream_and_good_payload(self):
        self.assertEqual(tc.classify({"error": {"type": "timeout"}, "http_status": None}, None)["code"],
                         "UPSTREAM_ERROR")
        self.assertEqual(tc.classify({"error": None, "http_status": 200}, {"status_code": 8})["code"],
                         "UPSTREAM_ERROR")
        self.assertIsNone(tc.classify({"error": None, "http_status": 200}, {"status_code": 0}))

    def test_normalize_comment_keeps_public_fields_and_bound_preview(self):
        row = {"cid": "9", "text": "hello", "create_time": 1794000000, "digg_count": 4,
               "reply_comment_total": 1,
               "user": {"uniqueId": "user1", "nickname": "Name", "id": 12},
               "reply_comment": [{"cid": "10", "text": "reply"}]}
        out = tc.normalize_comment(row, "7566511546436685087")
        self.assertEqual(out["id"], "9")
        self.assertEqual(out["author"]["unique_id"], "user1")
        self.assertEqual(out["reply_preview"][0]["text"], "reply")
        self.assertEqual(out["video_id"], "7566511546436685087")

    def test_run_reads_pages_and_bounded_replies(self):
        listing = {"status_code": 0, "total": 1, "has_more": False, "cursor": 20,
                   "comments": [{"cid": "9", "text": "hello", "reply_comment_total": 1,
                                 "user": {"uniqueId": "u"}}]}
        replies = {"status_code": 0, "has_more": False, "cursor": 20,
                   "comments": [{"cid": "10", "text": "answer", "user": {"uniqueId": "v"}}]}
        def fake_fetch(url, *a, **kw):
            raw = json.dumps(replies if "/reply/" in url else listing).encode("utf-8")
            return {"http_status": 200, "raw": raw, "error": None, "url": url}
        with tempfile.TemporaryDirectory() as td:
            args = mock.Mock(url="https://www.tiktok.com/@u/video/7566511546436685087",
                             output_dir=td, proxy=None, timeout=25, pages=1, count=20,
                             total_limit=200, include_replies=True, max_reply_roots=5,
                             reply_count=20)
            with mock.patch.object(tc, "fetch", side_effect=fake_fetch):
                code = tc.run(args)
            self.assertEqual(code, 0)
            result = json.loads((Path(td) / "tiktok-comments-result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "ok")
            self.assertEqual(result["comments_returned"], 1)
            self.assertEqual(result["replies_returned"], 1)
            self.assertEqual(result["authentication"], "none")
            self.assertFalse(result["complete"])
            self.assertFalse(result["proxy_used"])


if __name__ == "__main__":
    unittest.main()
