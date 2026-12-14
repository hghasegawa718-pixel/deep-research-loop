import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))


def load(name):
    spec = importlib.util.spec_from_file_location(name, _paths.find_script(SCRIPTS, name + ".py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


ig = load("research_instagram_public_posts")
xt = load("research_x_syndication_timeline")


class InstagramPublicPostsTests(unittest.TestCase):
    def test_username_and_canonical_signature(self):
        self.assertEqual(ig.username("@ysklimited"), "ysklimited")
        self.assertEqual(ig.username("https://www.instagram.com/ysklimited/"), "ysklimited")
        with self.assertRaises(ValueError):
            ig.username("https://example.com/x")
        self.assertEqual(ig.canonical("/p?b=2&a=1"), "/p?a=1&b=2")
        first = ig.signature("tok", "/p?a=1", "1000")
        second = ig.signature("tok", "/p?a=1", "1001")
        self.assertNotEqual(first, second)
        self.assertTrue(first.startswith("v=1;j=483;t=1000;p=tok;s="))

    def test_crawl_uses_next_cursor_and_never_persists_token(self):
        calls = []

        def fetch(url, headers):
            calls.append(url)
            if url.endswith("instagram-comment-viewer/"):
                return 200, '<div data-igw-pt="PT-SECRET"></div>'
            self.assertIn("X-IGW-Sig", headers)
            return 200, json.dumps({"data": [
                {"id": "1", "shortcode": "AAA", "caption": "hello", "comment_count": 3},
                {"id": "2", "shortcode": "BBB", "caption": "world", "comment_count": 1}],
                "has_more": True, "nextMaxId": "cursor-2"})

        result = ig.crawl("ysklimited", 12, 2, fetch)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(len(result["posts"]), 2)
        self.assertEqual(result["posts"][0]["url"], "https://www.instagram.com/p/AAA/")
        self.assertEqual(result["pages_read"], 2)
        self.assertNotIn("maxId=", calls[1])
        self.assertIn("maxId=cursor-2", calls[2])
        self.assertNotIn("PT-SECRET", json.dumps(result))


class XSyndicationTests(unittest.TestCase):
    def test_screen_name(self):
        self.assertEqual(xt.screen_name("https://x.com/OpenAI/status/1"), "OpenAI")
        self.assertEqual(xt.screen_name("@OpenAI"), "OpenAI")
        with self.assertRaises(ValueError):
            xt.screen_name("bad name!")

    def test_parse_next_data(self):
        data = {"props": {"pageProps": {"latest_tweet_id": "9", "timeline": {"entries": [
            {"type": "tweet", "content": {"tweet": {
                "id_str": "9", "full_text": "hello &amp; bye", "permalink": "/OpenAI/status/9",
                "user": {"screen_name": "OpenAI", "name": "OpenAI"}, "favorite_count": 4}}},
            {"type": "tweet", "content": {"tweet": {"id_str": "9", "full_text": "dup"}}},
            {"type": "other", "content": {}}]}}}}
        html = '<script id="__NEXT_DATA__" type="application/json">' + json.dumps(data) + '</script>'
        result = xt.parse_html(html)
        self.assertEqual(len(result["posts"]), 1)
        self.assertEqual(result["posts"][0]["text"], "hello & bye")
        self.assertEqual(result["posts"][0]["url"], "https://x.com/OpenAI/status/9")
        self.assertEqual(result["latest_tweet_id"], "9")

    def test_missing_next_data_is_explicit(self):
        self.assertEqual(xt.parse_html("<html></html>")["error"], "next_data_missing")


if __name__ == "__main__":
    unittest.main()

