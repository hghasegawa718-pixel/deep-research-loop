import json, pathlib, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import research_qq_channel_comments as m

ROOT = pathlib.Path(__file__).resolve().parents[1]
BODY = json.dumps({
    "retcode": 0,
    "data": {
        "totalNum": 65, "isFinish": 1, "attchInfo": "pageNum=2&offset=20",
        "vecComment": [{
            "id": "c1", "createTime": "1", "replyCount": 1,
            "postUser": {"nickname": "甲"},
            "richContents": {"contents": [{"text_content": {"text": "主评论"}}]},
            "vecReply": [{"id": "r1", "postUser": {"nickname": "乙"},
                          "richContents": {"contents": [{"text_content": {"text": "回复"}}]}}],
        }],
    },
})
REQUEST = {"url": "https://pd.qq.com/qunng/guild/gotrpc/noauth/trpc.qchannel.commreader.ComReader/GetFeedComments",
           "kind": "request", "method": "POST",
           "headerNames": ["content-type", "x-oidb", "cookie"],
           "body": json.dumps({"feedId": "B_1", "listNum": 20, "from": 1,
                               "attchInfo": "", "channelSign": {"guild_number": "g"}})}
EMPTY = json.dumps({"retcode": 0, "data": {"totalNum": 65, "isFinish": 1,
                                           "attchInfo": "", "vecComment": []}})


class T(unittest.TestCase):
    def test_cursor_probe_records_public_shape_without_secrets(self):
        old = m.capture
        calls = []

        def fake(url, proxy, timeout, rewrite=None):
            calls.append(rewrite)
            if rewrite and "replyListNum" in rewrite:
                return {"network": [{"url": REQUEST["url"], "body": BODY}], "error": None}
            if rewrite:
                return {"network": [{"url": REQUEST["url"], "body": EMPTY}], "error": None}
            return {"network": [REQUEST, {"url": REQUEST["url"], "body": BODY}], "error": None}

        m.capture = fake
        try:
            with tempfile.TemporaryDirectory() as d:
                out = pathlib.Path(d)
                args = m.argparse.Namespace(url="https://pd.qq.com/g/guild/post/B_1",
                                            output_dir=str(out), proxy=None,
                                            timeout=5, probe_cursor=True,
                                            reply_list_num=20)
                m.run(args)
                result = json.loads((out / "qq-channel-comments-result.json").read_text(encoding="utf-8"))
                self.assertEqual(result["roots_read"], 1)
                self.assertEqual(result["replies_read"], 1)
                self.assertEqual(result["comment_count_hint"], 65)
                self.assertTrue(result["is_finish"])
                self.assertFalse(result["complete"])
                self.assertFalse(result["cookies_read"])
                self.assertEqual(calls[1], {"replyListNum": 20})
                self.assertEqual(calls[2], {"from": 2, "attchInfo": "pageNum=2&offset=20"})
                self.assertTrue(result["cursor_probe"]["attempted"])
                self.assertEqual(result["cursor_probe"]["roots_added"], 0)
                self.assertEqual(result["request_shape"][0]["feed_id"], "B_1")
                self.assertEqual(result["request_shape"][0]["from"], 1)
                self.assertFalse(result["request_shape"][0]["attch_present"])
                self.assertIn("x-oidb", result["request_shape"][0]["header_names"])
                rendered = json.dumps(result, ensure_ascii=False)
                self.assertNotIn("pageNum=2&offset=20", rendered)
                self.assertIn(result["cursor_probe"]["cursor_sha256"], rendered)
        finally:
            m.capture = old

    def test_bridge_supports_bounded_request_observation_and_rewrite(self):
        source = (ROOT / "assets" / "browser-bridge" / "pw.mjs").read_text(encoding="utf-8")
        for marker in ("netCfg.requestBody", "netCfg.headerNames", "task.rewriteRequests",
                       "req.postData()", "route.continue"):
            self.assertIn(marker, source)
        self.assertNotIn("req.headers()[", source)


if __name__ == "__main__":
    unittest.main()
