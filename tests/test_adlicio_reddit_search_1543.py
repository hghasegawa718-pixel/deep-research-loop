"""Offline checks for anonymous Adlicio Reddit comment search (1.5.43)."""
import json, sys, unittest
from pathlib import Path
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import research_adlicio_reddit_search as A


class AdlicioRedditSearchTests(unittest.TestCase):
    def test_search_request_and_bounded_result(self):
        seen = {}
        def fetch(payload):
            seen.update(payload)
            return 200, json.dumps({"ok": True, "result": {
                "keyword": payload["keyword"], "scope": payload["scope"],
                "matches": [{"id": "t1", "body": "hello"}]}})
        result = A.request("AI safety", "subreddit", "ArtificialInteligence", fetch)
        self.assertEqual(seen, {"keyword": "AI safety", "scope": "subreddit",
                                "target": "ArtificialInteligence"})
        self.assertEqual(result["matches_returned"], 1)
        self.assertEqual(result["status"], "ok")

    def test_target_validation_and_rate_limit(self):
        self.assertEqual(A.request("x", "post", "", lambda _: (200, "{}"))["error"],
                         "target_required_for_scope")
        result = A.request("x", "all", "", lambda _: (
            429, '{"ok":false,"code":"rate_limited","retryAfterMs":1000}'))
        self.assertEqual(result["error"], "adlicio_rate_limited")
        self.assertEqual(result["retry_after_ms"], 1000)
