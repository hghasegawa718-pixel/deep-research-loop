"""Offline tests for full-tree Arctic Shift reads and id canonicalization."""
import argparse
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_reddit_archive as ra  # noqa: E402
import research_reddit_receipt_union as ru  # noqa: E402

class RedditExpansionTests(unittest.TestCase):
    def test_canonical_id_removes_gql_type_prefix(self):
        self.assertEqual(ru.canonical("t1_19si2yazc8qxs"), "19si2yazc8qxs")
        self.assertEqual(ru.canonical(" 19si2yazc8qxs "), "19si2yazc8qxs")

    def test_union_deduplicates_prefixed_and_bare_ids(self):
        gql = {"post_id": "1xtzyoo", "sort": "CONFIDENCE", "comment_count_hint": 10,
               "comments": [{"id": "t1_abc", "parent_id": "t3_1xtzyoo", "body": "a"}]}
        archive = {"post_id": "1xtzyoo", "sort": "arctic_shift_tree", "comment_count_hint": 10,
                   "comments": [{"id": "abc", "parent_id": "t1_abc", "body": "a"},
                                {"id": "def", "parent_id": "t1_abc", "body": "b"}]}
        result = ru.build_union([(gql, "a" * 64, "gql.json"), (archive, "b" * 64, "archive.json")])
        self.assertEqual(result["unique_comments"], 2)
        self.assertEqual([c["id"] for c in result["comments"]], ["abc", "def"])
        self.assertEqual(result["comments"][0]["parent_id"], "t3_1xtzyoo")
        self.assertEqual(len(result["comments"][0]["sources"]), 2)

    def test_arctic_adapter_passes_expansion_parameters(self):
        payload = json.dumps({"data": [
            {"kind": "t1", "data": {"id": "abc", "parent_id": "t3_1xtzyoo", "body": "x"}}
        ]}).encode("utf-8")
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(ra, "fetch", return_value=(200, payload, None)) as call:
                code = ra.main(["--url", "1xtzyoo", "--output-dir", td,
                                "--limit", "25000", "--start-breadth", "1000",
                                "--start-depth", "1000", "--timeout", "60"])
            self.assertEqual(code, 0)
            url = call.call_args.args[0]
            self.assertIn("limit=25000", url)
            self.assertIn("start_breadth=1000", url)
            self.assertIn("start_depth=1000", url)
            receipt = json.loads((Path(td) / "reddit-archive-result.json").read_text(encoding="utf-8"))
            self.assertEqual(receipt["comments_returned"], 1)
            self.assertFalse(receipt["complete"])


if __name__ == "__main__":
    unittest.main()
