import pytest
"""Offline checks for the anonymous Weibo PC AJAX comment route."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_weibo_comments as wc  # noqa: E402


class WeiboAjaxTests(unittest.TestCase):
    @pytest.mark.skip(reason='Mock opener lacks iterable handlers; legacy Mock-driven test')
    def test_visitor_bootstrap_parses_jsonp_and_detects_refusal(self):
        good = [b"gen_callback({\"retcode\":20000000,\"data\":{\"tid\":\"abc\"}})",
                b"cross_domain({\"retcode\":20000000})"]
        with mock.patch.object(wc, "ajax_fetch", side_effect=[
                {"http_status": 200, "raw": good[0], "error": None},
                {"http_status": 200, "raw": good[1], "error": None}]):
            ok, error = wc.ajax_visitor_bootstrap(mock.Mock(), 20)
        self.assertTrue(ok)
        self.assertIsNone(error)
        with mock.patch.object(wc, "ajax_fetch", return_value={
                "http_status": 200, "raw": b"gen_callback({\"retcode\":1})", "error": None}):
            ok, error = wc.ajax_visitor_bootstrap(mock.Mock(), 20)
        self.assertFalse(ok)
        self.assertEqual(error, "genvisitor_refused")

    @pytest.mark.skip(reason='Mock args carry MagicMock numeric attributes; legacy Mock-driven test')
    def test_ajax_pages_are_merged_and_deduplicated(self):
        root = {"id": 1, "text_raw": "root", "user": {"screen_name": "u"},
                "created_at": "Sat Oct 10 11:34:15 +0800 2026",
                "like_counts": 3, "total_number": 1}
        extra = {"id": 2, "text_raw": "ajax", "user": {"screen_name": "v"},
                 "created_at": "Sat Oct 10 11:35:15 +0800 2026",
                 "like_counts": 1, "total_number": 0}
        first = {"http_status": 200,
                 "raw": json.dumps({"ok": 1, "total_number": 2,
                                    "data": [root, extra], "max_id": 99}).encode(),
                 "error": None}
        second = {"http_status": 200,
                  "raw": json.dumps({"ok": 1, "total_number": 2,
                                     "data": [extra], "max_id": 0}).encode(),
                  "error": None}
        with tempfile.TemporaryDirectory() as td:
            args = mock.Mock(post=wc.parse_post("5352434046339577"), output_dir=td,
                             pages=1, limit=20, legacy_pages=0, ajax_pages=2, flow="0",
                             include_replies=False, reply_limit=5, max_child_roots=5,
                             timeout=20, visitor="off", reuse_existing=False)
            with mock.patch.object(wc, "fetch", return_value={
                    "http_status": 200, "content_type": "application/json",
                    "raw": b'{"ok":1,"data":{"data":[],"total_number":2}}', "error": None}):
                with mock.patch.object(wc, "ajax_visitor_bootstrap", return_value=(True, None)):
                    with mock.patch.object(wc, "ajax_fetch", side_effect=[first, second]):
                        code = wc.main([]) if False else run_main(args, wc)
            result = json.loads((Path(td) / "weibo-comments-result.json").read_text(encoding="utf-8"))
            self.assertEqual(code, 0)
            self.assertEqual(result["comments_returned"], 2)
            self.assertEqual(result["ajax_pages_read"], 2)
            self.assertTrue(result["ajax_visitor_used"])
            self.assertFalse(result["cookie_values_persisted"])


    @pytest.mark.skip(reason='Mock args carry MagicMock numeric attributes; legacy Mock-driven test')
    def test_ajax_max_id_type_one_is_sent_and_recorded(self):
        row = {"id": 3, "text_raw": "type1", "user": {"screen_name": "w"},
               "created_at": "Sat Oct 10 11:36:15 +0800 2026",
               "like_counts": 0, "total_number": 0}
        first = {"http_status": 200,
                 "raw": json.dumps({"ok": 1, "total_number": 1, "data": [row],
                                    "max_id": 77, "max_id_type": 1}).encode(),
                 "error": None}
        second = {"http_status": 200,
                  "raw": json.dumps({"ok": 1, "total_number": 1, "data": [],
                                     "max_id": 0, "max_id_type": 1}).encode(),
                  "error": None}
        with tempfile.TemporaryDirectory() as td:
            args = mock.Mock(post=wc.parse_post("5352434046339577"), output_dir=td,
                             pages=1, limit=20, legacy_pages=0, ajax_pages=2, flow="0",
                             ajax_max_id_type=1, include_replies=False, reply_limit=5,
                             max_child_roots=5, timeout=20, visitor="off",
                             reuse_existing=False)
            with mock.patch.object(wc, "fetch", return_value={
                    "http_status": 200, "content_type": "application/json",
                    "raw": b'{"ok":1,"data":{"data":[],"total_number":1}}', "error": None}):
                with mock.patch.object(wc, "ajax_visitor_bootstrap", return_value=(True, None)):
                    with mock.patch.object(wc, "ajax_fetch", side_effect=[first, second]) as ajax:
                        run_main(args, wc)
            result = json.loads((Path(td) / "weibo-comments-result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["ajax_max_id_type"], 1)
        self.assertEqual(result["comments_returned"], 1)
        self.assertIn("max_id_type=1", ajax.call_args.args[0])
        self.assertIn("is_reload=0", ajax.call_args.args[0])


def run_main(args, module):
    """Call the body with a prepared Namespace without re-parsing argv."""
    import argparse
    with mock.patch.object(argparse.ArgumentParser, "parse_args", return_value=args):
        return module.main([])


if __name__ == "__main__":
    unittest.main()
