import base64
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("research_youtube_comments_api", _paths.find_script(SCRIPTS, "research_youtube_comments_api.py"))
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)


def response(comment_id, parent=None, next_token="next-1", count="42"):
    entity = {
        "key": "key-" + comment_id,
        "properties": {"commentId": comment_id, "content": {"content": "body " + comment_id},
                       "publishedTime": "1 day ago", "replyLevel": 0 if parent else 1},
        "author": {"displayName": "@author", "channelId": "UC123"},
        "toolbar": {"likeCountNotliked": "3", "replyCount": "1"},
    }
    thread = {"commentThreadRenderer": {
        "commentViewModel": {"commentViewModel": {
            "commentKey": "key-" + comment_id,
            "toolbarStateKey": "key-" + comment_id,
            "commentId": comment_id,
        }},
        "replies": {"commentRepliesRenderer": {"contents": []}},
    }}
    items = [{"commentsHeaderRenderer": {
        "countText": {"runs": [{"text": count}, {"text": " Comments"}]},
        "sortMenu": {"sortFilterSubMenuRenderer": {"subMenuItems": [
            {"title": "Top", "serviceEndpoint": {"continuationCommand": {"token": "top-token"}}},
            {"title": "Newest", "serviceEndpoint": {"continuationCommand": {"token": "new-token"}}},
        ]}},
    }}, thread]
    if next_token:
        items.append({"continuationItemRenderer": {"continuationEndpoint": {
            "continuationCommand": {"token": next_token}}}})
    return {"frameworkUpdates": {"entityBatchUpdate": {"mutations": [
        {"entityKey": "key-" + comment_id, "payload": {"commentEntityPayload": entity}}
    ]}}, "onResponseReceivedEndpoints": [
        {"reloadContinuationItemsCommand": {"continuationItems": items}}
    ]}


class FakeClient:
    retry_count = 1

    def __init__(self):
        self.calls = []

    def watch_config(self, identifier):
        return {"api_key": "SECRET-KEY", "visitor_data": "SECRET-VISITOR", "client_version": "1.0"}

    def next(self, config, token):
        self.calls.append(token)
        if token == "next-1":
            return response("c2", next_token=None, count="42")
        return response("c1", next_token="next-1", count="42")


class YoutubeInnertubeTests(unittest.TestCase):
    def test_video_id_and_token(self):
        self.assertEqual(mod.video_id("https://www.youtube.com/watch?v=LF9sd-2jCoY"), "LF9sd-2jCoY")
        self.assertEqual(mod.video_id("https://youtu.be/LF9sd-2jCoY"), "LF9sd-2jCoY")
        self.assertIn("comments-section", base64.b64decode(mod.initial_token("LF9sd-2jCoY")).decode("utf-8"))
        with self.assertRaises(ValueError):
            mod.video_id("bad")

    def test_parse_page(self):
        comments, reply_jobs, meta = mod.parse_page(response("c1"), "LF9sd-2jCoY", None, 0)
        self.assertEqual(meta["header"]["comment_count_hint"], 42)
        self.assertEqual(meta["header"]["new_token"], "new-token")
        self.assertEqual(meta["next_token"], "next-1")
        self.assertEqual(comments[0]["id"], "c1")
        self.assertEqual(comments[0]["text"], "body c1")
        self.assertEqual(reply_jobs, [])

    def test_run_dedupes_and_hides_transient_values(self):
        args = SimpleNamespace(url=None, video_id="LF9sd-2jCoY", output_dir=None, proxy=None,
                               sort="top", pages=5, max_comments=100, max_reply_threads=5,
                               reply_pages=2, timeout=30, retries=1)
        with tempfile.TemporaryDirectory() as tmp:
            args.output_dir = tmp
            self.assertEqual(mod.run(args, client=FakeClient()), 0)
            raw = (Path(tmp) / "youtube-innertube-result.json").read_text(encoding="utf-8")
            data = json.loads(raw)
            self.assertEqual(data["unique_comments"], 2)
            self.assertEqual(data["comment_count_hint"], 42)
            self.assertFalse(data["complete"])
            for forbidden in ("SECRET-KEY", "SECRET-VISITOR", "visitorData", '"api_key"'):
                self.assertNotIn(forbidden, raw)
            self.assertEqual(mod.run(args, client=FakeClient()), 2)


if __name__ == "__main__":
    unittest.main()
