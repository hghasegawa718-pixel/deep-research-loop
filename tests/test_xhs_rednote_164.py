import json,sys,unittest
from pathlib import Path
from urllib.parse import unquote
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import research_xhs_rednote_comments as xr

class XhsRednoteTests(unittest.TestCase):
    def test_xsec_regex_extracts_encoded_token_not_note_id(self):
        url="https://www.rednote.com/discovery/item/6add5a9a000000002c02785a?xsec_token=ABfxD24QiigRwPic_ut07C9x6-VWmWb-YttyGRgkORI4Y%3D&xsec_source=pc_feed"
        m=xr.XSEC.search(unquote(url))
        self.assertTrue(m)
        self.assertEqual(m.group(1),"ABfxD24QiigRwPic_ut07C9x6-VWmWb-YttyGRgkORI4Y=")

    def test_sanitize_removes_secret_keys_and_live_token_text(self):
        row={"id":"c1","cursor":"secretcursor","xsec_token":"secrettoken",
             "content":"see https://x.com/a?xsec_token=liveSecretTokenValue123",
             "user_info":{"nickname":"n","user_id":"u","session":"s"}}
        out=xr.sanitize(row)
        blob=json.dumps(out,ensure_ascii=False)
        self.assertNotIn("secretcursor",blob)
        self.assertNotIn("secrettoken",blob)
        self.assertNotIn("liveSecretTokenValue123",blob)
        self.assertNotIn("cursor",out)
        self.assertNotIn("xsec_token",out)
        self.assertEqual(out["user_info"],{"nickname":"n","user_id":"u"})

    def test_public_row_keeps_only_public_fields(self):
        item={"id":"c1","content":"hello","cursor":"c","xsec_token":"t",
              "like_count":"3","sub_comment_count":"2",
              "user_info":{"nickname":"n","user_id":"u","xsec_token":"tt"}}
        row=xr.public_row(item,"root1")
        self.assertEqual(row["root_id"],"root1")
        self.assertEqual(row["like_count"],"3")
        self.assertNotIn("cursor",row)
        self.assertNotIn("xsec_token",row)
        self.assertEqual(row["nickname"],"n")
        self.assertEqual(row["user_id"],"u")
        self.assertNotIn("user_info",row)

    def test_failure_classification(self):
        self.assertEqual(xr.classify_failure(Exception("NeedVerifyError captcha")),"captcha_required")
        self.assertEqual(xr.classify_failure(Exception("300012 IP at risk")),"ip_risk")
        self.assertEqual(xr.classify_failure(Exception("HTTP 406")),"signature_rejected")

if __name__=="__main__":unittest.main()
