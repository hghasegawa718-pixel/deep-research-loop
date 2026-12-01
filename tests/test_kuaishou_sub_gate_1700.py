import json, pathlib, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import research_kuaishou_sub_gate as m

BROWSER = {"results": [{"label": "expand", "value": "clicked:10"}], "network": [
    {"kind": "request", "body": json.dumps({"operationName": "visionSubCommentList",
        "variables": {"rootCommentId": "1", "pcursor": ""}, "query": "mutation"})},
    {"kind": None, "body": json.dumps({"data": {"visionSubCommentList": {
        "subComments": [], "subCommentsV2": [], "pcursor": ""}}})},
    {"kind": None, "body": json.dumps({"data": {"visionVideoDetail": {
        "captcha": {"url": "https://example.test"}}}})},
], "error": None}


class T(unittest.TestCase):
    def test_summarize_counts_empty_subcomments_and_captcha(self):
        with tempfile.TemporaryDirectory() as d:
            s = m.summarize(BROWSER, pathlib.Path(d))
            self.assertEqual(s["sub_comment_requests"], 1)
            self.assertEqual(s["sub_comment_rows"], 0)
            self.assertTrue(s["captcha_pointer_present"])
            self.assertEqual(s["expand_value"], "clicked:10")
            self.assertEqual(len(s["receipts"]), 3)

    def test_run_writes_bounded_result(self):
        old = m.capture
        m.capture = lambda url, proxy, timeout: BROWSER
        try:
            with tempfile.TemporaryDirectory() as d:
                out = pathlib.Path(d)
                args = m.argparse.Namespace(
                    url="https://www.kuaishou.com/short-video/ABC123",
                    output_dir=str(out), proxy=None, timeout=5)
                m.run(args)
                result = json.loads((out / "kuaishou-sub-gate-result.json").read_text(encoding="utf-8"))
                self.assertEqual(result["sub_comment_requests"], 1)
                self.assertEqual(result["sub_comment_rows"], 0)
                self.assertFalse(result["complete"])
                self.assertFalse(result["cookies_read"])
        finally:
            m.capture = old


if __name__ == "__main__":
    unittest.main()
