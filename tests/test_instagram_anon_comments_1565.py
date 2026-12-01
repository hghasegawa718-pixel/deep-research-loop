"""Offline checks for the anonymous Instagram Relay pagination adapter (1.5.65)."""
import sys, tempfile, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_instagram_anon_comments as ig  # noqa: E402


def summary(stop="CURSOR_EXHAUSTED", pages=2, comments=3):
    return {
        "schema": "insta-anon-pagination-v1", "status": "ok",
        "shortcode": "ABC123", "media_id": "4024683550010689253",
        "friendly": "PolarisLoggedOutDesktopWWWPostCommentsPaginationQuery",
        "doc_id": "29066632289630283", "stop_reason": stop,
        "ssr_comments": [{"pk": "1"}],
        "pages": [{"index": i, "status": 200, "raw_file": f"raw/page-{i}.json",
                   "bytes": 100, "edges": 2, "added": 2, "total_unique": (i+1)*2,
                   "has_next_page": i < pages-1, "error_code": None} for i in range(pages)],
        "comments": [{"pk": str(i), "text": f"c{i}", "author": "u"} for i in range(comments)],
        "no_user_login": True, "no_token_persisted": True, "complete": False,
    }


class InstagramAnonTests(unittest.TestCase):
    def test_url_validation(self):
        self.assertEqual(ig.URL_RE.match("https://www.instagram.com/p/ABC123/").group(1), "ABC123")
        self.assertEqual(ig.URL_RE.match("https://instagram.com/reel/XYZ/").group(1), "XYZ")
        self.assertIsNone(ig.URL_RE.match("https://example.com/p/ABC123/"))

    def test_receipt_marks_bounded_and_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "raw").mkdir()
            (out / "raw" / "page-000.json").write_text("{}", encoding="utf-8")
            r = ig.build_receipt(summary(), "https://www.instagram.com/p/ABC123/", out,
                                 "http://127.0.0.1:7890", 200)
            self.assertEqual(r["status"], "ok")
            self.assertEqual(r["comments_returned"], 3)
            self.assertEqual(r["pages_requested"], 2)
            self.assertEqual(r["stop_reason"], "CURSOR_EXHAUSTED")
            self.assertFalse(r["complete"])
            self.assertTrue(r["no_user_login"])
            self.assertFalse(r["credential_values_persisted"])
            self.assertEqual(r["unique_comment_ids"], 3)
            self.assertEqual(r["files"][0]["relative_path"], "raw/page-000.json")

    def test_error_stop_is_recorded(self):
        with tempfile.TemporaryDirectory() as tmp:
            s = summary(stop="GRAPHQL_ERROR", pages=1, comments=0)
            s["pages"][0]["error_code"] = 1675002
            r = ig.build_receipt(s, "https://www.instagram.com/p/ABC123/", Path(tmp), None, 200)
            self.assertEqual(r["status"], "failed")
            self.assertEqual(r["pages"][0]["error_code"], 1675002)
            self.assertFalse(r["complete"])

    def test_missing_summary_reason_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            s = {"schema": "insta-anon-pagination-v1", "status": "failed",
                 "reason": "NO_SSR_CURSOR", "shortcode": "ABC123", "pages": [], "comments": []}
            r = ig.build_receipt(s, "https://www.instagram.com/p/ABC123/", Path(tmp), None, 5)
            self.assertEqual(r["status"], "failed")
            self.assertEqual(r["reason"], "NO_SSR_CURSOR")


if __name__ == "__main__":
    unittest.main()
