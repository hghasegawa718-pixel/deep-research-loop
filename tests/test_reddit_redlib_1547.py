import argparse, importlib.util, json, sys, tempfile, unittest
from pathlib import Path
S=Path(__file__).resolve().parents[1]/"scripts"
spec=importlib.util.spec_from_file_location("research_reddit_redlib",_paths.find_script(S, "research_reddit_redlib.py"))
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)

class RedditRedlibTests(unittest.TestCase):
 def test_reddit_path_requires_public_post(self):
  self.assertEqual(m.reddit_path("https://www.reddit.com/r/ArtificialInteligence/comments/1khbx7l/test/?x=1"),"/r/ArtificialInteligence/comments/1khbx7l/test?x=1")
  with self.assertRaises(ValueError):m.reddit_path("https://example.com/r/a/comments/b/c/")
  with self.assertRaises(ValueError):m.reddit_path("https://reddit.com/r/a/")

 def test_extract_js_reads_nested_comments_and_hint(self):
  js=m.EXTRACT_JS
  for token in (".comment",".comment_body","parent_id","comment_count_hint","captcha"):self.assertIn(token,js)
  for marker in ("making sure you", "verifying your browser", "just a moment", "access denied"):self.assertIn(marker,js)
  self.assertIn("https://safereddit.com",m.INSTANCES)
  self.assertIn("https://redlib.tiekoetter.com",m.INSTANCES)

 def test_run_dedupes_instances_and_marks_bounded(self):
  calls=[]
  def fake(url,script,timeout):
   calls.append(url)
   if url.startswith("https://redlib.hbubli.cc"):
    return {"rows":[{"id":"a","body":"one","parent_id":None,"depth":0},{"id":"b","body":"two","parent_id":"a","depth":1}],"comment_count_hint":42,"url":url}
   if url.startswith("https://redlib.zanity.net"):
    return {"rows":[{"id":"b","body":"two","parent_id":"a","depth":1},{"id":"c","body":"three","parent_id":None,"depth":0}],"comment_count_hint":42,"url":url}
   return {"rows":[],"captcha":True,"url":url}
  original=m.run_browser;m.run_browser=fake
  try:
   with tempfile.TemporaryDirectory() as d:
    a=argparse.Namespace(url="https://www.reddit.com/r/a/comments/b/c/",output_dir=d,timeout=5)
    result=m.run(a)
    data=json.loads((Path(d)/"reddit-redlib-result.json").read_text(encoding="utf-8"))
    self.assertEqual(result["status"],"ok");self.assertEqual(data["comments_returned"],3)
    self.assertEqual(data["roots"],2);self.assertEqual(data["children"],1)
    self.assertFalse(data["complete"]);self.assertFalse(data["cookies_read"])
    self.assertEqual(len(calls),len(m.INSTANCES));self.assertEqual(len(data["redlib_instances"]),2)
    self.assertTrue(all(r["captcha"] for r in data["instances"][2:]))
  finally:m.run_browser=original

if __name__=="__main__":unittest.main()
