"""Offline checks for B站 dynamic anonymous reply-tree adapter."""
import sys, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_bilibili_dynamic_reply_tree as m  # noqa: E402


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def read(self):
        import json
        return json.dumps(self.payload).encode("utf-8")


class BiliDynamicReplyTree1679(unittest.TestCase):
    def test_dynamic_id_from_url_and_digits(self):
        self.assertEqual(m.dynamic_id("https://www.bilibili.com/opus/1270116370284019812"),
                         "1270116370284019812")
        self.assertEqual(m.dynamic_id("1270116370284019812"), "1270116370284019812")
        self.assertEqual(m.dynamic_id("nope"), "")

    def test_node_keeps_parent_and_root_edges(self):
        row = {"rpid": 22, "parent": 11, "root": 9, "member": {"uname": "a"},
               "content": {"message": "hi"}, "like": 4, "rcount": 0}
        n = m.node(row, "child")
        self.assertEqual(n["id"], "22")
        self.assertEqual(n["parent_id"], "11")
        self.assertEqual(n["root_id"], "9")
        self.assertEqual(n["text"], "hi")
        self.assertEqual(n["reply_count_hint"], 0)

    def test_root_node_has_null_parent(self):
        n = m.node({"rpid": 9, "root": 0, "parent": 0}, "root")
        self.assertIsNone(n["parent_id"])
        self.assertIsNone(n["root_id"])

    def test_schema_is_versioned(self):
        self.assertEqual(m.SCHEMA, "research-bilibili-dynamic-reply-tree-v1")


if __name__ == "__main__":
    import unittest
    unittest.main()


