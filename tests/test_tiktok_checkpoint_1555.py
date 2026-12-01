"""Offline tests for TikTok mirror checkpoint resume and bounded cursor skip."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_tiktok_comments as tc  # noqa: E402


def ok(rows, cursor, more=True, total=100):
    return {"http_status": 200, "raw": json.dumps({"code": 0, "data": {
        "comments": rows, "cursor": cursor, "hasMore": more, "total": total}}).encode("utf-8"),
        "error": None, "url": "x"}


def transient():
    return {"http_status": None, "raw": b"", "error": {"type": "URLError"}, "url": "x"}


def cursor_of(url):
    return int(parse_qs(urlsplit(url).query).get("cursor", ["0"])[0])


class TikTokCheckpointTests(unittest.TestCase):
    def test_bounded_cursor_skip_after_persistent_transient(self):
        def fake(url, *a, **kw):
            return transient() if cursor_of(url) == 0 else ok([{"id": "9", "text": "b"}], 60, False)
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(tc, "fetch", side_effect=fake), \
                 mock.patch("research_tiktok_comments.time.sleep"):
                rows, receipt, error = tc.read_mirror(Path(td), "123", None, 20, 30, 100,
                                                      pages=3, max_transient_errors=1,
                                                      pause_seconds=0, max_cursor_skips=1)
        self.assertIsNone(error)
        self.assertEqual([r["id"] for r in rows], ["9"])
        self.assertEqual(receipt["skipped_cursors"], [{"from": 0, "to": 30, "after_errors": 2}])
        self.assertEqual([p["cursor"] for p in receipt["pages"]], [0, 0, 30])

    def test_mirror_rate_limit_is_retried_with_throttle(self):
        rate = {"http_status": 200, "raw": json.dumps({"code": -1,
                "msg": "Free Api Limit: 1 request/second."}).encode("utf-8"),
                "error": None, "url": "x"}
        good = ok([{"id": "7", "text": "c"}], 30, False)
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(tc, "fetch", side_effect=[rate, good]), \
                 mock.patch("research_tiktok_comments.time.sleep") as sleep:
                rows, receipt, error = tc.read_mirror(Path(td), "123", None, 20, 30, 100,
                                                      pages=2, max_transient_errors=1,
                                                      pause_seconds=0)
        self.assertIsNone(error)
        self.assertEqual([r["id"] for r in rows], ["7"])
        self.assertEqual([p["cursor"] for p in receipt["pages"]], [0, 0])
        self.assertTrue(receipt["pages"][0]["transient"])
        sleep.assert_called_once_with(1.2)

    def test_checkpoint_resume_restores_rows_and_cursor(self):
        page1 = ok([{"id": "1", "text": "a"}], 30, True, 100)
        page2 = ok([{"id": "2", "text": "b"}], 60, False, 100)
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            with mock.patch.object(tc, "fetch", side_effect=[page1]):
                tc.read_mirror(out, "123", None, 20, 30, 100, pages=1, checkpoint=True)
            cp = json.loads((out / "tikwm-checkpoint.json").read_text("utf-8"))
            self.assertEqual(cp["cursor"], 30)
            self.assertEqual(cp["next_page"], 2)
            with mock.patch.object(tc, "fetch", side_effect=[page2]) as fetch:
                rows, receipt, error = tc.read_mirror(out, "123", None, 20, 30, 100,
                                                      pages=2, checkpoint=True)
            self.assertIsNone(error)
            self.assertEqual([r["id"] for r in rows], ["1", "2"])
            self.assertEqual(cursor_of(fetch.call_args.args[0]), 30)
            self.assertTrue(receipt["checkpoint_written"])

    def test_checkpoint_rejects_wrong_video_identity(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            (out / "tikwm-checkpoint.json").write_text(json.dumps({
                "schema": "tikwm-checkpoint-v1", "video_id": "other", "cursor": 30,
                "next_page": 2, "rows": [{"id": "x"}]}), encoding="utf-8")
            page = ok([{"id": "1"}], 60, False)
            with mock.patch.object(tc, "fetch", side_effect=[page]) as fetch:
                rows, receipt, error = tc.read_mirror(out, "123", None, 20, 30, 100,
                                                      pages=1, checkpoint=True)
            self.assertEqual([r["id"] for r in rows], ["1"])
            self.assertEqual(cursor_of(fetch.call_args.args[0]), 0)


if __name__ == "__main__":
    unittest.main()



