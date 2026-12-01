import pathlib,sys,tempfile,unittest,json,argparse
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import research_mafengwo_weng as m

MD = """Title: test note
URL Source: https://m.mafengwo.cn/mweng/wengdetailssr/weng?id=123456

Markdown Content:
一些正文

弟弟：
👍

mcma：
赞！

查看 26 条评论
""".encode("utf-8")

class T(unittest.TestCase):
 def test_canonical_ssr_first_and_bounded_comments(self):
  calls=[]
  def fake(url,proxy,timeout):
   calls.append(url)
   return {"error":None,"http_status":200,"final_url":url,"raw":MD,
           "reader":"https://r.jinaai.cn/","reader_attempts":[],
           "endpoint_failover_attempts":0,"truncated":False}
  old=m.fetch;m.fetch=fake
  try:
   with tempfile.TemporaryDirectory() as d:
    args=argparse.Namespace(note="123456",url=None,output_dir=d,proxy=None,timeout=30)
    rc=m.run(args)
    self.assertEqual(rc,0)
    result=json.loads((pathlib.Path(d)/'mafengwo-weng-result.json').read_text(encoding='utf-8'))
    self.assertEqual(calls[0],'https://m.mafengwo.cn/mweng/wengdetailssr/weng?id=123456')
    self.assertEqual(result['target_url'],calls[0])
    self.assertEqual(result['fallback_url'],'https://m.mafengwo.cn/weng/detail?id=123456')
    self.assertEqual(result['extracted']['comment_count'],2)
    self.assertEqual(result['extracted']['comment_hint'],26)
    self.assertFalse(result['complete'])
    self.assertFalse(result['cookies_read'])
    self.assertEqual(len(calls),1)
  finally:
   m.fetch=old
 def test_fallback_when_canonical_fails(self):
  calls=[]
  def fake(url,proxy,timeout):
   calls.append(url)
   if 'wengdetailssr' in url:
    return {"error":"timeout","http_status":None,"final_url":None,"raw":b"",
            "reader":None,"reader_attempts":[],"endpoint_failover_attempts":0,"truncated":False}
   return {"error":None,"http_status":200,"final_url":url,"raw":MD,
           "reader":"https://r.jinaai.cn/","reader_attempts":[],
           "endpoint_failover_attempts":0,"truncated":False}
  old=m.fetch;m.fetch=fake
  try:
   with tempfile.TemporaryDirectory() as d:
    args=argparse.Namespace(note="123456",url=None,output_dir=d,proxy=None,timeout=30)
    rc=m.run(args)
    self.assertEqual(rc,0)
    self.assertEqual(len(calls),2)
    self.assertEqual(calls[1],'https://m.mafengwo.cn/weng/detail?id=123456')
  finally:
   m.fetch=old
if __name__=='__main__': unittest.main()
