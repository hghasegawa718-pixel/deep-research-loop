import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import research_sogou_wechat as sw


class SogouWechatTests(unittest.TestCase):
    def test_current_desktop_user_agent(self):
        headers = sw.request_headers()
        self.assertIn("Chrome/131.0.0.0 Safari/537.36", headers["User-Agent"])
        self.assertEqual(headers["Accept-Language"], "zh-CN,zh;q=0.9")

    def test_parse_and_redact(self):
        html = b'<li id="sogou_vr_1_box_0"><h3><a href="/link?url=SECRET&amp;token=ABCDEF">Title</a></h3><p class="txt-info">Summary</p><div class="s-p"><span class="all-time-y2">Account</span><script>timeConvert(\'1234\')</script></div></li>'
        rows = sw.parse_items(html)
        self.assertEqual(rows[0]["title"], "Title")
        self.assertEqual(rows[0]["account"], "Account")
        self.assertEqual(rows[0]["timestamp"], 1234)
        red = sw.redact(html.decode("utf-8"))
        self.assertNotIn("SECRET", red)
        self.assertNotIn("ABCDEF", red)


if __name__ == "__main__":
    unittest.main()
