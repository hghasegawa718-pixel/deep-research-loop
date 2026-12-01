"""Offline tests for the Arctic Shift public Reddit comment-tree adapter."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_reddit_archive as ra  # noqa: E402


def comment(identifier, body, replies=None):
    return {"kind": "t1", "data": {
        "id": identifier, "name": "t1_" + identifier, "parent_id": "t3_post",
        "body": body, "author": "author" + identifier, "created_utc": 1,
        "score": 3, "permalink": "/r/x/comments/post/" + identifier,
        "subreddit": "x", "replies": replies,
    }}


class RedditArchiveTests(unittest.TestCase):
    def test_post_id_accepts_url_and_bare_id(self):
        self.assertEqual(ra.post_id("https://www.reddit.com/r/x/comments/1khbx7l/slug/"), "1khbx7l")
        self.assertEqual(ra.post_id("1khbx7l"), "1khbx7l")
        with self.assertRaises(ValueError):
            ra.post_id("https://example.com/r/x/comments/1khbx7l/")

    def test_flatten_handles_nested_reply_listing_and_empty_string(self):
        nested = comment("b", "child reply")
        root = comment("a", "root", {"kind": "Listing", "data": {"children": [nested]}})
        root2 = comment("c", "root2", "")
        rows = ra.flatten([root, root2])
        self.assertEqual([row["id"] for row in rows], ["a", "b", "c"])
        self.assertEqual([row["depth"] for row in rows], [0, 1, 0])
        self.assertEqual(rows[1]["body"], "child reply")

    def test_cli_writes_bounded_evidence_and_never_claims_complete(self):
        payload = json.dumps({"data": [
            comment("a", "root", {"data": {"children": [comment("b", "child")]}}),
        ]}).encode("utf-8")
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(ra, "fetch", return_value=(200, payload, None)):
                code = ra.main(["--url", "1khbx7l", "--output-dir", td, "--limit", "50"])
            result = json.loads((Path(td) / "reddit-archive-result.json").read_text(encoding="utf-8"))
            raw = (Path(td) / "reddit-archive-raw.json").read_bytes()
        self.assertEqual(code, 0)
        self.assertEqual(result["roots_returned"], 1)
        self.assertEqual(result["comments_returned"], 2)
        self.assertEqual(result["nested_rows_returned"], 1)
        self.assertEqual(result["max_depth"], 1)
        self.assertFalse(result["complete"])
        self.assertFalse(result["cookies_read"])
        self.assertEqual(raw, payload)
        self.assertEqual(result["files"][0]["sha256"], ra.sha256(payload))

    def test_error_keeps_receipt_and_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(ra, "fetch", return_value=(429, b"", "http_429")):
                code = ra.main(["--url", "https://www.reddit.com/r/x/comments/1khbx7l/", "--output-dir", td])
            result = json.loads((Path(td) / "reddit-archive-result.json").read_text(encoding="utf-8"))
        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error"], "http_429")
        self.assertEqual(result["comments"], [])

    def test_reused_output_directory_is_refused(self):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "reddit-archive-result.json").write_text("{}", encoding="utf-8")
            with mock.patch.object(ra, "fetch") as fetch:
                code = ra.main(["--url", "1khbx7l", "--output-dir", td])
        self.assertEqual(code, 2)
        fetch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
