"""Offline tests for the bundled Facebook CLI adapter."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_facebook_cli as fc  # noqa: E402

import pytest  # noqa: E402
from agent_wholly_reach import portable_runtime as rt  # noqa: E402


pytestmark = pytest.mark.skipif(rt.resolve("fb", Path(__file__).resolve().parents[1])[0] != "bundled",
                                reason="bundled fb CLI is not shipped for this host")


class FacebookCliTests(unittest.TestCase):
    def test_validate_url_rejects_non_facebook_and_userinfo(self):
        self.assertIn("facebook.com", fc.validate_url("https://www.facebook.com/NASA/posts/1/"))
        with self.assertRaises(ValueError):
            fc.validate_url("https://example.com/posts/1")
        with self.assertRaises(ValueError):
            fc.validate_url("https://user@www.facebook.com/posts/1")

    def test_result_normalizes_post_comments_reactions_and_marks_incomplete(self):
        post = [{"id": "1", "url": "https://www.facebook.com/NASA/posts/1/",
                 "message": {"text": "hello"}, "counts": {"comments": 500},
                 "missed": ["comments past first page"]}]
        comments = [{"id": "c1", "body": {"text": "nice"}, "replies": 3,
                     "author": {"name": "A"}}]
        reactions = [{"type": "Like", "count": 10}]
        receipts = [
            {"command": "post", "parsed": post, "error": None, "returncode": 0, "args": [], "file": {}},
            {"command": "comments", "parsed": comments, "error": None, "returncode": 0, "args": [], "file": {}},
            {"command": "reactions", "parsed": reactions, "error": None, "returncode": 0, "args": [], "file": {}},
        ]
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(fc, "ASSET", Path("fb.exe")), \
                 mock.patch.object(fc.Path, "is_file", return_value=True), \
                 mock.patch.object(fc.Path, "read_bytes", return_value=b"x"), \
                 mock.patch.object(fc, "invoke", side_effect=receipts):
                code = fc.main(["--url", "https://www.facebook.com/NASA/posts/1/",
                                "--output-dir", td])
            result = json.loads((Path(td) / "facebook-cli-result.json").read_text(encoding="utf-8"))
        self.assertEqual(code, 0)
        self.assertEqual(result["post"]["text"], "hello")
        self.assertEqual(result["comments"][0]["text"], "nice")
        self.assertEqual(result["comments"][0]["reply_count"], 3)
        self.assertEqual(result["reactions"][0]["count"], 10)
        self.assertEqual(result["total_comment_hint"], 500)
        self.assertFalse(result["complete"])
        self.assertFalse(result["cookies_read"])

    def test_cli_error_is_preserved_as_failure(self):
        receipts = [
            {"command": "post", "parsed": None, "error": {"code": "CLI_FAILED"}, "returncode": 2, "args": [], "file": {}},
            {"command": "comments", "parsed": None, "error": {"code": "CLI_FAILED"}, "returncode": 2, "args": [], "file": {}},
            {"command": "reactions", "parsed": None, "error": {"code": "CLI_FAILED"}, "returncode": 2, "args": [], "file": {}},
        ]
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(fc, "ASSET", Path("fb.exe")), \
                 mock.patch.object(fc.Path, "is_file", return_value=True), \
                 mock.patch.object(fc.Path, "read_bytes", return_value=b"x"), \
                 mock.patch.object(fc, "invoke", side_effect=receipts):
                code = fc.main(["--url", "https://www.facebook.com/NASA/posts/1/",
                                "--output-dir", td])
            result = json.loads((Path(td) / "facebook-cli-result.json").read_text(encoding="utf-8"))
        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(len(result["error"]), 3)


if __name__ == "__main__":
    unittest.main()
