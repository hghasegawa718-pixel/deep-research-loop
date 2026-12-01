"""Offline checks for 1.4.2 bounded Weibo hotFlowChild replies."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from unittest import mock

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import research_weibo_comments as weibo  # noqa: E402


def response(payload, http_status=200):
    return {
        "http_status": http_status,
        "content_type": "application/json",
        "raw": json.dumps(payload).encode("utf-8"),
        "error": None,
    }


ROOT_PAYLOAD = {
    "ok": 1,
    "data": {
        "total_number": 3,
        "data": [
            {"id": 101, "text": "root one <b>x</b>", "total_number": 1,
             "user": {"id": 1, "screen_name": "author-one"}},
            {"id": 102, "text": "root two", "total_number": 1,
             "user": {"id": 2, "screen_name": "author-two"}},
            {"id": 103, "text": "root three", "total_number": 0,
             "user": {"id": 3, "screen_name": "author-three"}},
        ],
        "max_id": 0,
    },
}

CHILD_LIST = {
    "ok": 1,
    "data": [{"id": 201, "text": "child list shape",
              "user": {"id": 9, "screen_name": "replier"}}],
}
CHILD_NESTED = {
    "ok": 1,
    "data": {"data": [{"id": 202, "text": "child nested shape",
                       "user": {"id": 10, "screen_name": "replier2"}}]},
}


def make_fetch(child_by_cid=None, fail_cids=()):
    child_by_cid = child_by_cid or {}
    calls = []

    def fake_fetch(url, opener, timeout, data=None):
        calls.append(url)
        if "/comments/hotFlowChild" in url:
            cid = parse_qs(urlsplit(url).query).get("cid", [""])[0]
            if cid in fail_cids:
                return {"http_status": 503, "content_type": "text/plain",
                        "raw": b"upstream", "error": "http_503"}
            return response(child_by_cid.get(cid, {"ok": 1, "data": []}))
        return response(ROOT_PAYLOAD)

    return fake_fetch, calls


class WeiboHotFlowChildTests(unittest.TestCase):
    def run_adapter(self, extra_args, child_by_cid=None, fail_cids=()):
        fetch, calls = make_fetch(child_by_cid, fail_cids)
        temp = tempfile.TemporaryDirectory()
        output = Path(temp.name) / "weibo"
        try:
            with mock.patch.object(weibo, "fetch", side_effect=fetch):
                code = weibo.main([
                    "--post", "5366153916450726",
                    "--output-dir", str(output),
                    "--ajax-pages", "0",
                    "--legacy-pages", "0",
                ] + extra_args)
            report = json.loads(
                (output / "weibo-comments-result.json").read_text(encoding="utf-8")
            )
            files = {p.name for p in output.rglob("*") if p.is_file()}
            return code, report, calls, files
        finally:
            temp.cleanup()

    def test_child_endpoint_called_only_when_replies_requested(self):
        code, report, calls, _ = self.run_adapter([], {"101": CHILD_LIST})
        self.assertEqual(code, 0)
        self.assertEqual(report["comments_returned"], 3)
        self.assertEqual(report["child_requests"], [])
        self.assertEqual(report["child_comments_returned"], 0)
        self.assertFalse(any("hotFlowChild" in url for url in calls))

    def test_child_data_list_and_nested_shapes(self):
        code, report, calls, _ = self.run_adapter(
            ["--include-replies"],
            {"101": CHILD_LIST, "102": CHILD_NESTED},
        )
        self.assertEqual(code, 0)
        self.assertEqual(len(report["child_requests"]), 2)
        self.assertTrue(all(row["ok"] for row in report["child_requests"]))
        self.assertEqual(report["child_comments_returned"], 2)
        texts = {
            c["text"]
            for item in report["items"]
            for c in (item.get("child_comments") or [])
        }
        self.assertEqual(texts, {"child list shape", "child nested shape"})
        self.assertTrue(all("hotFlowChild" in url for url in calls if "cid=" in url))

    def test_max_child_roots_bounds_requests(self):
        code, report, calls, _ = self.run_adapter(
            ["--include-replies", "--max-child-roots", "1"],
            {"101": CHILD_LIST, "102": CHILD_NESTED},
        )
        self.assertEqual(code, 0)
        child_calls = [url for url in calls if "hotFlowChild" in url]
        self.assertEqual(len(child_calls), 1)
        self.assertEqual(len(report["child_requests"]), 1)
        self.assertEqual(report["child_comments_returned"], 1)

    def test_failed_child_request_is_recorded_without_losing_roots(self):
        code, report, calls, _ = self.run_adapter(
            ["--include-replies", "--max-child-roots", "3"],
            {"102": CHILD_NESTED},
            fail_cids={"101"},
        )
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["comments_returned"], 3)
        self.assertEqual(len(report["child_requests"]), 2)
        self.assertFalse(report["child_requests"][0]["ok"])
        self.assertEqual(report["child_requests"][0]["error"]["code"], "UPSTREAM_ERROR")
        self.assertTrue(report["child_requests"][1]["ok"])
        self.assertEqual(report["child_comments_returned"], 1)

    def test_no_credentials_or_cookie_files_persisted(self):
        code, report, _, files = self.run_adapter(["--include-replies"])
        self.assertEqual(code, 0)
        self.assertFalse(report["cookie_values_persisted"])
        self.assertFalse(any("cookie" in name.lower() for name in files))
        self.assertFalse(any(name.endswith((".db", ".sqlite")) for name in files))
        serialized = json.dumps(report, ensure_ascii=False)
        self.assertNotIn("SUB", serialized)
        self.assertNotIn("ct0", serialized)


if __name__ == "__main__":
    unittest.main()
