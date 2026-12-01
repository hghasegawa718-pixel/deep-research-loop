"""Offline checks for the anonymous Zhihu article-comment route (1.6.150)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_zhihu_article_comments as za  # noqa: E402

SECRET = "site-issued-session-value-1150"


def make_row(url: str, payload: dict | None, raw_extra: bytes = b"") -> dict:
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8") + raw_extra
    return {
        "url": url, "retrieved_at": "x", "http_status": 200,
        "raw_bytes": len(raw), "raw_sha256": za.sha256(raw),
        "error": None, "payload": payload,
    }


def fetch_mock(url: str, referer: str, timeout: int, proxy: str | None) -> dict:
    if "/root_comment?" in url:
        order = "ts" if "order_by=ts" in url else "score"
        if "offset=10" in url:
            payload = {"counts": {"total_counts": 40}, "data": [],
                       "paging": {"is_end": False, "next": ""}}
        else:
            cid = 101 if order == "score" else 102
            payload = {"counts": {"total_counts": 40}, "data": [
                {"id": cid, "content": f"root {order}", "reply_comment_id": 0,
                 "child_comment_count": 1, "author": {"name": "A", "url_token": SECRET}}],
                "paging": {"is_end": False, "next": ""}}
        return make_row(url, payload, b'\n{"session":"' + SECRET.encode() + b'"}')
    if "/child_comment?" in url:
        root = url.split("/comment/")[1].split("/")[0]
        payload = {"counts": {"total_counts": 1}, "data": [
            {"id": int(root) + 1000, "content": "child", "reply_root_comment_id": int(root),
             "author": {"name": "B"}}],
            "paging": {"is_end": True, "next": ""}}
        return make_row(url, payload)
    raise AssertionError(url)


class ZhihuArticleCommentTests(unittest.TestCase):
    def test_article_id_and_proxy(self):
        self.assertEqual(za.article_id(za.DEFAULT_URL), "2068355085243871946")
        self.assertEqual(za.article_id("https://zhuanlan.zhihu.com/p/123"), "123")
        self.assertEqual(za.article_id("456"), "456")
        with self.assertRaises(ValueError):
            za.article_id("https://example.com/p/abc")
        self.assertEqual(za.parse_proxy("127.0.0.1:7890"), "http://127.0.0.1:7890")
        with self.assertRaises(ValueError):
            za.parse_proxy("http://user:pass@127.0.0.1:7890")

    def test_project_ignores_zero_parent(self):
        node = {"id": 7, "content": "x", "reply_comment_id": 0,
                "author": {"name": "N", "url_token": SECRET}}
        out = za.project(node, None)
        self.assertIsNone(out["parent_id"])
        self.assertNotIn("url_token", out)

    def test_collect_merges_two_sorts_and_keeps_only_projection(self):
        with tempfile.TemporaryDirectory() as td:
            output = Path(td) / "receipt"
            with mock.patch.object(za, "fetch", side_effect=fetch_mock):
                result = za.collect("2068355085243871946", output, 5, None, 3)
            self.assertTrue(result["available"])
            self.assertFalse(result["complete"])
            self.assertFalse(result["anonymous_window_complete"])
            self.assertEqual((result["root_hint"], result["roots_read"]), (40, 2))
            self.assertEqual((result["child_hints"], result["children_read"]), (2, 2))
            self.assertEqual(result["requests"], 6)
            names = sorted(p.name for p in output.iterdir())
            self.assertEqual(names, ["comments.json", "requests.json", "result.json"])
            all_text = "\n".join(p.read_text("utf-8") for p in output.iterdir())
            self.assertNotIn(SECRET, all_text)
            rows = json.loads((output / "requests.json").read_text("utf-8"))["rows"]
            self.assertNotIn("payload", rows[0])
            self.assertEqual(len(rows[0]["raw_sha256"]), 64)
            self.assertEqual(rows[0]["http_status"], 200)
            comments = json.loads((output / "comments.json").read_text("utf-8"))["comments"]
            self.assertEqual([c["id"] for c in comments], ["101", "102", "1101", "1102"])
            self.assertEqual([c["parent_id"] for c in comments], [None, None, "101", "102"])
            obs = result["paging_observations"]
            self.assertEqual([(o["scope"], o["read"]) for o in obs[:2]],
                             [("root", 0), ("root", 0)])

    def test_failed_request_is_recorded(self):
        failed = {"url": "https://www.zhihu.com/api/v4/", "retrieved_at": "x",
                  "http_status": 403, "raw_bytes": 243, "raw_sha256": "abc",
                  "error": "HTTP 403", "payload": None}
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(za, "fetch", return_value=failed):
                result = za.collect("123", Path(td) / "r", 5, None, 3)
            self.assertFalse(result["available"])
            self.assertFalse(result["complete"])
            self.assertEqual(result["requests"], 2)


if __name__ == "__main__":
    unittest.main()
