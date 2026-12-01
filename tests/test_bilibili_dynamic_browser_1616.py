import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import research_bilibili_dynamic_browser as d


class BiliDynamic1616(unittest.TestCase):
    def test_sanitize_and_normalize(self):
        self.assertNotIn("abc", d.sanitize_url("https://x/?w_rid=abc&host_mid=1&wts=123"))
        rows = d.normalize({"data": {"items": [{"id_str": "1", "type": "AV",
            "basic": {"comment_id_str": "9"},
            "modules": {"module_author": {"name": "a"},
                        "module_dynamic": {"desc": {"text": "t"}}}}]}})
        self.assertEqual(rows[0]["id"], "1")
        self.assertEqual(rows[0]["comment_id"], "9")
        self.assertEqual(rows[0]["text"], "t")


if __name__ == "__main__":
    unittest.main()
