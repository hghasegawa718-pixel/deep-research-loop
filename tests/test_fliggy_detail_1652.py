"""Offline checks for the anonymous Fliggy product-detail projection."""
import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from research_fliggy_detail import parse, item_id  # noqa: E402

LINES = [
    "西安旅游兵马俑一日游华清池长恨歌可选16人千古情秦陵地宫早午餐",
    "累计评价203", "4.9/5.0", "按时间按推荐", "全部追评有图",
    "2026-11-11", "不错不错，值得推荐", "套餐类型:16人经典团",
    "2026-08-18", "用户仅评价分数未填写评价内容", "当天", "导游很贴心 司机师傅也很给力！",
    "2025-02-04", "用户仅评价分数未填写评价内容",
    "2025-01-19", "卖家：感谢您的支持", "<<上一页12345下一页>>",
]
SAMPLE = "\n".join(LINES)

class FliggyDetailTests(unittest.TestCase):
    def test_item_id(self):
        self.assertEqual(item_id("https://traveldetail.fliggy.com/item.htm?id=19913996656"), "19913996656")

    def test_parse_bounded_reviews(self):
        got = parse(SAMPLE)
        self.assertEqual(got["review_hint"], 203)
        self.assertEqual(got["review_nodes"], 4)
        self.assertGreaterEqual(got["reviews_with_text"], 3)
        self.assertEqual(got["seller_replies"], 1)

    def test_parse_empty(self):
        got = parse("")
        self.assertEqual(got["review_nodes"], 0)
        self.assertIsNone(got["review_hint"])

if __name__ == "__main__":
    unittest.main()
