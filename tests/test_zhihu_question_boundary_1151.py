"""Offline checks for the Zhihu question-comment boundary adapter (1.6.151)."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_zhihu_question_comment_boundary as zq  # noqa: E402

SECRET = "session-value-must-not-be-saved"


def blocked(url: str, referer: str, timeout: int, proxy: str | None) -> dict:
    return {"url": url, "retrieved_at": "x", "http_status": 403,
            "raw_bytes": len(SECRET), "raw_sha256": zq.sha256(SECRET.encode()),
            "error": "HTTP 403", "read": 0}


class ZhihuQuestionBoundaryTests(unittest.TestCase):
    def test_question_id_and_proxy(self):
        self.assertEqual(zq.question_id(zq.DEFAULT_URL), "543841577")
        self.assertEqual(zq.question_id("123"), "123")
        with self.assertRaises(ValueError):
            zq.question_id("https://example.com/question/x")
        self.assertEqual(zq.parse_proxy("127.0.0.1:7890"), "http://127.0.0.1:7890")
        with self.assertRaises(ValueError):
            zq.parse_proxy("http://user:pass@127.0.0.1:7890")

    def test_endpoints_omit_offset(self):
        urls = zq.endpoints("123")
        self.assertEqual(len(urls), 5)
        self.assertTrue(all("offset=" not in u for u in urls))
        self.assertTrue(all("comment_v5" in u or "/comments?" in u for u in urls))

    def test_collect_keeps_metadata_only(self):
        with tempfile.TemporaryDirectory() as td:
            output = Path(td) / "receipt"
            with mock.patch.object(zq, "fetch", side_effect=blocked):
                result = zq.collect("543841577", output, 5, None)
            self.assertFalse(result["available"])
            self.assertFalse(result["complete"])
            self.assertEqual(result["classification"], "anonymous_question_comment_window_unreadable")
            self.assertEqual(result["requests"], 5)
            self.assertEqual(sorted(p.name for p in output.iterdir()), ["result.json"])
            self.assertNotIn(SECRET, (output / "result.json").read_text("utf-8"))
            self.assertEqual(len(result["rows"][0]["raw_sha256"]), 64)


if __name__ == "__main__":
    unittest.main()
