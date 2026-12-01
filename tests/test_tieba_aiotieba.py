import argparse
import json
import tempfile
from unittest import mock
import sys
from pathlib import Path
from types import SimpleNamespace
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import research_tieba_aiotieba as tieba


class TiebaAdapterTests(unittest.TestCase):
    def test_search_shape_preserves_public_identity_and_time(self):
        value = SimpleNamespace(
            tid=123,
            forum_id=9,
            forum_name="fixture",
            title="title",
            content="body",
            create_time=0,
            post_num=4,
            user=SimpleNamespace(user_id=8, nick_name_new="author"),
        )
        item = tieba.search_item(value)
        self.assertEqual(item["url"], "https://tieba.baidu.com/p/123")
        self.assertEqual(item["author"], "author")
        self.assertEqual(item["created_at"], "1970-01-01T00:00:00+00:00")

    def test_post_shape_bounds_comments(self):
        comment = SimpleNamespace(
            pid=99,
            text="comment",
            agree=1,
            create_time=0,
            user=SimpleNamespace(user_id=7, nick_name_new="reader"),
        )
        post = SimpleNamespace(
            tid=123,
            pid=100,
            floor=2,
            fname="fixture",
            text="body",
            user=SimpleNamespace(user_id=8, nick_name_new="author"),
            is_thread_author=True,
            agree=2,
            disagree=0,
            reply_num=1,
            create_time=0,
            comments=[comment],
        )
        item = tieba.post_item(post)
        self.assertEqual(item["floor"], 2)
        self.assertEqual(item["comments"][0]["author"], "reader")
        self.assertEqual(item["url"], "https://tieba.baidu.com/p/123?pid=100")

    def test_access_error_is_not_retried(self):
        self.assertEqual(
            tieba.classify_error("百度安全验证")["code"],
            "PLATFORM_BLOCKED",
        )
        self.assertEqual(
            tieba.classify_error("make sure you are logged in")["code"],
            "NEED_LOGIN",
        )


if __name__ == "__main__":
    unittest.main()


class TiebaPagingTests(unittest.TestCase):
    def test_thread_pages_follow_has_more_and_dedupe(self):
        first_item = {"url": "https://tieba.baidu.com/p/1?pid=10", "floor": 1,
                      "text": "a", "comments": []}
        second_item = {"url": "https://tieba.baidu.com/p/1?pid=11", "floor": 2,
                       "text": "b", "comments": []}
        first = {"items": [first_item], "error": None, "page": 1, "has_more": True}
        second = {"items": [first_item, second_item], "error": None,
                  "page": 2, "has_more": False}
        sys.modules.setdefault("aiotieba", mock.Mock())
        with tempfile.TemporaryDirectory() as td:
            args = argparse.Namespace(action="thread", input="1", forum=None,
                                      page=1, pages=2, limit=10, comment_limit=0,
                                      output_dir=td, reuse_existing=False)
            with mock.patch.object(
                    tieba.argparse.ArgumentParser, "parse_args", return_value=args):
                with mock.patch.object(
                        tieba, "acquire", new=mock.Mock(side_effect=[first, second])), \
                     mock.patch.object(tieba.asyncio, "run", side_effect=lambda value: value) as run:
                    code = tieba.main([])
            result = json.loads((Path(td) / "tieba-aiotieba-result.json").read_text(encoding="utf-8"))
        self.assertEqual(code, 0)
        self.assertEqual(len(result["items"]), 2)
        self.assertEqual(result["paging"]["pages_read"], 2)
        self.assertEqual(result["paging"]["duplicate_rows_skipped"], 1)
        self.assertEqual(run.call_count, 2)
