"""Offline checks for 1.4.5 yt-dlp metadata carousel handling."""
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import research_video_ytdlp as ytdlp


class MetadataCarouselTests(unittest.TestCase):
    def test_no_playlist_disabled_for_metadata_reads(self):
        # common_args keeps --no-playlist by default (download path)
        with_no_pl = ytdlp.common_args(None, 30, no_playlist=True)
        without = ytdlp.common_args(None, 30, no_playlist=False)
        self.assertIn("--no-playlist", with_no_pl)
        self.assertNotIn("--no-playlist", without)

    def test_instagram_and_tiktok_are_allowed_platforms(self):
        for host, expected in [
            ("https://www.instagram.com/p/DMGZzB0i0h8/", "instagram"),
            ("https://www.tiktok.com/@tiktok/video/6718335390845095173", "tiktok"),
        ]:
            self.assertEqual(ytdlp.platform_for_video_url(host), expected)
            self.assertIsNotNone(ytdlp.canonical_video_url(host))

    def test_ig_reel_and_tv_paths(self):
        for path in ("p", "reel", "tv"):
            out = ytdlp.canonical_video_url(f"https://www.instagram.com/{path}/ABCdef12345/")
            self.assertEqual(out, f"https://www.instagram.com/{path}/ABCdef12345/")


if __name__ == "__main__":
    unittest.main()
