import json, pathlib, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import research_douyin_reply_gate as m

BROWSER = {
    "results": [
        {"label": "before", "value": json.dumps({"login_overlay": True,
            "expand_buttons": 4, "expand_labels": ["展开5条回复"]})},
        {"action": "click", "ok": False, "error": "page.click: Timeout 30000ms exceeded"},
        {"label": "dom_click", "value": "clicked:4"},
        {"label": "after", "value": json.dumps({"login_overlay": True,
            "expand_buttons": 4, "expand_labels": ["展开5条回复"]})},
    ],
    "network": [
        {"kind": "request", "url": "https://www-hj.douyin.com/aweme/v1/web/comment/list/?aweme_id=1&msToken=SECRET"},
        {"kind": "request", "url": "https://www-hj.douyin.com/aweme/v1/web/comment/list/?cursor=5"},
    ],
    "error": None,
}


class T(unittest.TestCase):
    def test_summarize_discards_query_values(self):
        s = m.summarize(BROWSER)
        self.assertEqual(s["main_comment_requests"], 2)
        self.assertEqual(s["reply_requests"], 0)
        self.assertFalse(s["physical_click_ok"])
        self.assertEqual(s["dom_click"], "clicked:4")
        self.assertTrue(s["before"]["login_overlay"])
        self.assertNotIn("SECRET", json.dumps(s, ensure_ascii=False))

    def test_run_writes_bounded_result(self):
        old = m.probe
        m.probe = lambda url, proxy, timeout: BROWSER
        try:
            with tempfile.TemporaryDirectory() as d:
                out = pathlib.Path(d)
                args = m.argparse.Namespace(url="https://www.douyin.com/video/123",
                                            output_dir=str(out), proxy=None, timeout=5)
                m.run(args)
                result = json.loads((out / "douyin-reply-gate-result.json").read_text(encoding="utf-8"))
                self.assertEqual(result["schema"], m.SCHEMA)
                self.assertEqual(result["reply_requests"], 0)
                self.assertFalse(result["complete"])
                self.assertFalse(result["cookies_read"])
                self.assertNotIn("SECRET", json.dumps(result, ensure_ascii=False))
        finally:
            m.probe = old


if __name__ == "__main__":
    unittest.main()
