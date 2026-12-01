"""Offline tests for anonymous Weibo mobile search."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_weibo_search as ws  # noqa: E402


class WeiboSearchTests(unittest.TestCase):
    def test_extract_js_reads_article_cards(self):
        self.assertIn("article.weibo-main", ws.EXTRACT_JS)
        self.assertIn("article.weibo-main", ws.EXTRACT_JS)

    def test_cli_writes_structured_result(self):
        payload = {"url": "https://m.weibo.cn/search?q=x", "title": "x",
                   "items": [{"author": "u", "text": "body", "url": "https://m.weibo.cn/detail/1"}],
                   "count": 1}
        stdout = json.dumps({"ok": True, "url": payload["url"], "title": payload["title"],
                             "results": [{"label": "source:comprehensive", "value": json.dumps(payload)}, {"label": "topics", "value": "[]"}]})
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(ws, "cloak_exe", return_value=Path("chrome.exe")), \
                 mock.patch.object(ws, "node_modules", return_value=Path(td)), \
                 mock.patch.object(ws, "node_exe", return_value="node"), \
                 mock.patch.object(ws.subprocess, "run", return_value=mock.Mock(
                     stdout=stdout, stderr="", returncode=0)):
                code = ws.main(["--query", "x", "--output-dir", td, "--proxy", "http://p"])
            result = json.loads((Path(td) / "weibo-search-result.json").read_text(encoding="utf-8"))
            self.assertEqual(code, 0)
            self.assertEqual(result["status"], "native_results")
            self.assertEqual(result["items_returned"], 1)
            self.assertTrue(result["desktop_search_requires_login"])
            self.assertFalse(result["cookies_read"])
            self.assertFalse(result["profile_reused"])


if __name__ == "__main__":
    unittest.main()
