import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("research_reddit_gql", _paths.find_script(SCRIPTS, "research_reddit_gql.py"))
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)


def tree(identifier, parent=None, depth=0, cursor=None):
    return {
        "depth": depth,
        "parentId": parent,
        "childCount": 0,
        "more": {"cursor": cursor} if cursor else None,
        "node": {
            "__typename": "Comment",
            "id": identifier,
            "authorInfo": {"name": "author"},
            "content": {"markdown": "comment body"},
            "score": 7,
            "permalink": "/r/x/comments/p/" + identifier + "/",
            "createdAt": "2026-01-01T00:00:00+0000",
        },
    }


class FakeClient:
    auth_refreshes = 0

    def __init__(self):
        self.calls = []

    def comments_page(self, identifier, count=200, depth=10, after=None, sort="CONFIDENCE"):
        self.calls.append(after)
        if after is None:
            info = {"commentCount": 99, "title": "title", "commentForest": {"trees": [
                tree("t1_a"), tree("t1_b", parent="t1_a", depth=1, cursor="c1")]}}
        elif after == "c1":
            info = {"commentForest": {"trees": [tree("t1_b"), tree("t1_c", parent="t1_a", depth=1, cursor="c2")]}}
        elif after == "c2":
            info = {"commentForest": {"trees": [tree("t1_d", parent="t1_c", depth=2, cursor="c3")]}}
        else:
            info = {"commentForest": {"trees": []}}
        return info, "digest-" + str(after)

    def search_page(self, query, limit=25, after=None, sort="TOP"):
        if after is None:
            nodes = [{"id": "p1", "title": "one", "commentCount": 3, "subreddit": {"name": "x"}},
                     {"id": "p2", "title": "two", "commentCount": 4, "subreddit": {"name": "y"}}]
            info = {"endCursor": "next"}
        else:
            nodes = [{"id": "p2", "title": "two again"}, {"id": "p3", "title": "three"}]
            info = {"endCursor": None}
        return nodes, info, "digest-" + str(after)


class RedditGqlTests(unittest.TestCase):
    def test_post_id_forms(self):
        self.assertEqual(mod.post_id("https://www.reddit.com/r/x/comments/abc123/title/"), "abc123")
        self.assertEqual(mod.post_id("t3_abc123"), "abc123")
        self.assertEqual(mod.post_id("abc123"), "abc123")
        with self.assertRaises(ValueError):
            mod.post_id("nonsense/!!")

    def test_crawl_dedupes_and_keeps_cursor_frontier(self):
        result = mod.crawl_comments(FakeClient(), "abc123", pages=3, max_nodes=100)
        self.assertEqual(result["unique_comments"], 4)
        self.assertEqual(result["pages"], 3)
        self.assertEqual(result["comment_count_hint"], 99)
        self.assertEqual(result["cursors_discovered"], 3)
        self.assertEqual(result["cursors_pending"], 1)
        self.assertEqual(result["parent_links_resolved"], 3)
        self.assertFalse(result["complete"])
        self.assertEqual([row["new_unique_comments"] for row in result["page_rows"]], [2, 1, 1])

    def test_run_comments_writes_evidence_without_credentials(self):
        args = SimpleNamespace(mode="comments", url="https://www.reddit.com/r/x/comments/abc123/title/",
                               post_id=None, query=None, output_dir=None, proxy=None, pages=3,
                               max_nodes=100, count=200, depth=10, sort="CONFIDENCE", timeout=30)
        with tempfile.TemporaryDirectory() as tmp:
            args.output_dir = tmp
            code = mod.run(args, client=FakeClient())
            self.assertEqual(code, 0)
            raw = (Path(tmp) / "reddit-gql-result.json").read_text(encoding="utf-8")
            data = json.loads(raw)
            self.assertEqual(data["status"], "ok")
            self.assertEqual(data["unique_comments"], 4)
            self.assertFalse(data["cookies_read"])
            self.assertFalse(data["credentials_persisted"])
            self.assertFalse(data["complete"])
            for forbidden in ("Authorization", "access_token", "x-reddit-loid", "x-reddit-session"):
                self.assertNotIn(forbidden, raw)
            self.assertEqual(mod.run(args, client=FakeClient()), 2)

    def test_search_paginates_and_dedupes(self):
        args = SimpleNamespace(mode="search", url=None, post_id=None, query="ai safety",
                               output_dir=None, proxy=None, pages=2, max_nodes=100, count=25,
                               depth=10, sort="TOP", timeout=30)
        with tempfile.TemporaryDirectory() as tmp:
            args.output_dir = tmp
            self.assertEqual(mod.run(args, client=FakeClient()), 0)
            data = json.loads((Path(tmp) / "reddit-gql-result.json").read_text(encoding="utf-8"))
            self.assertEqual(data["unique_posts"], 3)
            self.assertEqual(data["pages"], 2)
            self.assertFalse(data["complete"])


if __name__ == "__main__":
    unittest.main()
