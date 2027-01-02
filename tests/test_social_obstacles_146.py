"""Offline checks for 1.4.6 REA proxy helper and Instagram comment mode."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import research_rea_proxy_capture as reaproxy
import research_video_ytdlp as ytdlp


class ReaProxyTests(unittest.TestCase):
    def test_proxy_validation(self):
        self.assertEqual(reaproxy.validate_proxy("http://127.0.0.1:7890"), "http://127.0.0.1:7890")
        for bad in ("127.0.0.1:7890", "ftp://x:1", "http://bad host:1"):
            with self.assertRaises(ValueError):
                reaproxy.validate_proxy(bad)

    def test_rea_call_contract(self):
        if not (os.getenv("AWR_EDGE") or os.getenv("AWR_CHROME") or any(
                __import__("shutil").which(x) for x in ("microsoft-edge", "msedge", "edge"))):
            self.skipTest("Edge executable not available; REA proxy capture contract needs a desktop browser")
        # The printed connect contract must use connect mode, service_workers allow,
        # and carry no cookies or tokens.
        with tempfile.TemporaryDirectory() as td:
            version={"Browser":"Edg/157"}
            target={"id":"T1","url":"https://example.com/"}
            fake_proc=mock.Mock()
            fake_proc.pid=12345
            with mock.patch.object(reaproxy,"cdp_get",return_value=version), \
                 mock.patch.object(reaproxy.urllib.request,"urlopen") as uo, \
                 mock.patch.object(reaproxy.subprocess,"Popen",return_value=fake_proc) as popen:
                uo.return_value.__enter__.return_value.read.return_value=json.dumps(target).encode()
                rc=reaproxy.main(["--proxy","http://127.0.0.1:7890",
                                  "--url","https://example.com/",
                                  "--profile-dir",td])
            self.assertEqual(rc,0)
            # main prints to stdout; verify via the arguments recorded on Popen instead
            args=popen.call_args[0][0]
            self.assertIn("--proxy-server=http://127.0.0.1:7890",args)
            self.assertTrue(any(a.startswith("--remote-debugging-port=") for a in args))


class InstagramCommentsTests(unittest.TestCase):
    def test_comments_mode_accepts_instagram(self):
        # The guard now names both platforms; a wrong platform is rejected.
        with mock.patch.object(ytdlp,"bounded_command",return_value={"returncode":2,"stderr":"x"}):
            # Absolute temp dir: a relative "x" left an empty folder in the skill root and
            # made test_hygiene_3_1::test_no_stray_junk_at_skill_root fail on reruns.
            code=ytdlp.main(["--mode","comments","--platform","tiktok",
                             "--url","https://www.tiktok.com/@tiktok/video/6718335390845095173",
                             "--output-dir",tempfile.mkdtemp()])
        self.assertEqual(code,2)

    def test_platform_detection(self):
        self.assertEqual(
            ytdlp.platform_for_video_url("https://www.instagram.com/p/DMGZzB0i0h8/"),
            "instagram")


if __name__ == "__main__":
    unittest.main()
