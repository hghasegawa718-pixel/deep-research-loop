"""Offline regression checks for 1.4.8 public-route breakthroughs."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import research_tumblr_post as tp  # noqa: E402
import research_x_public as xpub  # noqa: E402
import research_weibo_comments as wc  # noqa: E402


def html_with_state(obj, post_id="832577330595643392"):
    state = {"PeeprRoute": {"initialTimeline": {"objects": [obj]}}}
    payload = json.dumps(state, ensure_ascii=False)
    return (
        "<!DOCTYPE html><html><head><title>Public post</title></head><body>"
        f'<script type="application/json" id="___INITIAL_STATE___">{payload}</script>'
        "</body></html>"
    ).encode("utf-8")


POST_OBJECT = {
    "idString": "832577330595643392",
    "blogName": "staff",
    "postUrl": "https://staff.tumblr.com/post/832577330595643392",
    "canonicalUrl": "https://www.tumblr.com/safety/832558375726366720/slug",
    "date": "2026-11-06 23:26:56 GMT",
    "timestamp": 1794007616,
    "tags": ["tumblr"],
    "summary": "AO3 is down: a few safety tips",
    "noteCount": 24681,
    "likeCount": 21226,
    "reblogCount": 3198,
    "replyCount": 257,
    "content": [{"type": "text", "text": "First paragraph. "},
                {"type": "text", "text": "Second paragraph."}],
    "trail": [{"blogName": "safety", "content": [
        {"type": "text", "text": "Original reblogged text."}
    ]}],
}


class TumblrSSRTests(unittest.TestCase):
    def response(self, body, status=200):
        return {"url": "https://www.tumblr.com/staff/832577330595643392",
                "final_url": "https://www.tumblr.com/staff/832577330595643392",
                "http_status": status, "content_type": "text/html; charset=utf-8",
                "raw": body, "truncated": False, "error": None}

    def test_parse_bare_post_with_blog_override(self):
        parsed = tp.parse_post_url("https://www.tumblr.com/post/832577330595643392", "staff")
        self.assertEqual(parsed, {"blog": "staff", "post_id": "832577330595643392"})

    def test_ssr_reads_body_metrics_and_trail(self):
        with tempfile.TemporaryDirectory() as td:
            args = mock.Mock(url="https://www.tumblr.com/post/832577330595643392",
                             blog="staff", output_dir=td, proxy=None, timeout=25)
            with mock.patch.object(tp, "fetch_page", return_value=self.response(html_with_state(POST_OBJECT))):
                code = tp.run(args)
            self.assertEqual(code, 0)
            result = json.loads((Path(td) / "tumblr-post-result.json").read_text(encoding="utf-8"))
            post = result["post"]
            self.assertEqual(post["title"], "AO3 is down: a few safety tips")
            self.assertIn("Second paragraph.", post["body_text"])
            self.assertEqual(post["metrics"]["notes"], 24681)
            self.assertEqual(post["body_source"], "post_content")
            self.assertEqual(post["reblog_trail"][0]["blog"], "safety")
            self.assertFalse(result["complete"])
            self.assertFalse(result["receipt"]["cookies_read"])
            self.assertNotIn("cookie", " ".join(f["relative_path"] for f in result["files"]).lower())

    def test_challenge_has_no_fabricated_body(self):
        challenge = b"<!DOCTYPE html><html><body>Checking your browser</body></html>"
        with tempfile.TemporaryDirectory() as td:
            args = mock.Mock(url="https://www.tumblr.com/post/832577330595643392",
                             blog="staff", output_dir=td, proxy=None, timeout=25)
            with mock.patch.object(tp, "fetch_page", return_value=self.response(challenge)):
                code = tp.run(args)
            self.assertEqual(code, 2)
            result = json.loads((Path(td) / "tumblr-post-result.json").read_text(encoding="utf-8"))
            self.assertIsNone(result["post"])
            self.assertEqual(result["receipt"]["attempts"][-1]["classification"],
                             "human_verification_challenge")


class XSyndicationTests(unittest.TestCase):
    PAYLOAD = {
        "id_str": "2122404409292337592", "text": "Who can be a NASA astronaut?",
        "created_at": "2026-11-16T19:00:18.000Z", "lang": "en",
        "favorite_count": 1311, "conversation_count": 139,
        "user": {"screen_name": "NASA", "name": "NASA", "verified_type": "Government"},
        "entities": {"urls": [{"expanded_url": "https://go.nasa.gov/astro2026",
                               "display_url": "go.nasa.gov/astro2026"}]},
        "mediaDetails": [{"type": "video"}],
    }

    def run_adapter(self, extra):
        temp = tempfile.TemporaryDirectory()
        output = Path(temp.name) / "x"
        response = {"url": "https://cdn.syndication.twimg.com/tweet-result",
                    "http_status": 200, "content_type": "application/json",
                    "raw": json.dumps(self.PAYLOAD).encode("utf-8"), "error": None}
        try:
            with mock.patch.object(xpub, "fetch", return_value=response) as fetch:
                code = xpub.main(["--output-dir", str(output)] + extra)
            report = json.loads((output / "x-public-result.json").read_text(encoding="utf-8"))
            return code, report, fetch
        finally:
            temp.cleanup()

    def test_single_post_shape(self):
        code, report, fetch = self.run_adapter([
            "--mode", "syndication", "--post-id", "2122404409292337592"])
        self.assertEqual(code, 0)
        self.assertEqual(report["status_item"]["text"], "Who can be a NASA astronaut?")
        self.assertEqual(report["author"]["screen_name"], "NASA")
        self.assertEqual(report["status_item"]["metrics"]["replies"], 139)
        self.assertEqual(report["status_item"]["media_count"], 1)
        self.assertIn("token=abc", fetch.call_args[0][0])

    def test_proxy_is_declared_in_receipt(self):
        code, report, fetch = self.run_adapter([
            "--mode", "syndication", "--post-id", "2122404409292337592",
            "--proxy", "http://127.0.0.1:7890"])
        self.assertEqual(code, 0)
        self.assertTrue(report["proxy_used"])
        self.assertTrue(report["receipt"]["proxy_used"])
        self.assertEqual(fetch.call_args[0][2], "http://127.0.0.1:7890")


class WeiboLegacyTests(unittest.TestCase):
    def reply(self, payload):
        return {"http_status": 200, "content_type": "application/json",
                "raw": json.dumps(payload, ensure_ascii=False).encode("utf-8"), "error": None}

    def test_legacy_pages_dedupe_and_classify(self):
        hot = {"ok": 1, "data": {"data": [
            {"id": 1, "text": "hot root", "user": {"screen_name": "a"}}],
            "total_number": 50, "max_id": 0}}
        legacy1 = {"ok": 1, "data": {"data": [
            {"id": 1, "text": "hot root", "user": {"screen_name": "a"}},
            {"id": 2, "text": "legacy second", "user": {"screen_name": "b"}}],
            "total_number": 50}}
        legacy2 = {"ok": -100, "msg": "login required"}
        responses = [self.reply(hot), self.reply(legacy1), self.reply(legacy2)]
        with tempfile.TemporaryDirectory() as td:
            def fake_fetch(url, opener, timeout, data=None):
                if "hotflow" in url:
                    return responses[0]
                if "page=1" in url:
                    return responses[1]
                return responses[2]
            with mock.patch.object(wc, "fetch", side_effect=fake_fetch):
                code = wc.main(["--post", "123", "--output-dir", td,
                                "--legacy-pages", "2", "--ajax-pages", "0"])
            self.assertEqual(code, 0)
            result = json.loads((Path(td) / "weibo-comments-result.json").read_text(encoding="utf-8"))
            self.assertEqual([item["id"] for item in result["items"]], ["1", "2"])
            self.assertEqual(result["legacy_error"]["code"], "NEED_LOGIN")
            self.assertEqual(result["legacy_pages"][0]["error"], None)
            self.assertIn("sample, not a complete tree", " ".join(result["limitations"]))


if __name__ == "__main__":
    unittest.main()
