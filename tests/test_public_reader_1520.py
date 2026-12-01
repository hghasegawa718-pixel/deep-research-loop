"""Offline checks for the third-party public reader adapter."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_public_reader as pr  # noqa: E402


class PublicReaderTests(unittest.TestCase):
    def test_extract_keeps_visible_lines_and_reply_links(self):
        text = "\n".join([
            "Title: post", "URL Source: https://www.facebook.com/x",
            "[Log In](https://www.facebook.com/login)", "Comment",
            "A real public comment", "[Author](https://www.facebook.com/a)",
            "* [16w](https://x/?reply_comment_id=123)",
            "* [16w](https://x/?reply_comment_id=456)",
            "View 1 reply",
        ])
        got = pr.extract(text)
        self.assertIn("A real public comment", got["text_lines"])
        self.assertEqual(got["reply_link_ids"], ["123", "456"])
        self.assertFalse(got["complete"])
        self.assertNotIn("Log In", got["text_lines"])

    def test_fetch_uses_proxy_and_saves_no_credentials(self):
        class Response:
            status = 200
            def geturl(self):
                return "https://r.jinaai.cn/https://example.com/"
            def read(self):
                return "hello reader".encode()
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
        opener = mock.Mock()
        opener.open.return_value = Response()
        with mock.patch.object(pr, "build_opener", return_value=opener) as build:
            got = pr.fetch("https://example.com/", "http://127.0.0.1:7890", 10)
        build.assert_called_once_with("http://127.0.0.1:7890")
        self.assertEqual(got["text"], "hello reader")
        args, kwargs = opener.open.call_args
        self.assertEqual(args[0].full_url, "https://r.jinaai.cn/https://example.com/")
        self.assertNotIn("Authorization", args[0].headers)

    def test_run_rejects_non_http_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SystemExit):
                pr.run(mock.Mock(url="ftp://example.com", output_dir=tmp,
                                 proxy=None, timeout=10))


if __name__ == "__main__":
    unittest.main()
