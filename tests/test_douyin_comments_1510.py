"""Offline tests for Douyin anonymous comment adapter."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_douyin_comments as dc  # noqa: E402


class DouyinCommentsTests(unittest.TestCase):
    def test_video_id_accepts_url_and_bare_id(self):
        self.assertEqual(dc.video_id("https://www.douyin.com/video/123456789"), "123456789")
        self.assertEqual(dc.video_id(" 987654321 "), "987654321")
        with self.assertRaises(ValueError):
            dc.video_id("https://example.com/x")

    def test_merge_prefers_legacy_text_and_keeps_web_metadata(self):
        web = {
            "comments": [
                {"cid": "1", "text": "garbled", "create_time": 10, "digg_count": 2,
                 "reply_comment_total": 1, "user": {"uid": "u1", "nickname": "A"}},
                {"cid": "2", "text": "only web", "create_time": 20, "user": {"uid": "u2"}},
            ],
            "total": 6, "has_more": 0, "cursor": 20, "folded_comment_count": 0,
        }
        legacy = {"comments": [{"cid": "1", "text": "正确中文", "createTime": 11,
                                "digg_count": 3, "reply_comment_total": 1,
                                "user": {"uid": "u1", "nickname": "甲"}}],
                  "status_code": {"StatusCode": 0}}
        merged, meta = dc.merge_comments(web, legacy)
        self.assertEqual(len(merged), 2)
        self.assertEqual(merged[0]["text"], "正确中文")
        self.assertEqual(merged[0]["text_source"], "legacy_v2")
        self.assertEqual(merged[0]["author"]["nickname"], "甲")
        self.assertEqual(merged[0]["digg_count"], 3)
        self.assertEqual(merged[1]["text_source"], "web_api_unverified")
        self.assertEqual(meta["total_hint"], 6)
        self.assertEqual(meta["cursor"], 20)

    def test_embedded_web_replies_are_extracted_without_probe(self):
        web = {"comments": [
            {"cid": "10", "text": "root", "reply_comment_total": 1,
             "reply_comment": [{"cid": "11", "text": "孩子回复", "create_time": 5,
                                "user": {"nickname": "乙"}, "digg_count": 1}]},
            {"cid": "20", "text": "no replies", "reply_comment": None},
        ], "total": 2}
        merged, _ = dc.merge_comments(web, {})
        self.assertEqual(len(merged[0]["embedded_replies"]), 1)
        self.assertEqual(merged[0]["embedded_replies"][0]["text"], "孩子回复")
        self.assertEqual(merged[0]["embedded_replies"][0]["author"]["nickname"], "乙")
        self.assertEqual(merged[1]["embedded_replies"], [])

    def test_cli_reports_embedded_reply_source(self):
        web_payload = {"main": {"status": 200, "len": 100, "text": json.dumps({
            "status_code": 0, "comments": [{"cid": "1", "text": "x", "create_time": 1,
                "reply_comment_total": 1,
                "reply_comment": [{"cid": "2", "text": "reply", "user": {"nickname": "B"}}]}],
            "total": 2, "has_more": 0, "cursor": 20})},
            "page": {"url": "https://www.douyin.com/video/1", "login_overlay": True}}
        stdout = json.dumps({"results": [{"label": "comments", "value": json.dumps(web_payload)}]})
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(dc, "_browser_runtime", return_value=("node", Path(td), Path("chrome.exe"))), \
                 mock.patch.object(dc.subprocess, "run", return_value=mock.Mock(stdout=stdout, stderr="")), \
                 mock.patch.object(dc, "legacy_comments", return_value={"comments": [], "status_code": {}}):
                code = dc.main(["--url", "https://www.douyin.com/video/1", "--output-dir", td])
            result = json.loads((Path(td) / "douyin-comments-result.json").read_text(encoding="utf-8"))
        self.assertEqual(code, 0)
        self.assertEqual(result["replies"]["status"], "embedded_web_api")
        self.assertEqual(result["replies"]["embedded_rows_returned"], 1)
        self.assertEqual(result["comments"][0]["embedded_replies"][0]["text"], "reply")
        self.assertFalse(result["pagination"]["complete"])

    def test_parse_web_handles_malformed_response(self):
        parsed = dc._parse_web({"status": 200, "len": 10, "text": "not json"})
        self.assertEqual(parsed["status"], 200)
        self.assertEqual(parsed["comments"], [])

    def test_cli_writes_bounded_result_and_reports_reply_timeout(self):
        web_payload = {"main": {"status": 200, "len": 100, "text": json.dumps({
            "status_code": 0, "comments": [{"cid": "1", "text": "x", "create_time": 1,
                                            "reply_comment_total": 1, "user": {}}],
            "total": 4, "has_more": 0, "cursor": 20})},
            "reply": {"timeout": True},
            "page": {"url": "https://www.douyin.com/video/1", "login_overlay": True}}
        stdout = json.dumps({"results": [{"label": "comments", "value": json.dumps(web_payload)}]})
        legacy = {"status": 200, "bytes": 10, "sha256": "x", "status_code": {"StatusCode": 0},
                  "comments": [{"cid": "1", "text": "正文", "createTime": 1, "user": {}}]}
        reply_stdout = json.dumps({"results": [{"label": "reply",
            "value": json.dumps({"reply": {"timeout": True}})}]})
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(dc, "_browser_runtime", return_value=("node", Path(td), Path("chrome.exe"))), \
                 mock.patch.object(dc.subprocess, "run", side_effect=[
                     mock.Mock(stdout=stdout, stderr=""),
                     mock.Mock(stdout=reply_stdout, stderr=""),
                 ]), \
                 mock.patch.object(dc, "legacy_comments", return_value=legacy):
                code = dc.main(["--url", "https://www.douyin.com/video/1",
                                "--output-dir", td, "--probe-replies"])
            result = json.loads((Path(td) / "douyin-comments-result.json").read_text(encoding="utf-8"))
            self.assertEqual(code, 0)
            self.assertEqual(result["status"], "ok")
            self.assertEqual(result["comments"][0]["text"], "正文")
            self.assertTrue(result["page_login_overlay"])
            self.assertFalse(result["cookies_read"])
            self.assertFalse(result["pagination"]["complete"])
            self.assertIn("timeout", result["replies"]["status"])


if __name__ == "__main__":
    unittest.main()
