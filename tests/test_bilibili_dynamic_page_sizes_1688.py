import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import research_bilibili_dynamic_reply_tree as m

class BiliDynamicPageSizes1688(unittest.TestCase):
    def test_root_url_uses_requested_page_size(self):
        u20=m.root_url(1,"123",2,0,20)
        u49=m.root_url(1,"123",2,0,49)
        self.assertIn("ps=20",u20)
        self.assertIn("ps=49",u49)
        self.assertNotIn("ps=20",u49)

    def test_parser_rejects_invalid_page_sizes(self):
        with self.assertRaises(SystemExit):
            m.main(["--dynamic-id","123","--page-sizes","0,49","--output-dir","x"])

if __name__=="__main__":unittest.main()
