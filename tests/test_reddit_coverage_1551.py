"""Offline regression for archive tree shape and num_comments accounting."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_reddit_archive_union as union  # noqa: E402


class RedditCoverageTests(unittest.TestCase):
    def test_tree_summary_reconstructs_parent_links(self):
        rows = [
            {"id": "a", "parent_id": "t3_abc123", "body": "hello"},
            {"id": "b", "parent_id": "t1_a"},
            {"id": "c", "parent_id": "t1_missing"},
        ]
        shape = union.tree_summary(rows)
        self.assertEqual(shape["roots"], 1)
        self.assertEqual(shape["nested"], 1)
        self.assertEqual(shape["missing_parent_hint"], 1)

    def test_post_metadata_extracts_num_comments(self):
        payload = {"data": [{"id": "abc123", "num_comments": 40, "title": "Example"}]}
        with mock.patch.object(union, "fetch", return_value={
                "http_status": 200, "raw": json.dumps(payload).encode("utf-8"),
                "error": None}):
            entry = union.post_metadata("abc123", 20)
        self.assertEqual(entry["num_comments"], 40)
        self.assertEqual(entry["title"], "Example")

    def test_run_reports_platform_hint_without_claiming_completeness(self):
        rows = [{"id": "a", "parent_id": "t3_abc123", "body": "hello"}]
        post = {"data": [{"num_comments": 1, "title": "Example"}]}
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "result"
            responses = {
                "comments/tree": {"http_status": 200, "raw": json.dumps({"data": rows}).encode("utf-8"), "error": None},
                "comments/search": {"http_status": 200, "raw": json.dumps({"data": rows}).encode("utf-8"), "error": None},
                "pullpush": {"http_status": 200, "raw": b'{"data":[]}', "error": None},
                "posts/ids": {"http_status": 200, "raw": json.dumps(post).encode("utf-8"), "error": None},
            }
            def fake_fetch(url, timeout):
                for key, value in responses.items():
                    if key in url:
                        return value
                raise AssertionError(url)
            with mock.patch.object(union, "fetch", side_effect=fake_fetch):
                union.run(union.argparse.Namespace(url="abc123", output_dir=str(out), limit=100, timeout=20))
            result = json.loads((out / "reddit-archive-union-result.json").read_text("utf-8"))
        self.assertTrue(result["coverage"]["meets_platform_hint"])
        self.assertFalse(result["complete"])
        self.assertEqual(result["coverage"]["tree"]["roots"], 1)


if __name__ == "__main__":
    unittest.main()



