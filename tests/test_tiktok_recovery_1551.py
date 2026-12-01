"""Offline regression for transient mirror recovery and coverage accounting."""
import argparse
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_tiktok_comments as tc  # noqa: E402


def response(payload, status=200, error=None):
    return {"http_status": status, "raw": json.dumps(payload).encode("utf-8"),
            "error": error, "url": "x"}


def mirror_payload(rows, cursor, more, total=100):
    return {"code": 0, "msg": "success", "data": {"comments": rows, "cursor": cursor,
            "hasMore": more, "total": total}}


class TikTokRecoveryTests(unittest.TestCase):
    def test_transient_transport_error_retries_same_cursor(self):
        seq = [
            {"http_status": None, "raw": b"", "error": {"type": "URLError"}},
            response(mirror_payload([{"id": "1", "text": "a"}], 30, False)),
        ]
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(tc, "fetch", side_effect=seq), \
                 mock.patch("research_tiktok_comments.time.sleep") as sleep:
                rows, receipt, error = tc.read_mirror(Path(td), "123", None, 20, 30, 100,
                                                      pages=2, max_transient_errors=2,
                                                      pause_seconds=1)
        self.assertIsNone(error)
        self.assertEqual([r["id"] for r in rows], ["1"])
        self.assertEqual([p["cursor"] for p in receipt["pages"]], [0, 0])
        self.assertTrue(receipt["pages"][0]["transient"])
        self.assertTrue(receipt["total_transient_errors"] >= 1)
        sleep.assert_called_once_with(1)

    def test_persistent_transient_error_is_recorded_not_reported_as_end(self):
        seq = [{"http_status": None, "raw": b"", "error": {"type": "URLError"}}] * 3
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(tc, "fetch", side_effect=seq), \
                 mock.patch("research_tiktok_comments.time.sleep"):
                rows, receipt, error = tc.read_mirror(Path(td), "123", None, 20, 30, 100,
                                                      pages=5, max_transient_errors=1,
                                                      pause_seconds=0)
        self.assertEqual(rows, [])
        self.assertEqual(error["code"], "MIRROR_TRANSIENT_LIMIT")
        self.assertEqual(receipt["interrupted"]["code"], "MIRROR_TRANSIENT_LIMIT")
        self.assertLess(len(receipt["pages"]), 5)

    def test_reply_thread_completeness_uses_total_and_has_more(self):
        pages = [
            response({"code": 0, "data": {"comments": [{"id": "r1", "text": "a"}],
                                          "cursor": 1, "hasMore": True, "total": 2}}),
            response({"code": 0, "data": {"comments": [{"id": "r2", "text": "b"}],
                                          "cursor": 2, "hasMore": False, "total": 2}}),
            response({"code": 0, "data": {"comments": [], "cursor": 2,
                                          "hasMore": False, "total": 2}}),
        ]
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(tc, "fetch", side_effect=pages):
                rows, receipt = tc.read_mirror_replies(Path(td), "v", "c", None, 20, 1, 3)
        self.assertEqual([r["id"] for r in rows], ["r1", "r2"])
        self.assertTrue(receipt["complete"])
        self.assertEqual(receipt["total_hint"], 2)

    def test_mirror_first_reports_coverage_and_skips_native_api(self):
        args = argparse.Namespace(
            url="https://www.tiktok.com/@u/video/123", output_dir="unused", proxy=None,
            timeout=20, pages=2, count=30, total_limit=1000, include_replies=True,
            max_reply_roots=2, reply_count=30, reply_pages=2, mirror_first=True,
            max_transient_errors=1, pause_seconds=0, reply_transient_errors=1)
        mirror_rows = [{"id": "1", "text": "a", "reply_total": 2}]
        mirror_receipt = {"pages": [1], "total_hint": 1, "interrupted": None}
        reply_receipt = {"complete": True, "total_hint": 2, "pages": []}
        with tempfile.TemporaryDirectory() as td:
            args.output_dir = td
            with mock.patch.object(tc, "read_mirror_metadata", return_value={}), \
                 mock.patch.object(tc, "read_mirror", return_value=(mirror_rows, mirror_receipt, None)), \
                 mock.patch.object(tc, "read_mirror_replies", return_value=(
                     [{"id": "r1", "text": "reply"}], reply_receipt)), \
                 mock.patch.object(tc, "fetch", side_effect=AssertionError("native api must not be used")) as native:
                tc.run(args)
            result = json.loads((Path(td) / "tiktok-comments-result.json").read_text("utf-8"))
        self.assertEqual(result["route"], "tikwm_public_mirror")
        self.assertTrue(result["coverage"]["roots_meet_platform_hint"])
        self.assertTrue(result["coverage"]["reply_threads_complete"])
        self.assertEqual(result["coverage"]["replies_returned"], 1)
        self.assertFalse(result["complete"])
        native.assert_not_called()


if __name__ == "__main__":
    unittest.main()


