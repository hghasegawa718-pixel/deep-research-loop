"""Offline tests for bounded Douyin comment window union."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_douyin_window_union as du  # noqa: E402


def receipt(ids, cursor, hint):
    return {"video_id": "7387714210857372940",
            "requested_window": {"count": 50, "cursor": cursor},
            "pagination": {"total_hint": hint, "has_more": 1 if cursor == 0 else 0},
            "comments": [{"cid": cid, "text": "x"} for cid in ids]}


class DouyinWindowUnionTests(unittest.TestCase):
    def test_dedupe_across_windows(self):
        a = receipt(["1", "2"], 0, 152)
        b = receipt(["2", "3"], 50, 152)
        result = du.build_union([(a, "a" * 64, "a.json"), (b, "b" * 64, "b.json")])
        self.assertEqual(result["unique_comments"], 3)
        self.assertEqual(result["total_hint"], 152)
        self.assertFalse(result["complete"])
        self.assertEqual(len(result["comments"][1]["sources"]), 2)

    def test_reject_mixed_video_ids(self):
        a = receipt(["1"], 0, 10)
        b = receipt(["2"], 50, 10)
        b["video_id"] = "other"
        with self.assertRaises(ValueError):
            du.build_union([(a, "a" * 64, "a.json"), (b, "b" * 64, "b.json")])


if __name__ == "__main__":
    unittest.main()
