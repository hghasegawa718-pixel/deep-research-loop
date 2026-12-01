"""Offline regression for deep anonymous TikTok mirror paging and reply targeting."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_tiktok_comments as tc  # noqa: E402


def mirror_payload(rows, cursor, more):
    return {"code": 0, "msg": "success", "data": {"comments": rows,
            "cursor": cursor, "hasMore": more, "total": 1000}}


def row(identifier, replies):
    return {"id": identifier, "text": "c" + identifier, "reply_comment_total": replies,
            "reply_total": replies}


class TikTokDepthTests(unittest.TestCase):
    def test_read_mirror_uses_requested_page_count(self):
        pages = iter([
            mirror_payload([{"id": "1", "text": "a"}], 50, True),
            mirror_payload([{"id": "2", "text": "b"}], 100, True),
            mirror_payload([{"id": "3", "text": "c"}], 150, False),
        ])
        with tempfile.TemporaryDirectory() as td:
            def fake_fetch(url, *a, **kw):
                return {"http_status": 200, "raw": json.dumps(next(pages)).encode(),
                        "error": None, "url": url}
            with mock.patch.object(tc, "fetch", side_effect=fake_fetch):
                rows, receipt, error = tc.read_mirror(Path(td), "123", None, 20,
                                                      50, 1000, pages=3)
        self.assertIsNone(error)
        self.assertEqual([r["text"] for r in rows], ["a", "b", "c"])
        self.assertEqual(len(receipt["pages"]), 3)

    def test_read_mirror_deduplicates_overlapping_cursors(self):
        pages = iter([
            mirror_payload([{"id": "1", "text": "a"}, {"id": "2", "text": "b"}], 50, True),
            mirror_payload([{"id": "2", "text": "b"}, {"id": "3", "text": "c"}], 100, False),
        ])
        with tempfile.TemporaryDirectory() as td:
            def fake_fetch(url, *a, **kw):
                return {"http_status": 200, "raw": json.dumps(next(pages)).encode(),
                        "error": None, "url": url}
            with mock.patch.object(tc, "fetch", side_effect=fake_fetch):
                rows, receipt, error = tc.read_mirror(Path(td), "123", None, 20,
                                                      50, 1000, pages=2)
        self.assertIsNone(error)
        self.assertEqual([row["text"] for row in rows], ["a", "b", "c"])
        self.assertEqual(receipt["duplicate_rows_skipped"], 1)

    def test_intermittent_has_more_false_does_not_end_bounded_paging(self):
        pages = iter([
            mirror_payload([{"id": "1", "text": "a"}], 50, False),
            mirror_payload([{"id": "2", "text": "b"}], 100, True),
            mirror_payload([], 100, False),
        ])
        with tempfile.TemporaryDirectory() as td:
            def fake_fetch(url, *a, **kw):
                return {"http_status": 200, "raw": json.dumps(next(pages)).encode(),
                        "error": None, "url": url}
            with mock.patch.object(tc, "fetch", side_effect=fake_fetch):
                rows, receipt, error = tc.read_mirror(Path(td), "123", None, 20,
                                                      50, 1000, pages=3)
        self.assertIsNone(error)
        self.assertEqual([r["text"] for r in rows], ["a", "b"])
        self.assertEqual(receipt["pages"][0]["has_more_hint"], False)
        self.assertEqual(len(receipt["pages"]), 3)

    def test_reply_candidates_prioritize_roots_with_replies(self):
        rows = [row("0", 0), row("1", 0), row("2", 0), row("3", 0),
                row("4", 9), row("5", 3)]
        calls = []
        def fake_replies(output, video_id, cid, proxy, timeout, count, pages):
            calls.append(cid)
            return [{"id": cid + "-r", "text": "reply"}], {"comment_id": cid}
        args = mock.Mock(url="https://www.tiktok.com/@u/video/123", output_dir="unused",
                         proxy=None, timeout=20, pages=1, count=20, total_limit=1000,
                         include_replies=True, max_reply_roots=2, reply_count=20,
                         reply_pages=1)
        fake_listing = {"status_code": 8, "status_msg": "challenge",
                        "total": 1, "has_more": False, "cursor": 20, "comments": []}
        def fake_fetch(url, *a, **kw):
            raw = fake_listing if "/comment/list/" in url and "/reply/" not in url else {"status_code": 0, "comments": []}
            return {"http_status": 200, "raw": json.dumps(raw).encode(), "error": None, "url": url}
        with tempfile.TemporaryDirectory() as td:
            args.output_dir = td
            with mock.patch.object(tc, "fetch", side_effect=fake_fetch), \
                 mock.patch.object(tc, "read_mirror", return_value=(rows, {"pages": [1], "total_hint": 6}, None)), \
                 mock.patch.object(tc, "read_mirror_metadata", return_value={}), \
                 mock.patch.object(tc, "read_mirror_replies", side_effect=fake_replies), \
                 mock.patch.object(tc, "save_raw", return_value={}):
                tc.run(args)
        self.assertEqual(calls, ["4", "5"])


if __name__ == "__main__":
    unittest.main()
