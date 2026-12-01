"""Offline tests for Tikwm public mirror reply reads."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_tiktok_comments as tc  # noqa: E402


class TikwmReplyTests(unittest.TestCase):
    def test_reply_payload_is_normalized_and_bounded(self):
        payload = {"code": 0, "data": {"comments": [
            {"id": "r1", "text": "reply", "digg_count": 2,
             "user": {"unique_id": "u", "nickname": "N"}},
            {"id": "r2", "text": "second", "user": {}},
        ]}}
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(tc, "fetch", return_value={
                "http_status": 200, "raw": json.dumps(payload).encode("utf-8"),
                "error": None, "url": "x"}), mock.patch.object(tc, "sha256", return_value="x"):
                rows, receipt = tc.read_mirror_replies(
                    Path(td), "vid", "cid", None, 20, 1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "r1")
        self.assertEqual(rows[0]["author"]["unique_id"], "u")
        self.assertEqual(receipt["pages"][0]["classification"], "replies_read")
        self.assertIn("video_id=vid&comment_id=cid", receipt["pages"][0]["url"])

    def test_failed_reply_keeps_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(tc, "fetch", return_value={
                "http_status": 403, "raw": b"blocked", "error": {"type": "http_error", "code": 403},
                "url": "x"}), mock.patch.object(tc, "sha256", return_value="x"):
                rows, receipt = tc.read_mirror_replies(
                    Path(td), "vid", "cid", None, 20, 5)
        self.assertEqual(rows, [])
        self.assertEqual(receipt["pages"][0]["classification"], "upstream_error")
        self.assertEqual(receipt["pages"][0]["http_status"], 403)


    def test_reply_pagination_uses_has_more_cursor(self):
        first = {"code": 0, "data": {"comments": [{"id": "r1", "text": "a", "user": {}}],
                                     "total": 2, "cursor": 1, "hasMore": True}}
        second = {"code": 0, "data": {"comments": [{"id": "r2", "text": "b", "user": {}}],
                                      "total": 2, "cursor": 2, "hasMore": False}}
        third = {"code": 0, "data": {"comments": [], "total": 2, "cursor": 2, "hasMore": False}}
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(tc, "fetch", side_effect=[
                {"http_status": 200, "raw": json.dumps(first).encode("utf-8"), "error": None, "url": "x"},
                {"http_status": 200, "raw": json.dumps(second).encode("utf-8"), "error": None, "url": "x"},
                {"http_status": 200, "raw": json.dumps(third).encode("utf-8"), "error": None, "url": "x"},
            ]), mock.patch.object(tc, "sha256", return_value="x"):
                rows, receipt = tc.read_mirror_replies(Path(td), "vid", "cid", None, 20, 1, 3)
        self.assertEqual([row["id"] for row in rows], ["r1", "r2"])
        self.assertEqual([page["cursor"] for page in receipt["pages"]], [0, 1, 2])
        self.assertEqual(receipt["total_hint"], 2)
        self.assertIsNone(receipt["error"])

    def test_reply_cursor_is_followed_when_has_more_is_false(self):
        # Live 2026-11-18: cursor 0 returned 9 replies with hasMore=false,
        # cursor 9 returned 13 more. hasMore alone must not end the queue.
        first = {"code": 0, "data": {"comments": [
            {"id": "r1", "text": "a", "user": {}}, {"id": "r2", "text": "b", "user": {}}],
            "total": 4, "cursor": 2, "hasMore": False}}
        second = {"code": 0, "data": {"comments": [
            {"id": "r3", "text": "c", "user": {}}, {"id": "r4", "text": "d", "user": {}}],
            "total": 4, "cursor": 2, "hasMore": False}}
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(tc, "fetch", side_effect=[
                {"http_status": 200, "raw": json.dumps(first).encode("utf-8"), "error": None, "url": "x"},
                {"http_status": 200, "raw": json.dumps(second).encode("utf-8"), "error": None, "url": "x"},
            ]), mock.patch.object(tc, "sha256", return_value="x"):
                rows, receipt = tc.read_mirror_replies(Path(td), "vid", "cid", None, 20, 2, 5)
        self.assertEqual([row["id"] for row in rows], ["r1", "r2", "r3", "r4"])
        self.assertEqual([page["cursor"] for page in receipt["pages"]], [0, 2])
        self.assertEqual(receipt["total_hint"], 4)
        self.assertEqual(receipt["stop_reason"], "CURSOR_EXHAUSTED")
        self.assertTrue(receipt["complete"])


if __name__ == "__main__":
    unittest.main()

