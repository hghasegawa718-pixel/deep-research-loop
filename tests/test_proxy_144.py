"""Offline checks for 1.4.4 explicit proxy support on public read routes."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import research_public_text as rtext  # noqa: E402
import research_tumblr_public as tumblr  # noqa: E402


RSS = b'<?xml version="1.0"?><rss version="2.0"><channel><title>Blog</title><item><title>Post</title><link>https://staff.tumblr.com/post/1</link><guid>https://staff.tumblr.com/post/1</guid><description>Body</description></item></channel></rss>'


class FakeResponse:
    status = 200
    headers = {"Content-Type": "text/xml"}

    def read(self, n):
        return RSS[:n]

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class ProxyTests(unittest.TestCase):
    def test_proxy_url_validation(self):
        rtext.DENIED_FEEDS.clear()
        for bad in ("127.0.0.1:7890", "ftp://x:1", "socks5://x:1", "http://bad host:1"):
            with self.assertRaises(ValueError):
                rtext.read_tumblr_public_rss("staff", proxy=bad)
        good = "http://127.0.0.1:7890"
        with mock.patch.object(rtext.urllib.request, "build_opener") as opener:
            opener.return_value.open.return_value = FakeResponse()
            result = rtext.read_tumblr_public_rss("staff", proxy=good)
            self.assertEqual(result["receipt"]["proxy_used"], True)
            handlers = opener.call_args[0]
            self.assertTrue(any(isinstance(h, rtext.urllib.request.ProxyHandler) for h in handlers))
            proxy_handler = [h for h in handlers if isinstance(h, rtext.urllib.request.ProxyHandler)][0]
            self.assertEqual(proxy_handler.proxies["https"], good)

    def test_no_proxy_default(self):
        rtext.DENIED_FEEDS.clear()
        with mock.patch.object(rtext.urllib.request, "build_opener") as opener:
            opener.return_value.open.return_value = FakeResponse()
            result = rtext.read_tumblr_public_rss("staff")
            self.assertEqual(result["receipt"]["proxy_used"], False)
            handlers = opener.call_args[0]
            self.assertFalse(any(isinstance(h, rtext.urllib.request.ProxyHandler) for h in handlers))

    def test_cli_proxy_recorded_in_summary(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(tumblr, "read_tumblr_public_rss", return_value={
                "receipt": {"status": 200, "outcome": "content_read"},
                "content": {"returned_count": 1, "posts": []}, "complete": False,
            }):
                code = tumblr.main([
                    "--blog", "staff", "--proxy", "http://127.0.0.1:7890",
                    "--output-dir", td,
                ])
            self.assertEqual(code, 0)
            import json
            summary = json.loads((Path(td) / "tumblr-rss-result.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["proxy_used"], True)


if __name__ == "__main__":
    unittest.main()