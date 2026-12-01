"""Offline tests for the ephemeral Douyin same-origin comment adapter."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_douyin_browser_api as db  # noqa: E402


class FakeProc:
    stdout = ""
    stderr = ""


def bridge(rows):
    value = json.dumps({"pages": [{"page": 1, "cursor": 0, "status_code": 0,
                                   "has_more": 0, "total_hint": 2, "comments": rows}],
                        "title": "title", "url": "https://www.douyin.com/video/1"})
    return {"results": [{"label": "comments", "value": value}]}


class DouyinBrowserApiTests(unittest.TestCase):
    def test_reads_comments_without_credentials(self):
        rows = [{"id": "a", "text": "hello", "reply_count": 2,
                 "embedded_replies": [{"id": "r", "text": "reply"}]},
                {"id": "b", "text": "world", "embedded_replies": []}]
        proc = FakeProc()
        proc.stdout = json.dumps(bridge(rows))
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(db.subprocess, "run", return_value=proc) as run:
                code = db.main(["--url", "https://www.douyin.com/video/1",
                                "--output-dir", td])
            result = json.loads((Path(td) / "douyin-browser-api-result.json").read_text("utf-8"))
            task = json.loads(run.call_args.kwargs["input"])
        self.assertEqual(code, 0)
        self.assertEqual(result["comments_returned"], 2)
        self.assertEqual(result["replies_returned"], 1)
        self.assertEqual(result["total_hint"], 2)
        self.assertFalse(result["complete"])
        self.assertTrue(result["cookies_read"] is False)
        self.assertFalse(task["persist"])
        self.assertEqual(task["url"], "https://www.douyin.com/video/1")

    def test_rejects_non_public_url(self):
        with self.assertRaises(ValueError):
            db.video_id("https://example.com/video/1")

    def test_missing_bridge_is_failed_not_empty_success(self):
        proc = FakeProc()
        proc.stdout = ""
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(db.subprocess, "run", return_value=proc):
                code = db.main(["--url", "1", "--output-dir", td])
            result = json.loads((Path(td) / "douyin-browser-api-result.json").read_text("utf-8"))
        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "failed")


if __name__ == "__main__":
    unittest.main()
