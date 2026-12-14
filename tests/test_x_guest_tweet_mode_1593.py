import importlib.util, json, sys, tempfile, unittest
from pathlib import Path
SCRIPT = (_paths.find_script(Path(__file__).resolve().parents[1] / "scripts", "research_x_guest_gql.py")).resolve()
spec = importlib.util.spec_from_file_location("research_x_guest_gql_tweet", SCRIPT)
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)

POST_ID = "2122750124543926515"

class FakeClient:
    guest_refreshes = 1
    tweet_result_hash_used = "mBvBWlQTokiFzvsbpVLiKQ"
    def tweet_result(self, post_id):
        assert post_id == POST_ID
        return ({
            "__typename": "Tweet", "rest_id": post_id,
            "legacy": {"full_text": "public body", "created_at": "Wed Nov 18 00:00:00 +0000 2026",
                       "reply_count": 4, "favorite_count": 9},
            "core": {"user_results": {"result": {"core": {"screen_name": "OpenAI"}}}},
        }, "raw-digest")

class XGuestTweetModeTests(unittest.TestCase):
    def test_relay_variables_are_present_without_credentials(self):
        self.assertEqual(len(mod.RELAY_INTERNAL), 9)
        self.assertTrue(all(key.startswith("__relay_internal__pv__") for key in mod.RELAY_INTERNAL))
        self.assertTrue(all(value is False for value in mod.RELAY_INTERNAL.values()))

    def test_tweet_mode_writes_bounded_single_object_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            args = mod.argparse.Namespace(mode="tweet", post_id=POST_ID, handle=None,
                                          output_dir=tmp, proxy=None, pages=20, count=20, timeout=30)
            self.assertEqual(mod.run(args, client=FakeClient()), 0)
            raw = (Path(tmp) / "x-guest-result.json").read_text(encoding="utf-8")
            data = json.loads(raw)
            self.assertEqual(data["mode"], "tweet")
            self.assertEqual(data["post_id"], POST_ID)
            self.assertEqual(data["tweet"]["author"], "OpenAI")
            self.assertEqual(data["tweet"]["metrics"]["replies"], 4)
            self.assertFalse(data["complete"])
            self.assertFalse(data["cookies_read"])
            self.assertFalse(data["credentials_persisted"])
            for forbidden in ("guest_token", "x-guest-token", "PUBLIC_BEARER", "Authorization"):
                self.assertNotIn(forbidden, raw)

    def test_normalize_x_web_tweet_shape(self):
        tweet = mod.normalize_tweet({
            "__typename": "Tweet", "rest_id": POST_ID,
            "details": {"full_text": "x-web body", "created_at_ms": 1763402400000},
            "counts": {"reply_count": 4, "favorite_count": 9},
            "views": {"count": 123},
            "core": {"user_results": {"result": {"core": {"screen_name": "OpenAI"}}}},
        })
        self.assertEqual(tweet["text"], "x-web body")
        self.assertEqual(tweet["metrics"], {"replies": 4, "reposts": None, "likes": 9, "views": 123})
        self.assertTrue(tweet["created_at"].startswith("2025-"))

    def test_bad_post_id_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            args = mod.argparse.Namespace(mode="tweet", post_id="abc", handle=None,
                                          output_dir=tmp, proxy=None, pages=20, count=20, timeout=30)
            with self.assertRaises(ValueError):
                mod.run(args, client=FakeClient())

if __name__ == "__main__":
    unittest.main()
