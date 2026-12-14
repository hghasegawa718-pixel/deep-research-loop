import argparse, importlib.util, json, sys, tempfile, unittest
from pathlib import Path
S=Path(__file__).resolve().parents[1]/"scripts"
spec=importlib.util.spec_from_file_location("research_tumblr_thread",_paths.find_script(S, "research_tumblr_thread.py"))
t=importlib.util.module_from_spec(spec);sys.modules[spec.name]=t;spec.loader.exec_module(t)

def args(d): return argparse.Namespace(post="https://www.tumblr.com/demo/123456789012",output_dir=d,pages=3,max_depth=2,max_nodes=50,timeout=60)

class TumblrThreadTests(unittest.TestCase):
 def test_js_uses_anonymous_api_and_child_endpoint(self):
  js=t.evaluate_js("demo","123456789012",3,2,50)
  self.assertIn("window.tumblr.apiFetch",js)
  self.assertIn("/replies?mode=replies&sort=best",js)
  self.assertIn("/replies/${n.reply_id}?mode=replies",js)

 def test_run_normalizes_and_never_claims_complete(self):
  raw={"flat":[{"id":"r1","reply_id":"r1","parent_id":None,"author":"a","text":"root","reply_count":2,"depth":0},
                {"id":"c1","reply_id":"c1","parent_id":"r1","author":"b","text":"child","reply_count":0,"depth":1}],
       "receipts":[{"label":"root","rows":1,"status":200}],"counts":{"totalReplies":96},"truncated":False}
  original=t.run_browser
  t.run_browser=lambda *a,**k: raw
  try:
   with tempfile.TemporaryDirectory() as d:
    r=t.run(args(d))
    self.assertEqual(r["status"],"ok");self.assertEqual(r["roots"],1);self.assertEqual(r["children"],1)
    self.assertEqual(r["reply_count_hint"],96);self.assertFalse(r["complete"])
    self.assertFalse(r["cookies_read"]);self.assertTrue((Path(d)/"tumblr-thread-raw.json").exists())
  finally: t.run_browser=original

if __name__=="__main__": unittest.main()
