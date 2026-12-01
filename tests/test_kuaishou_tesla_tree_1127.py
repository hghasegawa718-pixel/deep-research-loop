import json, pathlib, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import research_kuaishou_tesla_tree as m


def response(rows, cursor, count=None):
    feed = {"pcursor": cursor, "rootComments": rows}
    if count is not None:
        feed["commentCount"] = count
    return 200, {"data": {"teslaCommentList": feed}}, b"{}"


def sub_response(rows, cursor):
    return 200, {"data": {"teslaSubCommentList": {"pcursor": cursor, "subComments": rows}}}, b"{}"


class T(unittest.TestCase):
    def test_photo_id_from_url(self):
        self.assertEqual(m.photo_id("https://www.kuaishou.com/short-video/ABC123"), "ABC123")
        self.assertEqual(m.photo_id("3x5pf8ia4zc76tc"), "3x5pf8ia4zc76tc")

    def test_run_pages_roots_and_children_without_profile(self):
        calls = []

        def fake_fetch(session, operation, variables, query, timeout):
            calls.append((operation, dict(variables)))
            if operation == "teslaCommentList":
                if variables["pcursor"] == "":
                    return response([{"commentId": "r1", "authorName": "a",
                                      "content": "root", "subCommentCount": 1},
                                     {"commentId": "r2", "subCommentCount": 0}],
                                    "next", count=2)
                return response([{"commentId": "r3", "content": "second",
                                  "subCommentCount": 0}], "no_more")
            return sub_response([{"commentId": "c1", "root": "r1", "content": "child",
                                  "replyToUserName": "a"}], "no_more")

        old = m.fetch
        m.fetch = fake_fetch
        try:
            with tempfile.TemporaryDirectory() as d:
                out = pathlib.Path(d)
                args = m.argparse.Namespace(photo_id="https://www.kuaishou.com/short-video/ABC123",
                                            output_dir=str(out), max_pages=5, sub_pages=3,
                                            timeout=5)
                self.assertEqual(m.run(args), 0)
                result = json.loads((out / "kuaishou-tesla-tree-result.json").read_text(encoding="utf-8"))
                self.assertEqual(result["roots_returned"], 3)
                self.assertEqual(result["children_returned"], 1)
                self.assertEqual(result["children"][0]["root"], "r1")
                self.assertEqual(result["root_total_hint"], 2)
                self.assertEqual(result["child_hint_sum"], 1)
                self.assertTrue(result["root_pagination_exhausted"])
                self.assertTrue(result["child_pagination_exhausted"])
                self.assertFalse(result["complete"])
                self.assertFalse(result["cookies_read"])
                self.assertFalse(result["browser_profile_used"])
                self.assertEqual([op for op, _ in calls],
                                 ["teslaCommentList", "teslaCommentList", "teslaSubCommentList"])
        finally:
            m.fetch = old

    def test_existing_output_dir_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            out = pathlib.Path(d)
            (out / "kuaishou-tesla-tree-result.json").write_text("{}", encoding="utf-8")
            with self.assertRaises(ValueError):
                m.run(m.argparse.Namespace(photo_id="ABC", output_dir=str(out),
                                           max_pages=1, sub_pages=1, timeout=5))


if __name__ == "__main__":
    unittest.main()
