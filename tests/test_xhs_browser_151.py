"""Offline checks for the ephemeral Xiaohongshu browser reader."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_xhs_browser as xb  # noqa: E402


class XhsBrowserTests(unittest.TestCase):
    def test_extract_js_uses_public_dom_selectors(self):
        for token in [".comment-item", ".note-text", ".show-more", "登录查看全部评论内容"]:
            self.assertIn(token, xb.EXTRACT_JS)

    def test_task_uses_ephemeral_profile_and_proxy(self):
        captured = {}

        def fake_run(cmd, **kwargs):
            captured["task"] = json.loads(kwargs["input"])
            captured["env"] = kwargs["env"]
            payload = json.dumps({"ok": True, "title": "note", "url": "https://www.xiaohongshu.com/explore/x",
                                  "results": [{"label": "before", "value": json.dumps({
                                      "roots": [{"id": "1", "author": "u", "text": "hello"}],
                                      "root_count": 1, "reply_count": 0, "login_wall": True,
                                      "total_hint": "100", "title": "note",
                                      "url": "https://www.xiaohongshu.com/explore/x"})}]})
            return mock.Mock(stdout=payload, stderr="")

        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(xb, "_node_exe", return_value="node"), \
                 mock.patch.object(xb, "_node_modules", return_value=Path(td)), \
                 mock.patch.object(xb, "_cloak_exe", return_value=Path(td) / "chrome.exe"), \
                 mock.patch.object(xb.subprocess, "run", side_effect=fake_run):
                code = xb.main(["--url", "https://www.xiaohongshu.com/explore/abc?xsec_token=T",
                                "--proxy", "http://127.0.0.1:7890", "--output-dir", td])
            self.assertEqual(code, 0)
            task = captured["task"]
            self.assertFalse(task["persist"])
            self.assertNotIn("userDataDir", task)
            self.assertEqual(task["proxy"], "http://127.0.0.1:7890")
            self.assertNotIn("RESEARCH_PUBLIC_BROWSER_PROFILE", captured["env"])
            result = json.loads((Path(td) / "xhs-browser-result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["root_count"], 1)
            self.assertTrue(result["login_wall_visible"])
            self.assertFalse(result["cookies_read"])
            self.assertFalse(result["profile_reused"])

    def test_url_without_xsec_token_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(SystemExit):
                xb.main(["--url", "https://www.xiaohongshu.com/explore/abc",
                         "--output-dir", td])


if __name__ == "__main__":
    unittest.main()
