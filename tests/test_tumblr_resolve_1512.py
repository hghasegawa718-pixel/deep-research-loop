"""Offline tests for bare Tumblr post resolution through public index."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_tumblr_resolve as tr  # noqa: E402


class TumblrResolveTests(unittest.TestCase):
    def test_blog_from_canonical_item(self):
        item = {"url": "https://xinguozhi.tumblr.com/post/712667645961469952/slug",
                "author": "xinguozhi"}
        self.assertEqual(tr.blog_from_item(item, "712667645961469952"), "xinguozhi")
        self.assertIsNone(tr.blog_from_item({"url": "https://x/other"}, "712667645961469952"))

    def test_query_fallback_resolves_blog_and_reads_post(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            def fake_invoke(script, args):
                index = args.index("--output-dir")
                out = Path(args[index + 1])
                out.mkdir(parents=True, exist_ok=True)
                query = args[args.index("--query") + 1] if "--query" in args else ""
                items = ([{"url": "https://www.tumblr.com/xinguozhi/712667645961469952/slug",
                           "author": "xinguozhi"}] if query == "ai" else [])
                (out / "platform-search-result.json").write_text(json.dumps({
                    "result": {"items": items, "route": "tumblr-search-ssr"}}), encoding="utf-8")
                if script.name == "research_tumblr_post.py":
                    post_out = Path(args[args.index("--output-dir") + 1])
                    post_out.mkdir(parents=True, exist_ok=True)
                    (post_out / "tumblr-post-result.json").write_text(json.dumps({
                        "status": "ok", "route": "https://www.tumblr.com/xinguozhi/712667645961469952"}), encoding="utf-8")
                return {"returncode": 0, "stdout": "", "stderr": ""}
            with mock.patch.object(tr, "invoke", side_effect=fake_invoke):
                code = tr.main(["--url", "https://www.tumblr.com/post/712667645961469952",
                                "--query", "ai", "--output-dir", td])
            result = json.loads((root / "tumblr-resolve-result.json").read_text(encoding="utf-8"))
        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["resolved_blog"], "xinguozhi")
        self.assertEqual(len(result["searches"]), 2)
        self.assertFalse(result["cookies_read"])

    def test_no_blog_keeps_failed_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            def fake_invoke(script, args):
                out = Path(args[args.index("--output-dir") + 1])
                out.mkdir(parents=True, exist_ok=True)
                (out / "platform-search-result.json").write_text(
                    json.dumps({"result": {"items": []}}), encoding="utf-8")
                return {"returncode": 0, "stdout": "", "stderr": ""}
            with mock.patch.object(tr, "invoke", side_effect=fake_invoke):
                code = tr.main(["--post-id", "712667645961469952", "--output-dir", td])
            result = json.loads((Path(td) / "tumblr-resolve-result.json").read_text(encoding="utf-8"))
        self.assertEqual(code, 2)
        self.assertEqual(result["error"], "blog_not_found_in_public_index")


if __name__ == "__main__":
    unittest.main()
