import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import research_baidu_map_places as b


class BaiduMap1618(unittest.TestCase):
    def test_normalize(self):
        payload = {"content": [{"uid": "u1", "name": "Shop", "ext": {"detail_info": {
            "overall_rating": "4.8", "comment_num": 28,
            "comments": [{"author": "a", "content": "good", "overall_rating": 5}]}}}]}
        places, comments = b.normalize(payload)
        self.assertEqual(places[0]["uid"], "u1")
        self.assertEqual(places[0]["comment_count_hint"], 28)
        self.assertEqual(comments[0]["body"], "good")


if __name__ == "__main__":
    unittest.main()
