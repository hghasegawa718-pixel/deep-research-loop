import json, pathlib, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import research_weibo_jina_hotflow as m

OK = "Title: \n\nURL Source: https://m.weibo.cn/comments/hotflow?id=1\n\nMarkdown Content:\n" + json.dumps({
    "ok": 1, "data": {"data": [{
        "id": "c1", "rootid": "c1", "text": "<a>你好</a>", "created_at": "now",
        "like_count": 3, "total_number": 2, "user": {"screen_name": "甲"}}],
        "total_number": 9, "max_id": 123, "max_id_type": 0}}, ensure_ascii=False) + "\n"
LOGIN = "Title: 登录 - 微博\n\nFinal URL: https://passport.weibo.com/sso/signin\n\nMarkdown Content:\n扫描二维码登录\n"


class T(unittest.TestCase):
    def test_parse_first_page(self):
        parsed = m.parse_reader(OK)
        self.assertEqual(parsed["status"], "ok")
        self.assertEqual(parsed["comments"][0]["body"], "你好")
        self.assertEqual(parsed["comments"][0]["author"], "甲")
        self.assertEqual(parsed["comment_count_hint"], 9)
        self.assertEqual(parsed["max_id"], 123)

    def test_login_gate_is_recorded(self):
        parsed = m.parse_reader(LOGIN)
        self.assertEqual(parsed["status"], "unparseable")
        self.assertTrue(parsed["login_gate"])

    def test_run_writes_receipt(self):
        old = m.fetch
        m.fetch = lambda post_id, max_id, proxy, timeout: {
            "status": "fetched", "text": OK, "final_url": "https://r.jina.ai/x",
            "http_status": 200, "bytes": len(OK), "sha256": "abc", "error": None}
        try:
            with tempfile.TemporaryDirectory() as d:
                out = pathlib.Path(d)
                args = m.argparse.Namespace(post_id="1", output_dir=str(out),
                                            max_id="0", proxy=None, timeout=5)
                m.run(args)
                result = json.loads((out / "weibo-jina-hotflow-result.json").read_text(encoding="utf-8"))
                self.assertEqual(result["parsed"]["status"], "ok")
                self.assertEqual(len(result["parsed"]["comments"]), 1)
                self.assertFalse(result["complete"])
                self.assertFalse(result["cookies_read"])
        finally:
            m.fetch = old


if __name__ == "__main__":
    unittest.main()
