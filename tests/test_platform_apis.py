import json
import sys
from pathlib import Path
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import research_bilibili_comments as bili
import research_community as community
import research_public_metadata as public_metadata
import research_runtime as runtime
import research_weibo_public as weibo


class PlatformApiTests(unittest.TestCase):
    def test_bilibili_ids_and_comment_shape(self):
        self.assertEqual(
            bili.parse_video_id("BV1yxX5BjEsB"),
            {"kind": "bvid", "value": "BV1yxX5BjEsB"},
        )
        self.assertEqual(
            bili.parse_video_id("https://www.bilibili.com/video/av123"),
            {"kind": "aid", "value": "123"},
        )
        reply = {
            "rpid": 9,
            "root": 0,
            "parent": 0,
            "like": 3,
            "rcount": 1,
            "ctime": 0,
            "member": {"uid": 7, "uname": "fixture"},
            "content": {"message": "body"},
            "replies": [{
                "rpid": 10,
                "root": 9,
                "parent": 9,
                "like": 1,
                "rcount": 0,
                "ctime": 0,
                "member": {"uid": 8, "uname": "reply"},
                "content": {"message": "nested"},
                "replies": [],
            }],
        }
        item = bili.normalize_reply(reply)
        self.assertEqual(item["text"], "body")
        self.assertEqual(item["sub_replies"][0]["text"], "nested")

    def test_bilibili_comment_schema_matches_runtime(self):
        self.assertEqual(
            runtime.action_schema("bilibili_comments")["capability"],
            "web",
        )
        action = {
            "capability": "web",
            "kind": "bilibili_comments",
            "community_platforms": ["bilibili"],
            "payload": {
                "input": "BV1yxX5BjEsB",
                "output_dir": "task/bili-comments",
                "pages": 2,
                "limit": 20,
                "sort": "hot",
                "timeout": 30,
            },
        }
        self.assertTrue(community.valid_bilibili_comments(action))
        action["payload"]["pages"] = 11
        self.assertFalse(community.valid_bilibili_comments(action))

    def test_weibo_hot_search_shape_and_schema(self):
        item = weibo.normalized_item(
            {"word": "#fixture#", "num": 12, "rank": 1},
            1,
        )
        self.assertEqual(item["word"], "#fixture#")
        self.assertTrue(item["url"].startswith("https://s.weibo.com/weibo?"))
        action = {
            "capability": "web",
            "kind": "weibo_hot_search",
            "community_platforms": ["weibo"],
            "payload": {
                "output_dir": "task/weibo-hot",
                "limit": 30,
                "timeout": 30,
            },
        }
        self.assertTrue(community.valid_weibo_hot_search(action))

    def test_public_index_schema_is_site_selected(self):
        action = {
            "capability": "web",
            "kind": "public_index",
            "community_platforms": ["x"],
            "payload": {
                "platform": "x",
                "query": "OpenAI",
                "output_dir": "task/x-index",
                "limit": 5,
                "read_index": 0,
            },
        }
        self.assertTrue(community.valid_public_index(action))
        action["community_platforms"] = ["reddit"]
        action["payload"]["platform"] = "reddit"
        self.assertTrue(community.valid_public_index(action))
        action["community_platforms"] = ["instagram"]
        self.assertFalse(community.valid_public_index(action))

    def test_known_x_post_uses_public_syndication_without_cookies(self):
        canonical, identity = public_metadata.canonical_url(
            "x",
            "https://x.com/OpenAI/status/2122123437141553630?s=20",
        )
        self.assertEqual(
            canonical,
            "https://x.com/OpenAI/status/2122123437141553630",
        )
        payload = {
            "id_str": identity["id"],
            "text": "Public tweet text",
            "created_at": "2026-11-16T00:23:49.000Z",
            "lang": "en",
            "favorite_count": 10,
            "conversation_count": 3,
            "user": {
                "name": "OpenAI",
                "screen_name": "OpenAI",
                "verified_type": "Business",
            },
            "entities": {
                "urls": [{
                    "url": "https://t.co/example",
                    "expanded_url": "https://openai.com/example",
                }],
            },
        }
        raw = json.dumps(payload).encode()

        def fixture_fetch(url, timeout):
            self.assertIn("tweet-result", url)
            self.assertEqual(timeout, 30)
            return {
                "status": 200,
                "final_url": url,
                "content_type": "application/json",
                "raw": raw,
            }

        result, response = public_metadata.fetch_public_metadata(
            "x", canonical, identity, 30, fetch=fixture_fetch
        )
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["route"], "x_syndication_tweet_result")
        self.assertEqual(result["item"]["text"], "Public tweet text")
        self.assertEqual(
            result["item"]["published_metrics"]["advertised_conversation_count"],
            3,
        )
        self.assertEqual(response["raw"], raw)

    def test_public_metadata_schema_and_login_fallback_admission(self):
        action = {
            "capability": "web",
            "kind": "public_metadata",
            "community_platforms": ["x"],
            "payload": {
                "platform": "x",
                "url": "https://x.com/OpenAI/status/2122123437141553630",
                "output_dir": "task/x-metadata",
                "timeout": 30,
            },
        }
        self.assertTrue(community.valid_public_metadata(action))
        self.assertEqual(
            runtime.action_schema("public_metadata")["capability"],
            "web",
        )
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            database = runtime.Runtime(root / "runtime.sqlite")
            database.init("public fallback fixture", capabilities=["web"], roots=[root])
            database.gap("Q1", "Read a known public post")
            status = database.community_status()
            database.community_answer(
                status["run_id"],
                status["question_sha256"],
                status["prompt_id"],
                "accepted",
                platforms=["x"],
                answer_source="host_prompt",
            )
            database.community_access(
                status["run_id"],
                status["question_sha256"],
                status["prompt_id"],
                "x",
                "login_required",
            )
            dispatched_action = {
                "id": "A1",
                "gap": "Q1",
                "capability": "web",
                "strategy": "known-post public metadata",
                "target": "public X post",
                **action,
            }
            database.enqueue(dispatched_action)
            decision = community.admission(database.status(), action)
            dispatch = database.begin("A1")
        self.assertTrue(decision["allowed"])
        self.assertEqual(decision["known_access_limits"], {"x": "login_required"})
        self.assertTrue(dispatch["dispatch"])


if __name__ == "__main__":
    unittest.main()
