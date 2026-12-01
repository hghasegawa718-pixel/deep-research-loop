"""Offline tests for bounded Facebook reply expansion (1.5.64)."""

import argparse
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_facebook_mobile_replies as fb  # noqa: E402


OBSERVATION = {
    "url": "https://www.facebook.com/NASA/posts/1?comment_id=103",
    "replies": [{"reply_id": "900", "parent": "103", "text": "Ada\nreply body\n16周"}],
    "roots": [{"id": "103", "text": "Root\nroot body\n16周"}],
    "text": "最相关\nRoot\nroot body\n16周\n查看 1 条回复\nAda\nreply body\n16周",
}


class FacebookReplyExpansionTests(unittest.TestCase):
    def test_expand_js_targets_visible_controls_and_marks_them(self):
        source = fb.expand_reply_js()
        self.assertIn("data-drl-fb-reply-expanded", source)
        self.assertIn("条回复", source)
        self.assertIn("repl(?:y|ies)", source)
        self.assertIn("querySelectorAll('a,div,span,button')", source)

    def test_run_includes_expansion_actions_and_receipt(self):
        labels = [
            {"label": "expand_0_0", "value": json.dumps({"matched": 2, "clicked": 2})},
            {"label": "expand_0_1", "value": json.dumps({"matched": 1, "clicked": 1})},
            {"label": "fb_0", "value": json.dumps(OBSERVATION)},
        ]
        proc = SimpleNamespace(stdout=json.dumps({"ok": True, "results": labels}), stderr="")
        args = argparse.Namespace(
            url="https://www.facebook.com/NASA/posts/1",
            comment_id=["103"], output_dir="unused", proxy=None,
            scrolls=1, expand_passes=2, no_expand=False, timeout=30,
        )
        with mock.patch.object(fb, "browser_runtime", return_value=("node", "mods", "browser")), \
             mock.patch.object(fb.subprocess, "run", return_value=proc) as runner:
            result = fb.run(args)
        task = json.loads(runner.call_args.kwargs["input"])
        task_labels = [row.get("label") for row in task["actions"]]
        self.assertIn("expand_0_0", task_labels)
        self.assertIn("expand_0_1", task_labels)
        self.assertEqual(result["reply_expansion"]["clicks"], 3)
        self.assertEqual(result["reply_expansion"]["passes"], 2)
        self.assertEqual(result["returned"]["replies"], 1)
        self.assertFalse(result["complete"])
        self.assertFalse(result["cookies_read"])
        self.assertFalse(result["profile_reused"])

    def test_no_expand_skips_expansion(self):
        proc = SimpleNamespace(stdout=json.dumps({"ok": True, "results": [
            {"label": "fb_0", "value": json.dumps(OBSERVATION)}]}), stderr="")
        args = argparse.Namespace(
            url="https://www.facebook.com/NASA/posts/1",
            comment_id=["103"], output_dir="unused", proxy=None,
            scrolls=1, expand_passes=2, no_expand=True, timeout=30,
        )
        with mock.patch.object(fb, "browser_runtime", return_value=("node", "mods", "browser")), \
             mock.patch.object(fb.subprocess, "run", return_value=proc) as runner:
            result = fb.run(args)
        task = json.loads(runner.call_args.kwargs["input"])
        self.assertFalse(any(str(row.get("label", "")).startswith("expand_") for row in task["actions"]))
        self.assertEqual(result["reply_expansion"]["clicks"], 0)
        self.assertEqual(result["reply_expansion"]["passes"], 0)


if __name__ == "__main__":
    unittest.main()
