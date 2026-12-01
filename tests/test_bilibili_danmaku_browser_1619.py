import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import research_bilibili_danmaku_browser as d


class BiliDanmaku1619(unittest.TestCase):
    def test_sanitize(self):
        self.assertNotIn("abc", d.sanitize("https://x/?w_rid=abc&oid=1&wts=123"))
        self.assertIn("oid=1", d.sanitize("https://x/?w_rid=abc&oid=1&wts=123"))

    def test_visible_samples(self):
        rows = d.visible_samples(" hello world  你好世界 abc 1234 " + "x" * 100)
        self.assertTrue(any("hello" in row for row in rows))


if __name__ == "__main__":
    unittest.main()
