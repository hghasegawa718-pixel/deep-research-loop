"""Offline regression for anonymous XHS expanded reply capture."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_xhs_browser as xb  # noqa: E402


class XhsExpandTests(unittest.TestCase):
    def test_all_show_more_controls_are_clicked_in_ephemeral_context(self):
        captured = {}
        before = {"roots": [{"id": "1", "text": "root", "replies": []}],
                  "root_count": 1, "reply_count": 0, "login_wall": False}
        after = {"roots": [{"id": "1", "text": "root", "replies": [
                    {"id": "2", "text": "child"}]}],
                 "root_count": 1, "reply_count": 1, "login_wall": False}

        def fake_run(cmd, **kwargs):
            task = json.loads(kwargs["input"])
            captured["task"] = task
            values = {action.get("label"): json.dumps(action_value)
                      for action, action_value in zip(
                          [a for a in task["actions"] if a.get("label")],
                          [before, {"attempts": []}, after, {"roots": 1, "replies": 1, "hints": []}])}
            payload = json.dumps({"ok": True, "title": "note", "url": "https://www.xiaohongshu.com/explore/x",
                                  "results": [{"label": k, "value": v} for k, v in values.items()]})
            return mock.Mock(stdout=payload, stderr="")

        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(xb, "_node_exe", return_value="node"), \
                 mock.patch.object(xb, "_node_modules", return_value=Path(td)), \
                 mock.patch.object(xb, "_cloak_exe", return_value=Path(td) / "chrome.exe"), \
                 mock.patch.object(xb.subprocess, "run", side_effect=fake_run):
                code = xb.main(["--url", "https://www.xiaohongshu.com/explore/abc?xsec_token=T",
                                "--output-dir", td, "--try-expand", "--expand-clicks", "7"])
            self.assertEqual(code, 0)
            result = json.loads((Path(td) / "xhs-browser-result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["reply_count"], 1)
        self.assertEqual(result["comments"][0]["replies"][0]["text"], "child")
        labels = [action.get("label") for action in captured["task"]["actions"]]
        self.assertIn("after_extract", labels)
        expand = next(a for a in captured["task"]["actions"] if a.get("label") == "expand")
        self.assertIn("maxClicks", expand["js"])
        self.assertIn(") (7)" if False else ")(7)", expand["js"])
        self.assertTrue(captured["task"]["persist"] is False)

    def test_extract_js_reads_sibling_reply_container(self):
        self.assertIn(".reply-container .comment-item-sub", xb.EXTRACT_JS)


if __name__ == "__main__":
    unittest.main()
