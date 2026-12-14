import importlib.util,json,sys,unittest
from pathlib import Path
S=Path(__file__).resolve().parents[1]/"scripts"

def load(name):
 spec=importlib.util.spec_from_file_location(name,_paths.find_script(S, name + ".py"));m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m

ad=load("research_adlicio_comments")
an=load("research_anon_tweet")

class AdlicioTests(unittest.TestCase):
 def test_request_and_url_guard(self):
  def fetch(path,payload):
   self.assertEqual(path,"instagram-comment-viewer")
   self.assertTrue(payload["url"].startswith("https://www.instagram.com/p/"))
   return 200,json.dumps({"ok":True,"result":{"comments":[{"body":"hi","author":"a","score":3,"isReply":False}],"totalComments":99,"hasMore":True}})
  r=ad.request("instagram","https://www.instagram.com/p/ABCde123/",fetch)
  self.assertEqual(r["comments_returned"],1)
  self.assertTrue(r["has_more"])
  self.assertEqual(r["total_comments_hint"],99)
  self.assertEqual(ad.request("tiktok","https://example.com/x",fetch)["error"],"public_url_pattern_mismatch")

class AnonCursorTests(unittest.TestCase):
 def test_empty_batch_stops_cursor(self):
  calls=[]
  def fetch(path):
   calls.append(path)
   if len(calls)==1: return 200,json.dumps({"tweets":[{"id_str":"1","text":"a"}],"nextCursor":"C"})
   return 200,json.dumps({"tweets":[],"nextCursor":"C2"})
  r=an.crawl("replies",fetch,identifier="123456789",pages=3)
  self.assertEqual(len(r["items"]),1)
  self.assertEqual(r["pages_read"],2)
  self.assertIsNone(r["next_cursor_pending"])

if __name__=="__main__": unittest.main()
