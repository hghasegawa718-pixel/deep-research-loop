import json, pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import research_wechat_channels as mod

class TestWechatChannels(unittest.TestCase):
    def test_sph_id(self):
        self.assertEqual(mod.sph_id("https://weixin.qq.com/sph/AFWYoXF5Bw"), "AFWYoXF5Bw")
        self.assertEqual(mod.sph_id("AFWYoXF5Bw"), "AFWYoXF5Bw")
        with self.assertRaises(SystemExit):
            mod.sph_id("https://example.com/x")

    def test_project_no_signed_url(self):
        payload = {"errCode": 0, "data": {"authorInfo": {"nickname": "作者"},
                   "feedInfo": {"description": "正文", "likeCountFmt": "6", "coverUrl": "https://signed.example/?token=SECRET"},
                   "sceneInfo": {"dynamicExportId": "export/id"}}}
        out = mod.project(payload)
        self.assertEqual(out["description"], "正文")
        self.assertEqual(out["author_nickname"], "作者")
        self.assertEqual(out["counts"]["likeCountFmt"], "6")
        self.assertTrue(out["cover_present"])
        self.assertNotIn("token", json.dumps(out, ensure_ascii=False))

if __name__ == "__main__":
    unittest.main()
