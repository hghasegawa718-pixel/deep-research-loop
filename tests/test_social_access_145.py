"""Offline checks for 1.4.5 social access fixes."""
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import research_public_browser as browser
import research_video_ytdlp as ytdlp


class XhsShareTokenTests(unittest.TestCase):
    def test_xsec_token_is_preserved(self):
        url = ("https://www.xiaohongshu.com/explore/6abef11b0000000014038499"
               "?xsec_token=ABO7ur-6wuMZIIPP9nLNWf5n-7zSGZem4spukJSzjOruc=&xsec_source=pc_feed")
        out = browser.canonical_url("xiaohongshu", url)
        from urllib.parse import parse_qs, urlsplit
        qs = parse_qs(urlsplit(out).query)
        self.assertEqual(qs["xsec_token"][0], "ABO7ur-6wuMZIIPP9nLNWf5n-7zSGZem4spukJSzjOruc=")
        self.assertEqual(qs["xsec_source"][0], "pc_feed")

    def test_other_platforms_still_strip_query(self):
        url = "https://www.tiktok.com/@tiktok/video/6718335390845095173?xsec_token=SECRET&foo=1"
        out = browser.canonical_url("tiktok", url)
        self.assertNotIn("xsec_token", out)
        self.assertNotIn("foo", out)

    def test_credentials_still_rejected(self):
        with self.assertRaises(ValueError):
            browser.canonical_url("xiaohongshu", "https://user:pw@www.xiaohongshu.com/explore/x")


class InstagramYtdlpTests(unittest.TestCase):
    def test_instagram_post_url(self):
        out = ytdlp.canonical_video_url("https://www.instagram.com/p/DMGZzB0i0h8/?igsh=abc")
        self.assertEqual(out, "https://www.instagram.com/p/DMGZzB0i0h8/")

    def test_instagram_reel_url(self):
        out = ytdlp.canonical_video_url("https://www.instagram.com/reel/DMGZpwXqmh6/")
        self.assertEqual(out, "https://www.instagram.com/reel/DMGZpwXqmh6/")

    def test_instagram_platform_detected(self):
        self.assertEqual(
            ytdlp.platform_for_video_url("https://www.instagram.com/p/DMGZzB0i0h8/"),
            "instagram",
        )

    def test_tiktok_platform_detected(self):
        self.assertEqual(
            ytdlp.platform_for_video_url("https://www.tiktok.com/@tiktok/video/6718335390845095173"),
            "tiktok",
        )

    def test_instagram_search_rejected(self):
        # Absolute temp dir: a relative "x" leaked an empty folder into the skill root
        # and made test_hygiene_3_1::test_no_stray_junk_at_skill_root fail on reruns.
        code = ytdlp.main(["--search-query", "cats", "--platform", "instagram",
                           "--output-dir", tempfile.mkdtemp()])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
