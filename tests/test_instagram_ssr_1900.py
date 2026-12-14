import argparse, importlib.util, json, sys, tempfile, unittest
from pathlib import Path
S=Path(__file__).resolve().parents[1]/"scripts"
spec=importlib.util.spec_from_file_location("research_instagram_ssr_comments",_paths.find_script(S, "research_instagram_ssr_comments.py"))
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)

class SSRTests(unittest.TestCase):
 def test_extract_js_walks_bbox_payload(self):
  js=m.EXTRACT_JS
  self.assertIn("comments_connection",js)
  self.assertIn("JSON.parse",js)
  self.assertIn("parent_comment_id",js)

 def test_main_persists_bounded_sample(self):
  raw={"url":"https://www.instagram.com/p/ABC/","comments":[{"id":"1","text":"a","author":"u","parent_id":None}],
       "connections":[{"edges":1,"page_info":{"has_next_page":True}}],"login_wall":True}
  original=m.run_browser;m.run_browser=lambda *a,**k:raw
  original_argv=sys.argv
  try:
   with tempfile.TemporaryDirectory() as d:
    sys.argv=["prog","--url","https://www.instagram.com/p/ABC/","--output-dir",d]
    rc=m.main()
    data=json.loads((Path(d)/"instagram-ssr-result.json").read_text(encoding="utf-8"))
    self.assertEqual(rc,0);self.assertEqual(data["comments_returned"],1)
    self.assertFalse(data["complete"]);self.assertFalse(data["cookies_read"])
  finally:
   m.run_browser=original;sys.argv=original_argv

if __name__=="__main__":unittest.main()
