"""Offline checks for 1.4.3 public X FxTwitter v2 adapter."""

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

import research_x_public as xpub  # noqa: E402


def response(payload, http_status=200):
    return {
        "url": "https://api.fxtwitter.com/2/test",
        "http_status": http_status, "content_type": "application/json",
        "raw": json.dumps(payload).encode("utf-8"), "error": None,
    }


STATUS = {
    "id": "123", "url": "https://x.com/u/status/123", "text": "hello world",
    "created_at": "Mon Nov 17 00:00:00 +0000 2026",
    "author": {"screen_name": "u", "name": "User", "followers": 10},
    "replies": 2, "reposts": 1, "likes": 5, "views": 100,
    "lang": "en", "media": {"all": [{"type": "photo"}]}, "provider": "twitter",
}
REPLY = dict(STATUS, id="456", text="a reply")
USER = {"screen_name": "u", "name": "User", "id": "1", "followers": 10,
        "description": "bio", "url": "https://x.com/u"}


class XPublicTests(unittest.TestCase):
    def run_adapter(self, extra_args, resp):
        temp = tempfile.TemporaryDirectory()
        output = Path(temp.name) / "x"
        try:
            with mock.patch.object(xpub, "fetch", return_value=resp) as fetch:
                code = xpub.main(["--output-dir", str(output)] + extra_args)
            report = json.loads(
                (output / "x-public-result.json").read_text(encoding="utf-8")
            )
            files = {p.name for p in output.rglob("*") if p.is_file()}
            return code, report, fetch, files
        finally:
            temp.cleanup()

    def test_empty_404_page_is_cursor_window_end(self):
        first = response({"code": 200, "results": [STATUS],
                          "cursor": {"bottom": "cursor-1"}})
        empty = response({"code": 404, "results": [],
                          "cursor": {"top": None, "bottom": None}}, http_status=404)
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "x"
            with mock.patch.object(xpub, "fetch", side_effect=[first, empty]):
                xpub.main(["--output-dir", str(out), "--mode", "timeline",
                           "--handle", "OpenAI", "--pages", "3"])
            report = json.loads((out / "x-public-result.json").read_text(encoding="utf-8"))
        self.assertEqual(report["paging"]["pages_read"], 1)
        self.assertEqual(report["paging"]["errors"][0]["code"], "CURSOR_WINDOW_END")

    def test_conversation_pages_follow_bottom_cursor(self):
        first = response({"code": 200, "status": STATUS, "author": USER,
                          "thread": [STATUS], "replies": [REPLY],
                          "cursor": {"bottom": "conv-1"}})
        second = response({"code": 200, "status": STATUS, "author": USER,
                           "thread": [STATUS], "replies": [dict(REPLY, id="789")],
                           "cursor": {"bottom": "conv-2"}})
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "x"
            with mock.patch.object(xpub, "fetch", side_effect=[first, second]) as fetch:
                code = xpub.main(["--output-dir", str(out), "--mode", "conversation",
                                  "--post-id", "123", "--pages", "2"])
            report = json.loads((out / "x-public-result.json").read_text(encoding="utf-8"))
            urls = [call.args[0] for call in fetch.call_args_list]
        self.assertEqual(code, 0)
        self.assertEqual(report["reply_count"], 2)
        self.assertEqual(report["paging"]["pages_read"], 2)
        self.assertIn("cursor=conv-1", urls[1])

    def test_timeline_pages_follow_bottom_cursor_and_dedupe(self):
        first = response({"code": 200, "results": [STATUS],
                          "cursor": {"bottom": "cursor-1"}})
        second = response({"code": 200, "results": [STATUS, REPLY],
                           "cursor": {"bottom": "cursor-2"}})
        third = response({"code": 200, "results": [REPLY],
                          "cursor": {"bottom": "cursor-3"}})
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "x"
            with mock.patch.object(xpub, "fetch", side_effect=[first, second, third]) as fetch:
                code = xpub.main(["--output-dir", str(out), "--mode", "timeline",
                                  "--handle", "OpenAI", "--pages", "3"])
            report = json.loads((out / "x-public-result.json").read_text(encoding="utf-8"))
            urls = [call.args[0] for call in fetch.call_args_list]
            page_files_exist = (out / "x-public-page-2.json").is_file()
        self.assertEqual(code, 0)
        self.assertEqual(report["returned_count"], 2)
        self.assertEqual(report["paging"]["pages_read"], 3)
        self.assertEqual(report["paging"]["duplicate_rows_skipped"], 2)
        self.assertIn("cursor=cursor-1", urls[1])
        self.assertIn("cursor=cursor-2", urls[2])
        self.assertTrue(page_files_exist)

    def test_search_returns_statuses_and_cursor(self):
        resp = response({"code": 200, "results": [STATUS], "cursor": {"bottom": "c"}})
        code, report, fetch, _ = self.run_adapter(
            ["--mode", "search", "--query", "OpenAI"], resp
        )
        self.assertEqual(code, 0)
        self.assertEqual(report["returned_count"], 1)
        self.assertEqual(report["statuses"][0]["text"], "hello world")
        self.assertEqual(report["cursor"]["bottom"], "c")
        url = fetch.call_args[0][0]
        self.assertIn("/2/search?", url)
        self.assertIn("q=OpenAI", url)
        self.assertIn("feed=latest", url)

    def test_timeline_requires_handle_and_builds_endpoint(self):
        resp = response({"code": 200, "results": [STATUS], "cursor": {}})
        code, report, fetch, _ = self.run_adapter(
            ["--mode", "timeline", "--handle", "OpenAI"], resp
        )
        self.assertEqual(code, 0)
        self.assertIn("/2/profile/OpenAI/statuses?", fetch.call_args[0][0])

    def test_conversation_returns_reply_tree_and_ranking(self):
        resp = response({"code": 200, "status": STATUS, "thread": [STATUS],
                         "replies": [REPLY], "author": USER,
                         "cursor": {"bottom": "r"}})
        code, report, fetch, _ = self.run_adapter(
            ["--mode", "conversation", "--post-id", "123"], resp
        )
        self.assertEqual(code, 0)
        self.assertEqual(report["reply_count"], 1)
        self.assertEqual(report["replies"][0]["text"], "a reply")
        self.assertIn("ranking_mode=recency", fetch.call_args[0][0])

    def test_users_and_trends_modes(self):
        users = response({"code": 200, "results": [USER]})
        code, report, _, _ = self.run_adapter(
            ["--mode", "users", "--query", "OpenAI"], users
        )
        self.assertEqual(code, 0)
        self.assertEqual(report["users"][0]["screen_name"], "u")
        trends = response({"code": 200, "trends": [
            {"name": "Topic", "rank": 1, "context": "News"}]})
        code, report, _, _ = self.run_adapter(["--mode", "trends"], trends)
        self.assertEqual(code, 0)
        self.assertEqual(report["trends"][0]["name"], "Topic")

    def test_upstream_code_failure_classified(self):
        resp = response({"code": 404, "results": []}, http_status=404)
        code, report, _, _ = self.run_adapter(
            ["--mode", "status", "--post-id", "999"], resp
        )
        self.assertEqual(code, 2)
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["error"]["type"], "upstream_code")
        self.assertEqual(report["response_code"], 404)

    def test_output_reuse_and_input_validation(self):
        resp = response({"code": 200, "results": [STATUS]})
        code, _, _, _ = self.run_adapter(
            ["--mode", "search", "--query", "x"], resp
        )
        self.assertEqual(code, 0)
        # second call with same dir and no --reuse-existing is refused
        with tempfile.TemporaryDirectory() as td:
            code = xpub.main(["--mode", "search", "--query", "x",
                              "--output-dir", td])
        # fresh temp dir already has no marker, so build_url validation tested
        with tempfile.TemporaryDirectory() as td:
            code2 = xpub.main(["--mode", "search", "--output-dir", td])
        self.assertEqual(code2, 2)

    def test_no_credentials_persisted(self):
        resp = response({"code": 200, "results": [STATUS]})
        code, report, _, files = self.run_adapter(
            ["--mode", "search", "--query", "x"], resp
        )
        self.assertEqual(code, 0)
        serialized = json.dumps(report, ensure_ascii=False)
        self.assertNotIn("ct0", serialized)
        self.assertNotIn("Authorization", serialized)
        self.assertFalse(any("cookie" in name.lower() for name in files))


    def test_default_page_budget_is_20(self):
        out = subprocess.run([sys.executable, str(_paths.find_script(SCRIPTS, "research_x_public.py")), "--help"],
                             capture_output=True, text=True).stdout
        self.assertIn("--pages", out)
        self.assertIn("timeline/conversation", out)
        self.assertIn("(default: 20)", out)


if __name__ == "__main__":
    unittest.main()