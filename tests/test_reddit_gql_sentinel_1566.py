"""Sentinel-first cursor scheduling for Reddit anonymous GraphQL (1.5.66)."""
import importlib.util
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("research_reddit_gql_sentinel", _paths.find_script(SCRIPTS, "research_reddit_gql.py"))
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)


def tree(identifier, parent=None, depth=0, cursor=None):
    row = {
        "depth": depth,
        "parentId": parent,
        "node": {"__typename": "Comment", "id": identifier,
                 "authorInfo": {"name": "author"}, "content": {"markdown": "body"}},
    }
    if cursor:
        row["more"] = {"cursor": cursor}
    return row


class PriorityClient:
    auth_refreshes = 0

    def __init__(self):
        self.calls = []

    def comments_page(self, identifier, count=200, depth=10, after=None, sort="CONFIDENCE"):
        self.calls.append(after)
        if after is None:
            rows = [tree("root"), tree("b1", parent="root", depth=1, cursor="branch-1"),
                    tree("s1", cursor="sent-1")]
        elif after == "sent-1":
            rows = [tree("s2", cursor="sent-2"), tree("x1")]
        elif after == "sent-2":
            rows = [tree("x2")]
        elif after == "branch-1":
            rows = [tree("b2")]
        else:
            rows = []
        return {"commentForest": {"trees": rows}}, "digest-" + str(after)


class SentinelPriorityTests(unittest.TestCase):
    def test_sentinel_cursors_are_followed_before_branch_cursors(self):
        client = PriorityClient()
        result = mod.crawl_comments(client, "abc123", pages=3, max_nodes=100)
        self.assertEqual(client.calls, [None, "sent-1", "sent-2"])
        self.assertEqual(result["unique_comments"], 6)
        self.assertEqual(result["cursor_strategy"], "sentinel_first_branch_count_priority")
        self.assertEqual(result["sentinel_cursors_discovered"], 2)
        self.assertEqual(result["branch_cursors_discovered"], 1)
        self.assertEqual(result["sentinel_pages"], 2)
        self.assertEqual(result["branch_pages"], 0)
        self.assertEqual(result["cursors_pending"], 1)
        self.assertFalse(result["complete"])
        self.assertEqual([row["cursor_kind"] for row in result["page_rows"]],
                         ["initial", "sentinel", "sentinel"])

    def test_branch_cursors_are_consumed_after_sentinels_exhaust(self):
        client = PriorityClient()
        result = mod.crawl_comments(client, "abc123", pages=4, max_nodes=100)
        self.assertEqual(client.calls, [None, "sent-1", "sent-2", "branch-1"])
        self.assertEqual(result["unique_comments"], 7)
        self.assertEqual(result["branch_pages"], 1)
        self.assertEqual(result["cursors_pending"], 0)
        self.assertEqual(result["page_rows"][-1]["cursor_kind"], "branch")


    def test_large_branch_cursors_are_read_before_small_ones(self):
        class PriorityClient:
            auth_refreshes = 0

            def __init__(self):
                self.calls = []

            def comments_page(self, identifier, count=200, depth=10, after=None, sort="CONFIDENCE"):
                self.calls.append(after)
                if after is None:
                    rows = [tree("root")]
                    for cid, hint in (("small", 1), ("large", 100), ("mid", 10)):
                        rows.append({**tree(cid, parent="root", depth=1, cursor=cid),
                                     "more": {"cursor": cid, "count": hint}})
                    info = {"commentForest": {"trees": rows}}
                else:
                    info = {"commentForest": {"trees": []}}
                return info, "digest-" + str(after)

        client = PriorityClient()
        result = mod.crawl_comments(client, "abc123", pages=4, max_nodes=100)
        self.assertEqual(client.calls, [None, "large", "mid", "small"])
        self.assertEqual(result["cursor_strategy"], "sentinel_first_branch_count_priority")
        self.assertEqual(result["unique_comments"], 4)


if __name__ == "__main__":
    unittest.main()
