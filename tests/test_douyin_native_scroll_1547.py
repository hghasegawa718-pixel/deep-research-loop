import argparse, importlib.util, json, sys, tempfile, unittest
from pathlib import Path
S=Path(__file__).resolve().parents[1]/"scripts"
spec=importlib.util.spec_from_file_location("research_douyin_native_scroll",_paths.find_script(S, "research_douyin_native_scroll.py"))
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)

class NativeScrollTests(unittest.TestCase):
 def test_js_records_only_public_comment_requests(self):
  self.assertIn("comment\\/list",m.PATCH_JS)
  self.assertIn("parent-route-container",m.SCROLL_JS)
  self.assertIn("login_cover",m.REPORT_JS)

 def test_run_merges_captured_pages_without_credentials(self):
  def page(cids, cursor, total):
   return {"url":"https://www.douyin.com/aweme/v1/web/comment/list/?cursor=%d"%cursor,"status":200,
           "text":json.dumps({"comments":[{"cid":c,"text":"t"+c,"digg_count":1,"user":{"nickname":"u"+c,"uid":c},"reply_list":[{"cid":"r"+c,"text":"reply"}]} for c in cids],"total":total,"cursor":cursor+5,"has_more":True})}
  raw={"captures":[page(["a","b"],0,152),page(["b","c"],5,152)],"title":"t","url":"https://www.douyin.com/video/1","login_cover":True,"reply_expand_buttons":2}
  original=m.run_browser;m.run_browser=lambda *a,**k:raw
  try:
   with tempfile.TemporaryDirectory() as d:
    a=argparse.Namespace(url="https://www.douyin.com/video/1",output_dir=d,steps=3,timeout=60,proxy=None)
    result=m.run(a)
    data=json.loads((Path(d)/"douyin-native-scroll-result.json").read_text(encoding="utf-8"))
    self.assertEqual(result["status"],"ok");self.assertEqual(data["comments_returned"],3)
    self.assertEqual(data["embedded_replies_returned"],3);self.assertEqual(data["comment_count_hint"],152)
    self.assertTrue(data["login_cover_present"]);self.assertFalse(data["complete"]);self.assertFalse(data["cookies_read"])
  finally:m.run_browser=original

if __name__=="__main__":unittest.main()
