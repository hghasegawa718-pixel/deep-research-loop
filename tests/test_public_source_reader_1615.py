import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import research_public_source_reader as r


class PublicSourceReader1615(unittest.TestCase):
    def test_parsers(self):
        douban = r.parse_douban("### [Topic](https://www.douban.com/group/topic/123/?_spm_id=x)")
        self.assertEqual(douban[0]["url"], "https://www.douban.com/group/topic/123/")
        smzdm = r.parse_smzdm("[Product](http://www.smzdm.com/p/186366164/) [评论数 4.1K](http://www.smzdm.com/p/186366164/#comments)")
        self.assertEqual(smzdm[0]["items"][0]["source"], "smzdm_product")
        self.assertEqual(smzdm[0]["comment_hints"][0]["hint"], "4.1K")
        xianyu = r.parse_xianyu("[商品 ¥88 43人想要](https://www.goofish.com/item?id=843&categoryId=1)")
        self.assertEqual(xianyu[0]["price_hint"], "88")
        self.assertEqual(xianyu[0]["want_hint"], "43")


if __name__ == "__main__":
    unittest.main()
