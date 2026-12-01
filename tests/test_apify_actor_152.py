"""Offline checks for the licensed Apify actor adapter."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_apify_actor as aa  # noqa: E402


class ApifyActorTests(unittest.TestCase):
    def test_build_url_validates_actor(self):
        self.assertTrue(aa.build_url("zen-studio/douyin-comments-scraper", 300).startswith(
            "https://api.apify.com/v2/acts/zen-studio/douyin-comments-scraper/"))
        with self.assertRaises(ValueError):
            aa.build_url("../../etc/passwd", 300)

    def test_plan_mode_never_uses_network_or_token(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(aa, "post", side_effect=AssertionError("network in plan")):
                code = aa.main(["--actor", "owner/actor", "--payload-json", '{"x":1}',
                                "--output-dir", td])
            self.assertEqual(code, 0)
            result = json.loads((Path(td) / "apify-actor-result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "planned")
            self.assertFalse(result["token_present"])
            self.assertFalse(result["token_in_package"])

    def test_send_requires_token_and_never_persists_it(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict("os.environ", {}, clear=True):
                code = aa.main(["--actor", "owner/actor", "--payload-json", '{"x":1}',
                                "--output-dir", td, "--send"])
            result = json.loads((Path(td) / "apify-actor-result.json").read_text(encoding="utf-8"))
            self.assertEqual(code, 2)
            self.assertEqual(result["error"], "api_token_missing")
            self.assertFalse(any("secret" in p.read_text(encoding="utf-8", errors="replace")
                                 for p in Path(td).glob("*.json")))

    def test_send_saves_response_and_does_not_log_token(self):
        def fake_post(url, payload, token, timeout):
            self.assertEqual(token, "test-secret-token")
            return {"http_status": 200, "raw": b'[{"text":"hi"}]', "error": None}
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict("os.environ", {"APIFY_TOKEN": "test-secret-token"}):
                with mock.patch.object(aa, "post", side_effect=fake_post):
                    code = aa.main(["--actor", "owner/actor", "--payload-json", '{"x":1}',
                                    "--output-dir", td, "--send"])
            self.assertEqual(code, 0)
            result = json.loads((Path(td) / "apify-actor-result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "ok")
            self.assertFalse(any("test-secret-token" in p.read_text(encoding="utf-8", errors="replace")
                                 for p in Path(td).glob("*.json")))


    def test_build_url_accepts_apify_tilde_actor(self):
        url = aa.build_url("publicsignallabs~instagram-comments-replies", 300)
        self.assertTrue(url.startswith(
            "https://api.apify.com/v2/acts/publicsignallabs~instagram-comments-replies/"))
        with self.assertRaises(ValueError):
            aa.build_url("../../etc/passwd", 300)

if __name__ == "__main__":
    unittest.main()
