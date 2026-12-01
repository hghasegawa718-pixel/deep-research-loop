"""Jina endpoint failover must be visible in adapter receipts (1.6.222)."""
import json, pathlib, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import research_wechat_comment_jina as wc
import research_weibo_jina_hotflow as wb

BODY = "Markdown Content:\n" + json.dumps({"ok": 1}, ensure_ascii=False)


class T(unittest.TestCase):
    def test_both_adapters_record_endpoint_attempts(self):
        calls = []
        def fake(url, proxy, timeout):
            calls.append(url)
            return {"status": "ok", "http_status": 200, "final_url": "https://r.jina.ai/" + url,
                    "raw": BODY.encode("utf-8"), "text": BODY, "bytes": len(BODY.encode("utf-8")),
                    "error": None, "reader": "https://r.jina.ai/",
                    "reader_attempts": [
                        {"reader": "https://r.jinaai.cn/", "status": "failed",
                         "error": "ConnectTimeout", "endpoint_failover": True},
                        {"reader": "https://r.jina.ai/", "status": "ok"}],
                    "endpoint_failover_attempts": 1}
        wc.fetch_reader = fake
        wb.fetch_reader = fake
        endpoint = ("https://mp.weixin.qq.com/mp/appmsg_comment?action=getcomment&"
                    "appmsgid=1&idx=1")
        wg = wc.fetch(endpoint, None, 5)
        bg = wb.fetch("1", "0", None, 5)
        self.assertEqual(wg["endpoint_failover_attempts"], 1)
        self.assertEqual(bg["endpoint_failover_attempts"], 1)
        self.assertEqual(wg["reader_attempts"][0]["error"], "ConnectTimeout")
        self.assertEqual(bg["reader_attempts"][0]["error"], "ConnectTimeout")
        self.assertEqual(len(calls), 2)
        with tempfile.TemporaryDirectory() as d:
            args = wb.argparse.Namespace(post_id="1", output_dir=d, max_id="0",
                                          proxy=None, timeout=5)
            wb.run(args)
            rec = json.loads((pathlib.Path(d) / "weibo-jina-hotflow-result.json").read_text(encoding="utf-8"))
            self.assertEqual(rec["transport"]["endpoint_failover_attempts"], 1)


if __name__ == "__main__":
    unittest.main()
