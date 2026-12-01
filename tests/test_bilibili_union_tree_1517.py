"""Offline checks for the bounded Bilibili WBI union tree adapter."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_bilibili_union_tree as bt  # noqa: E402


class BilibiliUnionTreeTests(unittest.TestCase):
    def test_fresh_visitor_session_records_only_cookie_names(self):
        class Cookie:
            name = "buvid3"
            value = "secret-value"
        class Jar(list):
            pass
        jar = Jar([Cookie()])
        opener = mock.Mock()
        with mock.patch.object(bt, "build_opener", return_value=opener), \
             mock.patch.object(bt.http.cookiejar, "CookieJar", return_value=jar):
            result = bt.fresh_visitor_session(10)
        self.assertIs(result[0], opener)
        self.assertEqual([cookie.name for cookie in result[1]], ["buvid3"])

    def test_read_children_uses_session_get_and_delay(self):
        payload = {"code": 0, "data": {"replies": [
            {"rpid": 12, "content": {"message": "child"}, "member": {"uname": "u"}}]}}
        calls = []
        def fake_get(opener, url, timeout):
            calls.append(url)
            return {"http_status": 200, "json": payload, "error": None}
        with mock.patch.object(bt, "session_get", side_effect=fake_get), \
             mock.patch.object(bt.time, "sleep") as sleep:
            rows, receipts = bt.read_children("9", "8", 2, 10, object(), 0.5)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["text"], "child")
        self.assertEqual(len(calls), 2)
        sleep.assert_called_once_with(0.5)
        self.assertTrue(all(receipt["error"] is None for receipt in receipts))


if __name__ == "__main__":
    unittest.main()
