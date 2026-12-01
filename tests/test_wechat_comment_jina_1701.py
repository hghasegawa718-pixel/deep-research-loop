import json, pathlib, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import research_wechat_comment_jina as m

URL = ("https://mp.weixin.qq.com/mp/appmsg_comment?action=getcomment"
       "&appmsgid=1&comment_id=2&idx=1&__biz=abc&f=json")
TEXT = ("Title: \n\nURL Source: https://mp.weixin.qq.com/mp/appmsg_comment\n\n"
        "Markdown Content:\n" + json.dumps({"base_resp": {"ret": -3, "errmsg": "no session"},
                                            "ret": -3, "errmsg": "no session"}) + "\n")


class T(unittest.TestCase):
    def test_validate_rejects_other_hosts_and_actions(self):
        self.assertEqual(m.validate(URL), URL)
        with self.assertRaises(SystemExit):m.validate("https://example.com/mp/appmsg_comment?action=getcomment")
        with self.assertRaises(SystemExit):m.validate(URL.replace("getcomment", "publish"))

    def test_parse_no_session(self):
        parsed = m.parse_reader(TEXT)
        self.assertEqual(parsed["status"], "json")
        self.assertTrue(parsed["no_session"])
        self.assertEqual(parsed["ret"], -3)

    def test_run_writes_receipt(self):
        old = m.fetch
        m.fetch = lambda url, proxy, timeout: {"status": "fetched", "text": TEXT,
            "http_status": 200, "final_url": "https://r.jina.ai/x", "bytes": len(TEXT),
            "sha256": "abc", "error": None}
        try:
            with tempfile.TemporaryDirectory() as d:
                out = pathlib.Path(d)
                args = m.argparse.Namespace(endpoint_url=URL, output_dir=str(out),
                                            proxy=None, timeout=5)
                m.run(args)
                result = json.loads((out / "wechat-comment-jina-result.json").read_text(encoding="utf-8"))
                self.assertTrue(result["parsed"]["no_session"])
                self.assertEqual(result["action"], "getcomment")
                self.assertFalse(result["complete"])
                self.assertFalse(result["cookies_read"])
        finally:
            m.fetch = old


if __name__ == "__main__":
    unittest.main()
