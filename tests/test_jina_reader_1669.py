"""Offline checks for official Jina Reader endpoint failover."""
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_jina_reader as jr  # noqa: E402


class Response:
    status = 200

    def __init__(self, url, body):
        self.url = url
        self.body = body

    def geturl(self):
        return self.url

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class JinaReader1669(unittest.TestCase):
    def test_china_mirror_is_primary(self):
        self.assertEqual(jr.READER_ENDPOINTS[0], "https://r.jinaai.cn/")
        self.assertIn("https://r.jina.ai/", jr.READER_ENDPOINTS)

    def test_transport_failure_falls_back_once(self):
        opener = mock.Mock()
        opener.open.side_effect = [
            TimeoutError("timed out"),
            Response("https://r.jina.ai/https://example.com", b"body"),
        ]
        with mock.patch.object(jr, "build_opener", return_value=opener):
            got = jr.fetch_reader("https://example.com", None, 5)
        self.assertEqual(got["status"], "ok")
        self.assertEqual(got["reader"], "https://r.jina.ai/")
        self.assertEqual(got["endpoint_failover_attempts"], 1)
        self.assertEqual([row["reader"] for row in got["reader_attempts"]],
                         list(jr.READER_ENDPOINTS))
        self.assertEqual([call.args[0].full_url for call in opener.open.call_args_list], [
            "https://r.jinaai.cn/https://example.com",
            "https://r.jina.ai/https://example.com",
        ])

    def test_http_rejection_does_not_fail_over(self):
        opener = mock.Mock()
        opener.open.side_effect = urllib.error.HTTPError(
            "https://r.jinaai.cn/https://example.com", 429, "Too Many Requests", {}, None)
        with mock.patch.object(jr, "build_opener", return_value=opener):
            got = jr.fetch_reader("https://example.com", None, 5)
        self.assertEqual(got["status"], "failed")
        self.assertEqual(got["http_status"], 429)
        self.assertEqual(opener.open.call_count, 1)
        self.assertFalse(got["reader_attempts"][0]["endpoint_failover"])


if __name__ == "__main__":
    unittest.main()
