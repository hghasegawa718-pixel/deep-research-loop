"""Offline tests for the licensed third-party social adapter."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_licensed_social as ls  # noqa: E402


class LicensedSocialTests(unittest.TestCase):
    def test_build_url_substitutes_path_and_query(self):
        url = ls.build_url("reddit_archive_comments_tree", {"id": "t3_abc", "limit": 20})
        self.assertEqual(url, ls.BASE + "/reddit/archive/comments/t3_abc/tree?limit=20")

    def test_plan_mode_makes_no_network_call(self):
        with tempfile.TemporaryDirectory() as td:
            argv = ["--tool", "xiaohongshu_note_comments",
                    "--args-json", json.dumps({"url": "https://www.xiaohongshu.com/explore/x"}),
                    "--output-dir", td]
            with mock.patch.object(ls, "fetch", side_effect=AssertionError("no network in plan")):
                code = ls.main(argv)
            self.assertEqual(code, 0)
            result = json.loads((Path(td) / "licensed-social-result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "planned")
            self.assertFalse(result["credential_present"])
            self.assertFalse(result["cookies_read"])
            self.assertEqual(result["responses"], [])

    def test_send_pages_via_cursor_and_never_logs_key(self):
        pages = [
            {"cursor": "next", "comments": [{"id": "1"}]},
            {"cursor": None, "comments": [{"id": "2"}]},
        ]
        def fake_fetch(url, key, timeout):
            page = 1 if "cursor=next" not in url else 2
            return {"http_status": 200, "raw": json.dumps(pages[page - 1]).encode("utf-8"),
                    "error": None, "url": url}
        with tempfile.TemporaryDirectory() as td:
            argv = ["--tool", "xiaohongshu_note_comments",
                    "--args-json", json.dumps({"url": "https://www.xiaohongshu.com/explore/x"}),
                    "--output-dir", td, "--send", "--max-pages", "2"]
            with mock.patch.dict("os.environ", {ls.KEY_ENV: "test-secret-value"}):
                with mock.patch.object(ls, "fetch", side_effect=fake_fetch) as fetch:
                    code = ls.main(argv)
            self.assertEqual(code, 0)
            self.assertEqual(fetch.call_count, 2)
            self.assertEqual(fetch.call_args_list[0].args[1], "test-secret-value")
            result = json.loads((Path(td) / "licensed-social-result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "ok")
            self.assertEqual(len(result["responses"]), 2)
            self.assertTrue(all("test-secret-value" not in p.read_text(encoding="utf-8")
                                for p in Path(td).glob("*.json")))
            self.assertFalse(result["credential_in_package"])

    def test_send_requires_key(self):
        with tempfile.TemporaryDirectory() as td, mock.patch.dict("os.environ", {}, clear=True):
            argv = ["--tool", "instagram_comments",
                    "--args-json", json.dumps({"url": "https://www.instagram.com/p/x/"}),
                    "--output-dir", td, "--send"]
            code = ls.main(argv)
            result = json.loads((Path(td) / "licensed-social-result.json").read_text(encoding="utf-8"))
            self.assertEqual(code, 2)
            self.assertEqual(result["error"], "api_key_missing")


if __name__ == "__main__":
    unittest.main()
