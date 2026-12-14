import importlib.util, json, sys, tempfile, unittest
from pathlib import Path
SCRIPT = (_paths.find_script(Path(__file__).resolve().parents[1] / "scripts", "research_x_guest_gql.py")).resolve()
spec = importlib.util.spec_from_file_location("research_x_guest_gql", SCRIPT)
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)


def tweet(identifier):
    return {"tweet_results": {"result": {
        "__typename": "Tweet",
        "rest_id": identifier,
        "legacy": {"full_text": "body " + identifier, "created_at": "Wed Nov 18 00:00:00 +0000 2026",
                   "reply_count": 1, "retweet_count": 2, "favorite_count": 3},
        "core": {"user_results": {"result": {"core": {"screen_name": "OpenAI"}}}},
    }}}


def timeline(cursor=None):
    entries = [{"content": {"__typename": "TimelineTimelineItem", **tweet("t1")}}]
    if cursor:
        entries.append({"content": {"__typename": "TimelineTimelineCursor", "cursorType": "Bottom", "value": cursor}})
    return {"instructions": [{"type": "TimelineAddEntries", "entries": entries}]}


class FakeGuestClient:
    guest_refreshes = 0
    user_hash_used = "user-hash"
    tweets_hash_used = "tweets-hash"

    def user_by_screen_name(self, handle):
        return {"rest_id": "4398626122", "core": {"screen_name": handle, "name": "OpenAI"},
                "legacy": {"followers_count": 100, "statuses_count": 5}}, "user-digest"

    def user_tweets(self, user_id, count=20, cursor=None):
        return timeline("next" if cursor is None else None), "raw-" + str(cursor)


class XGuestGqlTests(unittest.TestCase):
    def test_cursor_extraction_accepts_bottom(self):
        self.assertEqual(mod.cursor_from_timeline(timeline("abc")), "abc")
        self.assertIsNone(mod.cursor_from_timeline(timeline()))

    def test_run_writes_bounded_evidence_without_credentials(self):
        with tempfile.TemporaryDirectory() as tmp:
            args = mod.argparse.Namespace(handle="@OpenAI", output_dir=tmp, proxy=None,
                                          pages=3, count=20, timeout=30, mode="timeline")
            self.assertEqual(mod.run(args, client=FakeGuestClient()), 0)
            raw = (Path(tmp) / "x-guest-result.json").read_text(encoding="utf-8")
            data = json.loads(raw)
            self.assertEqual(data["status"], "ok")
            self.assertEqual(data["unique_tweets"], 1)
            self.assertEqual(data["pages"], 2)
            self.assertFalse(data["cookies_read"])
            self.assertFalse(data["credentials_persisted"])
            self.assertFalse(data["complete"])
            self.assertEqual(data["user"]["id"], "4398626122")
            for forbidden in ("guest_token", "x-guest-token", "PUBLIC_BEARER", "Authorization"):
                self.assertNotIn(forbidden, raw)

    def test_clean_handle(self):
        self.assertEqual(mod.clean_handle("@OpenAI"), "OpenAI")
        with self.assertRaises(ValueError):
            mod.clean_handle("bad!!")


if __name__ == "__main__":
    unittest.main()
