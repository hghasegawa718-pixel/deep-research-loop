"""Offline tests for Douyin anonymous video capture."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_douyin_video as dv  # noqa: E402


class DouyinVideoTests(unittest.TestCase):
    def test_choose_source_prefers_higher_bitrate(self):
        urls = ["https://a/x?br=100", "https://b/x?br=900", "https://c/x"]
        self.assertEqual(dv.choose_source(urls), "https://b/x?br=900")

    def test_cli_saves_video_and_marks_comments_login_gated(self):
        page = {"title": "Demo", "description": "desc", "sources": ["https://v/x?br=800"],
                "comment_login_required": True}
        stdout = json.dumps({"ok": True, "title": "Demo - 抖音",
                             "results": [{"label": "media", "value": json.dumps(page)}]})
        def fake_download(url, proxy, max_bytes, target):
            target.write_bytes(b"fake mp4")
            return {"status": "ok", "http_status": 206, "content_type": "video/mp4",
                    "bytes": len(b"fake mp4"), "declared": "8"}
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(dv, "cloak_exe", return_value=Path("chrome.exe")), \
                 mock.patch.object(dv, "node_modules", return_value=Path(td)), \
                 mock.patch.object(dv, "node_exe", return_value="node"), \
                 mock.patch.object(dv.subprocess, "run", return_value=mock.Mock(stdout=stdout, stderr="")), \
                 mock.patch.object(dv, "download", side_effect=fake_download):
                code = dv.main(["--url", "https://www.douyin.com/video/1",
                                "--output-dir", td, "--proxy", "http://p"])
            result = json.loads((Path(td) / "douyin-video-result.json").read_text(encoding="utf-8"))
            self.assertEqual(code, 0)
            self.assertEqual(result["status"], "ok")
            self.assertTrue(result["comments"]["login_required"])
            self.assertEqual(result["comments"]["items"], [])
            self.assertFalse(result["cookies_read"])
            self.assertEqual(result["media"]["bytes"], 8)


if __name__ == "__main__":
    unittest.main()
