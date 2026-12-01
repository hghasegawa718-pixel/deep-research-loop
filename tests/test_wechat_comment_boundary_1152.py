"""Offline checks for the WeChat article-comment boundary adapter (1.6.152)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_wechat_comment_boundary as wb  # noqa: E402

ARTICLE = (b"<html><script>var biz = 'Mzg5Mjc3MjA5Nw==' || '';"
           b"var appmsgid = '2247495239' || '';var idx = '1' || '';"
           b"comment_id: '4520446507472535553',"
           b"var preload_comment_list = '';session-leak-value</script></html>")
REPLY = json.dumps({"base_resp": {"ret": -3, "errmsg": "no session"},
                    "ret": -3, "errmsg": "no session"}).encode("utf-8")


def fetch_mock(url: str, referer: str, timeout: int, proxy: str | None) -> dict:
    raw = ARTICLE if url.startswith("https://mp.weixin.qq.com/s/") else REPLY
    return {"url": url, "http_status": 200, "raw": raw, "retrieved_at": "x",
            "raw_bytes": len(raw), "raw_sha256": wb.sha256(raw)}


class WechatCommentBoundaryTests(unittest.TestCase):
    def test_parse_proxy(self):
        self.assertEqual(wb.parse_proxy("127.0.0.1:7890"), "http://127.0.0.1:7890")
        with self.assertRaises(ValueError):
            wb.parse_proxy("http://user:pass@127.0.0.1:7890")

    def test_identifiers_from_public_article(self):
        ids = wb.identifiers(ARTICLE)
        self.assertEqual(ids["biz"], "Mzg5Mjc3MjA5Nw==")
        self.assertEqual(ids["appmsgid"], "2247495239")
        self.assertEqual(ids["comment_id"], "4520446507472535553")
        self.assertTrue(ids["preload_comment_list_present"])

    def test_collect_keeps_hashes_only(self):
        with tempfile.TemporaryDirectory() as td:
            output = Path(td) / "receipt"
            with mock.patch.object(wb, "fetch", side_effect=fetch_mock):
                result = wb.collect(wb.DEFAULT_URL, output, 5, None)
            self.assertFalse(result["available"])
            self.assertFalse(result["complete"])
            self.assertEqual(result["classification"], "wechat_article_comments_need_session")
            self.assertEqual(result["requests"], 6)
            self.assertEqual(result["comments_read"], 0)
            self.assertTrue(all(r["errmsg"] == "no session" for r in result["rows"]))
            names = sorted(p.name for p in output.iterdir())
            self.assertEqual(names, ["result.json"])
            self.assertNotIn("session-leak-value", (output / "result.json").read_text("utf-8"))
            self.assertEqual(len(result["article_sha256"]), 64)
            self.assertTrue(all("comment_id=" in r["url"] or "appmsgid=" in r["url"]
                                for r in result["rows"]))


if __name__ == "__main__":
    unittest.main()
