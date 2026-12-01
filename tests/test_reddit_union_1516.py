import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
import research_reddit_archive_union as union


class RedditArchiveUnion1516(unittest.TestCase):
    def test_post_id_accepts_url_and_bare_id(self):
        self.assertEqual(union.post_id("https://www.reddit.com/r/x/comments/abc123/title/"), "abc123")
        self.assertEqual(union.post_id("abc123"), "abc123")

    def test_merge_deduplicates_by_id_and_keeps_source(self):
        rows = [
            {"id": "a", "body": "first", "source": "arctic_shift_tree"},
            {"id": "a", "body": "duplicate", "source": "pullpush_search"},
            {"id": "b", "body": "second", "source": "pullpush_search"},
            {"body": "no_id"},
        ]
        merged = union.merge_rows(rows)
        self.assertEqual([row["id"] for row in merged], ["a", "b"])
        self.assertEqual(merged[0]["source"], "arctic_shift_tree")

    def test_pullpush_rows_normalize(self):
        payload = {"data": [{"id": "p1", "body": "hello", "author": "u",
                             "parent_id": "t3_x", "score": 3}]}
        rows = union.pullpush_rows(payload)
        self.assertEqual(rows[0]["body"], "hello")
        self.assertEqual(rows[0]["source"], "pullpush")

    def test_cli_marks_incomplete_and_reads_no_cookie(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "result"
            args = ["--url", "abc123", "--output-dir", str(out), "--timeout", "10"]
            with mock.patch.object(union, "fetch", return_value={
                "http_status": 200, "raw": b'{"data":[]}', "error": None}):
                # Status is failed when both sources are empty, but the marker still records the contract.
                union.run(union.argparse.Namespace(
                    url="abc123", output_dir=str(out), limit=100, timeout=10))
            result = json.loads((out / "reddit-archive-union-result.json").read_text(encoding="utf-8"))
            self.assertFalse(result["complete"])
            self.assertFalse(result["cookies_read"])
            self.assertEqual(len(result["sources"]), 3)
            self.assertEqual(result["arctic_search_rows"], 0)


if __name__ == "__main__":
    unittest.main()
