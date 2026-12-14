"""Offline checks for 1.4.7 XHS guest adapter and Instagram arg fix."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import research_xhs_api as xapi
import research_video_ytdlp as ytdlp


class XhsApiTests(unittest.TestCase):
    def test_error_classification(self):
        class NeedVerifyError(Exception):
            pass
        class IpBlockedError(Exception):
            pass
        class XhsApiError(Exception):
            def __init__(self, code=None):
                super().__init__("api error")
                self.code = code
        self.assertEqual(xapi.classify_error(NeedVerifyError()), ("captcha_required", "platform_captcha_boundary"))
        self.assertEqual(xapi.classify_error(IpBlockedError()), ("ip_risk", "platform_ip_boundary"))
        self.assertEqual(xapi.classify_error(XhsApiError(300012)), ("ip_risk", "platform_ip_boundary"))
        self.assertEqual(xapi.classify_error(XhsApiError(300015)), ("signature_rejected", "signing_boundary"))
        self.assertEqual(xapi.classify_error(Exception("no login -101")), ("session_required", "platform_login_boundary"))

    def test_no_user_cookie_claims(self):
        s = (_paths.find_script(SCRIPTS, "research_xhs_api.py")).read_text(encoding="utf-8")
        self.assertIn("generate_a1", s)
        self.assertIn("login_activate", s)
        self.assertIn("get_note_by_id", s)
        self.assertIn("get_all_comments", s)
        self.assertIn("get_sub_comments", s)
        self.assertIn("no user cookies", s)

    def test_bundled_wheels(self):
        wheels = HERE.parent / "assets" / "agent-reach" / "wheels"
        for name in ("xhshow-0.2.0-py3-none-any.whl", "xiaohongshu_cli-0.6.4-py3-none-any.whl", "pycryptodome-4.5.0-cp39-abi3-win_amd64.whl"):
            self.assertTrue((wheels / name).is_file(), name)
        sums = (HERE.parent / "assets" / "agent-reach" / "SHA256SUMS").read_text(encoding="utf-8")
        self.assertIn("wheels/xhshow-0.2.0-py3-none-any.whl", sums)
        self.assertIn("wheels/xiaohongshu_cli-0.6.4-py3-none-any.whl", sums)

    def test_guest_result_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            with mock.patch.object(xapi, "_load_clients", return_value=(None, None, ["simulated"])):
                rc = xapi.run(type("A", (), {"url": "https://www.xiaohongshu.com/explore/6abef11b0000000014038499", "mode": "tree", "output_dir": str(out), "proxy": "", "xsec_token": "", "timeout": 5, "delay": 0, "max_roots": 2, "sub_num": 10})())
            self.assertEqual(rc, 2)
            data = json.loads((out / "xhs-api-result.json").read_text(encoding="utf-8"))
            self.assertEqual(data["failure_category"], "runtime_unavailable")
            self.assertEqual(data["status"], "failed")
            self.assertIn("result_sha256", data)


class InstagramArgTests(unittest.TestCase):
    def test_no_instagram_comments_arg(self):
        s = (_paths.find_script(SCRIPTS, "research_video_ytdlp.py")).read_text(encoding="utf-8")
        self.assertNotIn("f\"instagram:comments={args.comment_limit}\"", s)
        self.assertIn("1675002", s)
        self.assertIn("app_id", s)


if __name__ == "__main__":
    unittest.main()
