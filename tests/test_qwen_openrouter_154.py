"""Offline checks for the Qwen-via-OpenRouter writer adapter."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_qwen_openrouter as qo  # noqa: E402


class QwenOpenRouterTests(unittest.TestCase):
    def test_model_must_be_qwen(self):
        qo.validate_model("qwen/qwen3.7-flash")
        with self.assertRaises(ValueError):
            qo.validate_model("openai/gpt-4o")

    def test_plan_mode_never_uses_network_or_key(self):
        with tempfile.TemporaryDirectory() as td:
            prompt = Path(td) / "prompt.txt"
            prompt.write_text("完整长文提示词", encoding="utf-8")
            with mock.patch.object(qo, "post", side_effect=AssertionError("network in plan")):
                code = qo.main(["--prompt", str(prompt), "--output-dir", str(Path(td) / "out")])
            self.assertEqual(code, 0)
            result = json.loads((Path(td) / "out" / "qwen-openrouter-result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "planned")
            self.assertFalse(result["credential_in_package"])
            self.assertEqual(result["request"]["prompt_bytes"], len("完整长文提示词".encode("utf-8")))

    def test_send_saves_public_reply_and_never_writes_key(self):
        def fake_post(url, payload, key, timeout):
            self.assertEqual(key, "test-secret-key")
            body = {"model": "qwen/qwen3.7-flash", "provider": "Alibaba",
                    "choices": [{"message": {"content": "真实 Qwen 正文"}, "finish_reason": "stop"}],
                    "usage": {"cost": 0.00001}}
            return {"http_status": 200, "raw": json.dumps(body).encode("utf-8"),
                    "sha256": "x", "error": None}
        with tempfile.TemporaryDirectory() as td:
            prompt = Path(td) / "prompt.txt"
            prompt.write_text("完整长文提示词", encoding="utf-8")
            out = Path(td) / "out"
            with mock.patch.dict("os.environ", {qo.KEY_ENV: "test-secret-key"}):
                with mock.patch.object(qo, "post", side_effect=fake_post):
                    code = qo.main(["--prompt", str(prompt), "--output-dir", str(out), "--send"])
            self.assertEqual(code, 0)
            result = json.loads((out / "qwen-openrouter-result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "ok")
            self.assertEqual(result["served_provider"], "Alibaba")
            self.assertEqual((out / "qwen-public-reply.txt").read_text(encoding="utf-8"), "真实 Qwen 正文")
            self.assertFalse(any("test-secret-key" in p.read_text(encoding="utf-8", errors="replace")
                                 for p in out.glob("*.json")))

    def test_send_requires_key(self):
        with tempfile.TemporaryDirectory() as td:
            prompt = Path(td) / "prompt.txt"
            prompt.write_text("x", encoding="utf-8")
            with mock.patch.dict("os.environ", {}, clear=True):
                code = qo.main(["--prompt", str(prompt), "--output-dir", str(Path(td) / "out"), "--send"])
            result = json.loads((Path(td) / "out" / "qwen-openrouter-result.json").read_text(encoding="utf-8"))
            self.assertEqual(code, 2)
            self.assertEqual(result["error"], "api_key_missing")


if __name__ == "__main__":
    unittest.main()
