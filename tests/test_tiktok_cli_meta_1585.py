"""Offline tests for the bundled anonymous TikTok metadata adapter."""
import argparse
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_tiktok_cli_meta as tm  # noqa: E402

import pytest  # noqa: E402


def _bundled_tt():
    try:
        return tm.bundled_binary()
    except (OSError, ValueError):
        return None


pytestmark = pytest.mark.skipif(_bundled_tt() is None,
                                reason="bundled tt CLI is not shipped for this host")


def args(output_dir, proxy=None):
    return argparse.Namespace(
        url="https://www.tiktok.com/@tiktok/video/7304809083817774382",
        output_dir=str(output_dir), proxy=proxy, timeout=25)


class TikTokCliMetaTests(unittest.TestCase):
    def test_bundled_binary_matches_recorded_digest(self):
        self.assertEqual(tm.digest(tm.bundled_binary().read_bytes()), tm.TOOL_SHA256)

    def test_target_parsing_is_bounded(self):
        self.assertEqual(tm.parse_target("7304809083817774382"),
                         "https://www.tiktok.com/video/7304809083817774382")
        with self.assertRaises(ValueError):
            tm.parse_target("https://example.com/video/7304809083817774382")
        with self.assertRaises(ValueError):
            tm.parse_target("https://u:p@www.tiktok.com/@a/video/7304809083817774382")

    def test_command_has_no_cookie_or_profile_inputs(self):
        command = tm.build_command(Path("tt.exe"), "https://www.tiktok.com/video/1",
                                   Path("data"), 25)
        joined = " ".join(command)
        self.assertIn("--no-cache", joined)
        self.assertIn("--user-agent", joined)
        for forbidden in ("cookie", "profile", "token", "login"):
            self.assertNotIn(forbidden, joined.lower())

    def test_exit_classification(self):
        self.assertEqual(tm.classify(0, b"[{}]"), ("ok", "video_record_read"))
        self.assertEqual(tm.classify(4, b""), ("walled", "site_waf_challenge"))
        self.assertEqual(tm.classify(6, b""), ("not_found", "public_video_not_found"))
        self.assertEqual(tm.classify(1, b""), ("failed", "empty_stdout"))

    def test_waf_receipt_is_recorded_without_retry(self):
        with tempfile.TemporaryDirectory() as td:
            failure = subprocess.CompletedProcess([], 4, b"[]", b"WAF challenge")
            with mock.patch.object(tm.subprocess, "run", return_value=failure) as call, mock.patch.object(tm, "_tikwm_detail", return_value=(None, b"", {"error": "mock"})):
                code = tm.run(args(td, "http://127.0.0.1:9"))
            self.assertEqual(code, 2)
            self.assertEqual(call.call_count, 2)
            self.assertEqual(call.call_args_list[0].args[0][1], "video")
            self.assertEqual(call.call_args_list[1].args[0][1], "raw")
            receipt = json.loads((Path(td) / "tiktok-cli-meta-result.json").read_text(encoding="utf-8"))
            self.assertEqual(receipt["status"], "walled")
            self.assertEqual(receipt["stop_reason"], "site_waf_challenge")
            self.assertFalse(receipt["complete"])
            self.assertTrue(receipt["proxy_used"])

    def test_successful_record_keeps_original_raw_bytes(self):
        raw = json.dumps([{"id": "7304809083817774382", "desc": "public text",
                           "comment_count": 2950, "play_count": 6900000}]).encode("utf-8")
        with tempfile.TemporaryDirectory() as td:
            done = subprocess.CompletedProcess([], 0, raw, b"")
            with mock.patch.object(tm.subprocess, "run", return_value=done):
                code = tm.run(args(td))
            self.assertEqual(code, 0)
            receipt = json.loads((Path(td) / "tiktok-cli-meta-result.json").read_text(encoding="utf-8"))
            self.assertEqual(receipt["video"]["id"], "7304809083817774382")
            self.assertEqual(receipt["raw_sha256"], tm.digest(raw))
            self.assertFalse(receipt["complete"])


if __name__ == "__main__":
    unittest.main()
