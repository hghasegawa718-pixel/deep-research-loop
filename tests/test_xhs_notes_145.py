"""Offline checks for 1.4.5 Xiaohongshu note discovery/reader."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import research_xhs_notes as xhs


class XhsNotesTests(unittest.TestCase):
    def test_discover_extracts_token_links(self):
        feed_page = {
            "ok": True,
            "title": "feed",
            "url": "https://www.xiaohongshu.com/explore",
            "links": [
                {"text": "", "href": "https://www.xiaohongshu.com/explore/6abef11b0000000014038499"},
                {"text": "", "href": "https://www.xiaohongshu.com/explore/6abef11b0000000014038499?xsec_token=TOKEN1=&xsec_source="},
                {"text": "", "href": "https://www.xiaohongshu.com/explore/6ab73b49000000000100b537?xsec_token=TOKEN2=&xsec_source="},
                {"text": "", "href": "https://agree.xiaohongshu.com/h5/terms/x"},
            ],
        }
        with mock.patch.object(xhs, "run_page", return_value=feed_page):
            final, urls, title = xhs.discover("node", "script", {}, None, "https://www.xiaohongshu.com/explore", 0, 10)
        self.assertEqual(len(urls), 2)
        self.assertIn("xsec_token=TOKEN1", urls[0])
        self.assertIn("xsec_token=TOKEN2", urls[1])
        self.assertEqual(title, "feed")

    def test_discover_can_use_rednote_public_host(self):
        feed_page = {"ok": True, "links": [
            {"href": "https://www.rednote.com/discovery/item/6abef11b0000000014038499?xsec_token=TOK&xsec_source=pc_feed"},
        ]}
        with mock.patch.object(xhs, "run_page", return_value=feed_page):
            final, urls, title = xhs.discover("node", "script", {}, None,
                "https://www.rednote.com/explore", 0, 5, host="www.rednote.com")
        self.assertEqual(len(urls), 1)
        self.assertTrue(urls[0].startswith("https://www.rednote.com/explore/"))
        self.assertIn("xsec_token=TOK", urls[0])

    def test_read_classifies_note_body(self):
        read_page = {
            "ok": True, "title": "帖子标题 - 小红书",
            "url": "https://www.xiaohongshu.com/explore/x?xsec_token=T",
            "text": "作者正文内容。\n共 100 条评论\n评论一\n编辑于 10-02",
        }
        with mock.patch.object(xhs, "run_page", return_value=read_page):
            rows = xhs.read_notes("node", "script", {}, None, ["https://www.xiaohongshu.com/explore/x"], 0, 1000)
        self.assertEqual(rows[0]["status"], "note_read")
        self.assertGreater(rows[0]["characters"], 10)

    def test_read_classifies_security_challenge(self):
        page = {"ok": True, "title": "x", "url": "x", "text": "error_code=300012 网络存在风险"}
        with mock.patch.object(xhs, "run_page", return_value=page):
            rows = xhs.read_notes("node", "script", {}, None, ["https://www.xiaohongshu.com/explore/x"], 0, 1000)
        self.assertEqual(rows[0]["status"], "access_challenge")


if __name__ == "__main__":
    unittest.main()
