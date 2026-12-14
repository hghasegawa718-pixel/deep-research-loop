import argparse, importlib.util, json, sys, tempfile, unittest
from pathlib import Path
S=Path(__file__).resolve().parents[1]/"scripts"
spec=importlib.util.spec_from_file_location("research_instagram_igwatcher_replies",_paths.find_script(S, "research_instagram_igwatcher_replies.py"))
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)

def args(**kw):
 base=dict(url="https://www.instagram.com/p/DfajF1zvsbl/",output_dir="",proxy=None,
           timeout=10,pages=3,max_reply_roots=5,reply_pages=3,pause_seconds=0,send=False)
 base.update(kw); return argparse.Namespace(**base)

class IGWatcherReplyTests(unittest.TestCase):
 def test_shortcode_and_signature(self):
  self.assertEqual(m.shortcode("https://www.instagram.com/reel/ABC_123/?igsh=1"),"ABC_123")
  self.assertEqual(m.shortcode("DfajF1zvsbl"),"DfajF1zvsbl")
  with self.assertRaises(ValueError): m.shortcode("https://example.com/p/bad")
  self.assertEqual(m.canonical("/api/x?b=2&a=1"),"/api/x?a=1&b=2")
  sig=m.signature("tok","/api/x?a=1&b=2","1000")
  self.assertTrue(sig.startswith("v=1;j=483;t=1000;p=tok;s="))

 def test_plan_has_no_network(self):
  with tempfile.TemporaryDirectory() as d:
   r=m.run(args(output_dir=d))
   self.assertEqual(r["status"],"planned");self.assertEqual(r["network_calls"],0)
   self.assertFalse(any(Path(d).iterdir()))

 def test_crawl_replies_and_bounded_receipts(self):
  calls=[];headers_seen=[]
  def fetch(path,headers=None):
   calls.append(path);headers_seen.append(headers)
   if path==m.WIDGET_PATH: return 200,'<div data-igw-pt="pt1"></div>'
   if path.startswith(m.POST_FULL_PATH):
    return 200,json.dumps({"status":"success","data":{"id":"123_456","shortcode":"DfajF1zvsbl","comment_count":9}})
   if path.startswith(m.COMMENTS_PATH):
    if "maxId" not in path:
     return 200,json.dumps({"data":[{"pk":"c1","text":"root","username":"u1","reply_count":2},
                                     {"pk":"c2","text":"other","username":"u2","reply_count":0}],
                            "has_more":True,"nextMaxId":"cur1"})
    return 200,json.dumps({"data":[{"pk":"c3","text":"more","username":"u3","reply_count":0}],
                           "has_more":False,"nextMaxId":""})
   if path.startswith(m.REPLIES_PATH):
    if "maxId" not in path:
     return 200,json.dumps({"data":[{"pk":"r1","text":"reply","username":"u4"}],
                            "has_more":True,"nextMaxId":"rc1"})
    return 200,json.dumps({"data":[{"pk":"r2","text":"reply2","username":"u5"}],
                           "has_more":False,"nextMaxId":""})
   return 404,""
  r=m.crawl(args(),fetch)
  self.assertEqual(r["status"],"ok");self.assertEqual(len(r["top"]),3)
  self.assertEqual([x["id"] for x in r["replies"]],["r1","r2"])
  self.assertTrue(all(x["parent_id"]=="c1" for x in r["replies"]))
  self.assertEqual(len(r["top_receipts"]),2);self.assertEqual(len(r["reply_receipts"]),2)
  self.assertTrue(any("X-IGW-Sig" in (h or {}) for h in headers_seen))
  self.assertTrue(any((h or {}).get("X-IGW-TS")=="e=noload" for h in headers_seen))
  self.assertIn(m.COMMENTS_PATH+"?media_id=123_456",calls)

 def test_stop_on_unavailable_and_credential_flags(self):
  def fetch(path,headers=None):
   if path==m.WIDGET_PATH: return 200,'<div data-igw-pt="pt1"></div>'
   if path.startswith(m.POST_FULL_PATH): return 200,json.dumps({"status":"success","data":{"id":"123_456"}})
   if path.startswith(m.COMMENTS_PATH): return 200,json.dumps({"data":[],"note":"comments_unavailable"})
   return 200,"{}"
  original=m.make_fetch
  m.make_fetch=lambda proxy,timeout: fetch
  try:
   with tempfile.TemporaryDirectory() as d:
    r=m.run(args(output_dir=d,send=True,pages=1))
    self.assertEqual(r["status"],"failed")
    self.assertFalse(r["pagination"]["complete"])
    h=r["credential_handling"]
    self.assertFalse(h["user_cookie_read"]);self.assertFalse(h["captcha_solved"])
    self.assertFalse(h["public_page_token_persisted"])
    self.assertNotIn("pt1",(Path(d)/"instagram-igwatcher-replies-result.json").read_text(encoding="utf-8"))
  finally:
   m.make_fetch=original

if __name__=="__main__": unittest.main()
