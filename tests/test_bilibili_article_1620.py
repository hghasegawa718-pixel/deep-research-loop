import sys,unittest,json,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"scripts"))
import research_bilibili_article as a

class BiliArticle1620(unittest.TestCase):
 def test_parse_id(self):
  self.assertEqual(a.parse_article_id("https://www.bilibili.com/read/cv10879485/"),"10879485")
  self.assertEqual(a.parse_article_id("10879485"),"10879485")
  self.assertIsNone(a.parse_article_id("https://example.com/nope"))
 def test_normalize(self):
  art=a.normalize_article({"data":{"id":42,"title":"T","author":{"name":"A","mid":7},
   "stats":{"view":9,"reply":2},"content":"<p>hello<br>world</p>"}})
  self.assertEqual(art["author"],"A");self.assertEqual(art["body_text"],"hello\nworld")
  self.assertEqual(art["stats_hint"]["view"],9)
  reps=a.normalize_replies({"data":{"replies":[{"rpid":1,"member":{"uname":"u"},
   "content":{"message":"hi"},"ctime":123}],"top_replies":[]}})
  self.assertEqual(len(reps),1);self.assertEqual(reps[0]["body"],"hi")
 def test_run_accepts_zero_api_code(self):
  article=json.dumps({"code":0,"data":{"id":42,"title":"T","content":"<p>body</p>"}}).encode()
  replies=json.dumps({"code":0,"data":{"replies":[],"cursor":{"next":0,"is_end":True}}}).encode()
  args=type("A",(),{"url":"https://www.bilibili.com/read/cv42/","article_id":None,
   "output_dir":None,"proxy":None,"sort":3,"comment_pages":1,"timeout":30,"max_retries":1})()
  with tempfile.TemporaryDirectory() as d:
   args.output_dir=d
   with patch.object(a,"fetch",side_effect=[{"http_status":200,"raw":article,"error":None},
                                             {"http_status":200,"raw":replies,"error":None}]):
    self.assertEqual(a.run(args),0)

 def test_retry_on_rate_limit(self):
  import json,tempfile
  from unittest.mock import patch
  limited=json.dumps({"code":-509,"message":"too many requests"}).encode()
  article=json.dumps({"code":0,"data":{"id":42,"title":"T","content":"<p>body</p>"}}).encode()
  replies=json.dumps({"code":0,"data":{"replies":[],"cursor":{"next":0,"is_end":True}}}).encode()
  args=type("A",(),{"url":"https://www.bilibili.com/read/cv42/","article_id":None,
   "output_dir":None,"proxy":None,"sort":3,"comment_pages":1,"timeout":30,"max_retries":1})()
  with tempfile.TemporaryDirectory() as d:
   args.output_dir=d
   with patch.object(a.time,"sleep",return_value=None),patch.object(a,"fetch",side_effect=[
    {"http_status":200,"raw":limited,"error":None},
    {"http_status":200,"raw":article,"error":None},
    {"http_status":200,"raw":replies,"error":None}]):
    self.assertEqual(a.run(args),0)
   result=json.load(open(d+"/bilibili-article-result.json",encoding="utf-8"))
   self.assertEqual(result["automatic_retries"],1)

if __name__=="__main__":unittest.main()
