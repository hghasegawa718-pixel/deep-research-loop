"""Offline regression for bounded X search fallback chain."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_x_public as xp  # noqa: E402


class XFallbackTests(unittest.TestCase):
    def test_broaden_query_uses_one_shorter_candidate(self):
        self.assertEqual(xp.broaden_query("人工智能 医疗 诊断"), "人工智能")
        self.assertIsNone(xp.broaden_query("AI"))

    def test_index_miss_runs_public_index_with_bounded_candidates(self):
        base_fetch = xp.fetch

        def fake_fetch(url, *args, **kwargs):
            if "api.fxtwitter.com/2/search" in url:
                return {"url": url, "http_status": 404, "content_type": "application/json",
                        "raw": b'{"code":404,"results":[]}', "error": {"code": 404}}
            return base_fetch(url, *args, **kwargs)

        class Proc:
            returncode = 0

        def fake_run(cmd, **kwargs):
            out = Path(cmd[cmd.index("--output-dir") + 1])
            out.mkdir(parents=True, exist_ok=True)
            (out / "public-index-result.json").write_text(json.dumps({
                "status": "ok", "index_query": "site:x.com 人工智能",
                "candidates": [{"title": "post", "url": "https://x.com/u/status/1",
                                "published_at": "2026-01-01", "text": "body " * 200}]}),
                encoding="utf-8")
            return Proc()

        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(xp, "fetch", side_effect=fake_fetch), \
                 mock.patch.object(xp.subprocess, "run", side_effect=fake_run):
                code = xp.main(["--mode", "search", "--query", "人工智能 医疗 诊断",
                                "--output-dir", td])
            self.assertEqual(code, 0)
            result = json.loads((Path(td) / "x-public-result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "fallback_results")
        self.assertEqual(result["public_index_fallback"]["candidate_count"], 1)
        self.assertLessEqual(len(result["public_index_fallback"]["candidates"][0]["text_excerpt"]), 500)
        self.assertTrue(any("shorter" in row for row in result["limitations"]))


if __name__ == "__main__":
    unittest.main()
