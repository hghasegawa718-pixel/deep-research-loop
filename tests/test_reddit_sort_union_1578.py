import importlib.util, sys, tempfile, unittest
from pathlib import Path
SCRIPT = (_paths.find_script(Path(__file__).resolve().parents[1] / "scripts", "research_reddit_gql.py")).resolve()
spec = importlib.util.spec_from_file_location("research_reddit_gql_sort_union", SCRIPT)
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)


def tree(identifier):
    return {"depth": 0, "childCount": 0, "more": None, "node": {
        "__typename": "Comment", "id": identifier,
        "authorInfo": {"name": "author"}, "content": {"markdown": "body"},
        "score": 1, "permalink": "/r/x/comments/p/" + identifier + "/",
        "createdAt": "2026-01-01T00:00:00+0000"}}


class UnionFakeClient:
    auth_refreshes = 0

    def __init__(self):
        self.calls = []

    def comments_page(self, identifier, count=200, depth=10, after=None, sort="CONFIDENCE"):
        self.calls.append((sort, after))
        key = "t1_new" if sort == "NEW" else "t1_conf"
        return {"commentCount": 2, "title": "title", "commentForest": {"trees": [tree(key)]}}, "digest-" + sort


class RedditSortUnionTests(unittest.TestCase):
    def test_sort_union(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            args = mod.argparse.Namespace(
                mode="comments", url="https://www.reddit.com/r/x/comments/abc123/title/", post_id=None,
                query=None, output_dir=str(tmp_path), proxy=None, pages=1, max_nodes=100, count=200,
                depth=10, sort="CONFIDENCE", sorts="NEW,CONFIDENCE", timeout=30)
            client = UnionFakeClient()
            self.assertEqual(mod.run(args, client=client), 0)
            self.assertEqual(client.calls, [("NEW", None), ("CONFIDENCE", None)])
            data = mod.json.loads((tmp_path / "reddit-gql-result.json").read_text(encoding="utf-8"))
            self.assertEqual(data["status"], "ok")
            self.assertEqual(data["sorts"], ["NEW", "CONFIDENCE"])
            self.assertEqual(data["sort"], "NEW+CONFIDENCE")
            self.assertEqual(data["unique_comments"], 2)
            self.assertEqual(data["pages"], 2)
            self.assertEqual([run["new_unique_comments_to_union"] for run in data["sort_runs"]], [1, 1])
            self.assertEqual({row["sort"] for row in data["page_rows"]}, {"NEW", "CONFIDENCE"})
            self.assertEqual(data["cursor_strategy"], "multi_sort_sentinel_first_branch_count_priority")
            self.assertFalse(data["cookies_read"])
            self.assertFalse(data["credentials_persisted"])
            self.assertFalse(data["complete"])

    def test_parse_sorts_rejects_bad_values(self):
        self.assertEqual(mod.parse_sorts(None, "CONFIDENCE"), ["CONFIDENCE"])
        self.assertEqual(mod.parse_sorts("new,confidence", "CONFIDENCE"), ["NEW", "CONFIDENCE"])
        for bad in ("", "NEW,NEW", "BOGUS"):
            with self.assertRaises(ValueError):
                mod.parse_sorts(bad, "CONFIDENCE")


if __name__ == "__main__":
    unittest.main()
