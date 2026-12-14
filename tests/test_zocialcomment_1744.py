import argparse, importlib.util, json, sys, tempfile, unittest
from pathlib import Path
S=Path(__file__).resolve().parents[1]/"scripts"
spec=importlib.util.spec_from_file_location("research_zocialcomment_comments",_paths.find_script(S, "research_zocialcomment_comments.py"))
z=importlib.util.module_from_spec(spec);sys.modules[spec.name]=z;spec.loader.exec_module(z)

def args(**kw):
 base=dict(url="https://www.instagram.com/p/ABC/",platform=None,output_dir="",proxy=None,
           timeout=10,poll_attempts=3,poll_interval=0,send=False)
 base.update(kw); return argparse.Namespace(**base)

class ZocialTests(unittest.TestCase):
 def test_platform_and_plan(self):
  self.assertEqual(z.infer_platform("https://www.instagram.com/p/ABC/"),"instagram")
  self.assertEqual(z.infer_platform("https://fb.watch/abc"),"facebook")
  self.assertIsNone(z.infer_platform("https://example.com/x"))
  with tempfile.TemporaryDirectory() as d:
   r=z.run(args(output_dir=d))
   self.assertEqual(r["status"],"planned");self.assertEqual(r["network_calls"],0)
   self.assertFalse(r["credential_handling"]["user_cookie_read"])
   self.assertFalse(any(Path(d).iterdir()))

 def test_export_happy_path(self):
  calls=[]
  def fetch(method,path,payload=None):
   calls.append((method,path,payload))
   if path=="/api/guest-export/count":
    return 200,json.dumps({"status":"success","data":{"ids":["id1"],"downloadToken":"t0","totalComments":14707,"totalReplies":3}})
   if path=="/api/guest-export/start-free":
    self.assertEqual(payload,{"guestExportIds":["id1"]});return 200,json.dumps({"status":"success","data":{"downloadToken":"t1"}})
   if path=="/api/guest-export/t1":
    return 200,json.dumps({"status":"success","data":{"status":"COMPLETED","totalComments":100}})
   if path.startswith("/api/guest-export/t1/download"):
    return 200,json.dumps([{"id":"c1","text":"hi","author_name":"a","reply_to_id":"","reactions_like":5}])
   return 404,""
  a=args(output_dir="",send=True,poll_attempts=2)
  r=z.export(a,"instagram",fetch)
  self.assertEqual(r["status"],"ok");self.assertEqual(r["comments_returned"],1)
  self.assertEqual(r["reported_count"],14707);self.assertEqual(r["comments"][0]["body"],"hi")
  self.assertEqual([p for m,p,_ in calls],["/api/guest-export/count","/api/guest-export/start-free","/api/guest-export/t1","/api/guest-export/t1/download?format=json&mode=raw&includeReplies=1"])

 def test_native_social_row_identity(self):
  row=z.normalize_comment({"pk":"12345","text":"hi","user":{"username":"someone","id":"99"},
                           "created_at":1,"comment_like_count":3},"https://www.instagram.com/p/ABC/","instagram")
  self.assertEqual(row["id"],"12345")
  self.assertEqual(row["author"],"someone")
  self.assertEqual(row["author_id"],"99")

 def test_no_retry_on_limit(self):
  calls=[]
  def fetch(method,path,payload=None):
   calls.append(path);return 429,json.dumps({"statusMessage":"free daily limit"})
  r=z.export(args(send=True),"x",fetch)
  self.assertEqual(r["status"],"failed");self.assertEqual(r["stage"],"count")
  self.assertEqual(len(calls),1)

if __name__=="__main__": unittest.main()
