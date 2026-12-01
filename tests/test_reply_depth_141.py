"""Offline checks for 1.4.1 public comment and RSS adapters."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import research_bilibili_comments as bili  # noqa: E402
import research_reddit_public as reddit  # noqa: E402
import research_tumblr_public as tumblr  # noqa: E402
import research_weibo_comments as weibo  # noqa: E402


class WeiboCommentsTests(unittest.TestCase):
    def test_parse_post_and_plain_text(self):
        self.assertEqual(weibo.parse_post("5366153916450726"), "5366153916450726")
        self.assertEqual(
            weibo.parse_post("https://weibo.com/2/detail/5366153916450726"),
            "5366153916450726",
        )
        self.assertEqual(weibo.plain_text("<span>hello</span>&nbsp;world"), "hello world")
        with self.assertRaises(ValueError):
            weibo.parse_post("https://example.com/detail/123")

    def test_classify_visitor_and_success(self):
        empty = weibo.classify({
            "raw": json.dumps({"ok": 0, "msg": "no comments"}).encode(),
            "error": None,
        })
        self.assertIsNone(empty)
        challenge = weibo.classify({
            "raw": b"Sina Visitor System", "error": None,
        })
        self.assertEqual(challenge["code"], "VISITOR_CHALLENGE")
        login = weibo.classify({
            "raw": b'{"ok":-100,"msg":"login"}', "error": None,
        })
        self.assertEqual(login["code"], "NEED_LOGIN")

    def test_normalize_keeps_embedded_replies(self):
        row = {
            "id": 1, "bid": "B", "rootid": "1", "text": "<span>root</span>",
            "created_at": "now", "user": {"id": 7, "screen_name": "author"},
            "total_number": 1,
            "comments": [{
                "id": 2, "rootid": "1", "text": "child",
                "user": {"id": 8, "screen_name": "replier"},
            }],
        }
        item = weibo.normalize_comment(row, "5366")
        self.assertEqual(item["text"], "root")
        self.assertEqual(item["embedded_replies"][0]["text"], "child")


class BilibiliReplyExpansionTests(unittest.TestCase):
    def test_expand_replies_fetches_bounded_children(self):
        calls = []

        def fake_get(url, timeout):
            calls.append(url)
            if "/x/web-interface/view" in url:
                return {
                    "http_status": 200, "content_type": "application/json",
                    "json": {"code": 0, "data": {
                        "aid": 123, "bvid": "BV1yxX5BjEsB", "title": "fixture",
                        "stat": {"reply": 2},
                    }}, "raw_text": None, "error": None,
                }
            if "/x/v2/reply/reply" in url:
                return {
                    "http_status": 200, "content_type": "application/json",
                    "json": {"code": 0, "data": {"replies": [{
                        "rpid": 10, "root": 9, "parent": 9, "ctime": 0,
                        "member": {"mid": 8, "uname": "child"},
                        "content": {"message": "nested"},
                    }]}}, "raw_text": None, "error": None,
                }
            return {
                "http_status": 200, "content_type": "application/json",
                "json": {"code": 0, "data": {
                    "replies": [{
                        "rpid": 9, "root": 0, "parent": 0, "rcount": 1,
                        "ctime": 0, "member": {"mid": 7, "uname": "root"},
                        "content": {"message": "body"}, "replies": [],
                    }],
                    "page": {"is_end": True},
                }}, "raw_text": None, "error": None,
            }

        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "bili"
            with mock.patch.object(bili, "api_get", side_effect=fake_get):
                code = bili.main([
                    "--input", "BV1yxX5BjEsB",
                    "--output-dir", str(output),
                    "--expand-replies",
                    "--reply-limit", "10",
                ])
            self.assertEqual(code, 0)
            report = json.loads(
                (output / "bilibili-comments-result.json").read_text(encoding="utf-8")
            )
            self.assertEqual(report["expanded_reply_roots"], 1)
            self.assertEqual(
                report["items"][0]["expanded_replies"][0]["text"], "nested"
            )
        self.assertTrue(any("/x/v2/reply/reply" in url for url in calls))


class RedditAndTumblrTests(unittest.TestCase):
    def test_reddit_challenge_and_url_validation(self):
        self.assertEqual(
            reddit.classify(200, "You've been blocked by network security js_challenge"),
            {"code": "NETWORK_SECURITY_CHALLENGE"},
        )
        self.assertEqual(
            reddit.classify(429, "{}"), {"code": "RATE_LIMITED"}
        )
        self.assertEqual(
            reddit.canonical_url(
                "https://old.reddit.com/r/test/comments/abc/fixture/"
            ),
            "https://www.reddit.com/r/test/comments/abc/fixture/",
        )
        with self.assertRaises(ValueError):
            reddit.canonical_url(
                "https://www.reddit.com/r/test/comments/abc/fixture/.json"
            )

    def test_tumblr_rss_cli_writes_receipt_and_posts(self):
        xml = """<?xml version="1.0"?><rss version="2.0"><channel>
        <title>Fixture blog</title>
        <item><title>Post</title><link>https://fixture.tumblr.com/post/123</link>
        <guid>https://fixture.tumblr.com/post/123</guid>
        <pubDate>Mon, 16 Nov 2026 00:00:00 +0000</pubDate>
        <description><![CDATA[<p>Visible body</p>]]></description>
        <category>fixture</category></item></channel></rss>"""
        result = tumblr.parse_tumblr_rss(xml, "https://fixture.tumblr.com/rss")
        self.assertEqual(result["returned_count"], 1)
        self.assertEqual(result["posts"][0]["text"], "Visible body")

        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "tumblr"
            with mock.patch.object(
                tumblr, "read_tumblr_public_rss",
                return_value={
                    "receipt": {"status": 200, "outcome": "content_read"},
                    "content": result, "complete": False,
                },
            ):
                code = tumblr.main([
                    "--blog", "fixture", "--output-dir", str(output),
                ])
            self.assertEqual(code, 0)
            report = json.loads(
                (output / "tumblr-rss-result.json").read_text(encoding="utf-8")
            )
            self.assertEqual(report["status"], "ok")
            self.assertEqual(report["returned_count"], 1)
            self.assertTrue((output / "tumblr-rss-receipt.json").is_file())


if __name__ == "__main__":
    unittest.main()
