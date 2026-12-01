import argparse
import pathlib,sys,tempfile,unittest,json,hashlib,base64
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import research_baidu_map_comments as m
import research_baidu_map_places as p

ROOT1=json.dumps({"result":{"data":{"totalNum":28,"comment_list":[
 {"cmt_id":"1","content":base64.b64encode('好评'.encode()).decode(),"user_name":base64.b64encode('用户甲'.encode()).decode(),"date":"2026-01-01","overall_rating":5},
 {"cmt_id":"2","content":"plain text","cn_name":"用户乙","date":"2026-01-02","overall_rating":4}]}}}).encode()
ROOT2=json.dumps({"result":{"data":{"totalNum":28,"comment_list":[
 {"cmt_id":"2","content":"plain text","cn_name":"用户乙","date":"2026-01-02","overall_rating":4},
 {"cmt_id":"3","content":"third","cn_name":"用户丙","date":"2026-01-03","overall_rating":3}]}}}).encode()

class T(unittest.TestCase):
 def test_decode_and_places(self):
  self.assertEqual(m.decode_text(base64.b64encode('好评'.encode()).decode()),'好评')
  self.assertEqual(m.decode_text('plain'),'plain')
  self.assertEqual(m.decode_text(123),123)
  self.assertEqual(p.decode_text(base64.b64encode('好评'.encode()).decode()),'好评')
 def test_collect_and_receipts(self):
  calls=[]
  def fake(url,referer,proxy,timeout):
   calls.append(url)
   raw=ROOT1 if 'tab=1' in url else ROOT2
   return {'raw':raw,'status':200,'error':None}
  old=m.fetch; m.fetch=fake
  try:
   with tempfile.TemporaryDirectory() as d:
    out=pathlib.Path(d)
    a=m.poi_uid('https://ugc.map.baidu.com/cube/comment/choicepage?tab=1&uid=6b3f478ebf5dd0723310af64')
    self.assertEqual(a,'6b3f478ebf5dd0723310af64')
    sys.argv=['x','--uid',a,'--output-dir',str(out),'--tabs','1,2']
    m.run(m.parser.parse_args() if hasattr(m,'parser') else self.fake_args(a,out))
  finally: m.fetch=old
 def fake_args(self,uid,out):
  import argparse
  return argparse.Namespace(uid=uid,url=None,output_dir=str(out),proxy=None,timeout=5,tabs=[1,2])

 def test_sort_sweep(self):
  self.assertEqual(m.parse_sorts('1-3,7'),[1,2,3,7])
  old=m.fetch
  m.fetch=lambda url,referer,proxy,timeout:{'raw':ROOT1 if 'comment_sort=1' in url else ROOT2,'status':200,'error':None}
  try:
   with tempfile.TemporaryDirectory() as d:
    out=pathlib.Path(d)
    a=argparse.Namespace(uid='6b3f478ebf5dd0723310af64',url=None,output_dir=str(out),proxy=None,timeout=5,tabs=[1],sorts='1-2')
    m.run(a)
    r=json.loads((out/'baidu-map-comments-result.json').read_text(encoding='utf-8'))
    self.assertEqual(r['sorts'],[1,2]); self.assertEqual(r['comments_read'],3)
    self.assertTrue(any(x['sort']==2 for x in r['receipts']))
  finally: m.fetch=old


if __name__=='__main__': unittest.main()
