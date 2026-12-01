import pathlib,sys,tempfile,unittest,json,hashlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import research_zhihu_comments as m

P1=json.dumps({"common_counts":3,"featured_counts":0,"collapsed_counts":0,
 "paging":{"is_end":False,"totals":3,"next":"https://www.zhihu.com/api/v4/answers/42/comments?limit=2&offset=2&order=normal&status=open"},
 "data":[{"id":1,"content":"<p>one</p>","author":{"member":{"name":"a"}},"vote_count":2,"created_time":1},
         {"id":2,"content":"<p>two</p>","reply_to_author":{"member":{"name":"b"}},"created_time":2}]}).encode()
P2=json.dumps({"common_counts":3,"paging":{"is_end":True,"totals":3,"next":""},
 "data":[{"id":3,"content":"three","created_time":3}]}).encode()

class T(unittest.TestCase):
 def test_answer_id(self):
  self.assertEqual(m.answer_id('https://www.zhihu.com/question/1/answer/42'),'42')
  self.assertEqual(m.answer_id('https://www.zhihu.com/tardis/landing/zm/ans/42'),'42')
  self.assertEqual(m.answer_id('42'),'42')
 def test_collect(self):
  calls=[]
  def fake(url,proxy,timeout,referer):
   calls.append(url)
   return {'raw':P1 if 'offset=0' in url else P2,'status':200}
  old=m.get;m.get=fake
  try:
   with tempfile.TemporaryDirectory() as d:
    out=pathlib.Path(d)
    r=m.collect('42',None,10,2,5,out)
    self.assertEqual(r['comments_read'],3)
    self.assertEqual(r['hints']['common_counts'],3)
    self.assertEqual(r['pages'],2)
    self.assertFalse(r['complete'])
    self.assertFalse(r['cookies_read'])
    self.assertEqual(r['automatic_retries'],0)
    self.assertEqual(r['comments'][0]['text'],'one')
    self.assertEqual(r['comments'][1]['reply_to'],'b')
    self.assertEqual(len(r['receipts']),2)
    for rec in r['receipts']:
     p=out/rec['file'];self.assertTrue(p.exists())
     self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),rec['sha256'])
    self.assertTrue(all('X-Requested-With' not in u for u in calls))
    self.assertTrue('status=open' in calls[0] and 'order=normal' in calls[0])
  finally:
   m.get=old
if __name__=='__main__': unittest.main()
