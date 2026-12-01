"""Offline checks for B站 dynamic oid comment adapter."""
import sys, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'scripts'))
import research_bilibili_dynamic_oid_comments as m  # noqa: E402

class BilibiliDynamicOid1678(unittest.TestCase):
    def test_dynamic_id_parsing(self):
        self.assertEqual(m.did('https://www.bilibili.com/opus/1270116370284019812'),'1270116370284019812')
        self.assertEqual(m.did('12345'),'12345')
        self.assertEqual(m.did('not-an-id'),'')


if __name__=='__main__':
    unittest.main()
