import pathlib,sys,tempfile,unittest,json,hashlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import research_smzdm_comments as m

ROOT1=json.dumps({"error_code":0,"data":{"total":2,"total_root":2,"rows":[
 {"comment_id":101,"content":"root1","display_name":"a","child_total":1,"creation_time":"t1"},
 {"comment_id":102,"content":"root2","display_name":"b","child_total":0}],"next_comment_id":102,"next_sort_v2":0,"next_self_id":0,"next_has_fold_comment":0}}).encode()
ROOT2=json.dumps({"error_code":0,"data":{"total":2,"total_root":2,"rows":[
 {"comment_id":103,"content":"root3","display_name":"c","child_total":0}],"next_comment_id":0}}).encode()
REPLY=json.dumps({"error_code":0,"data":{"total":1,"rows":[
 {"comment_id":201,"content":"child","display_name":"d","child_total":0}]}}).encode()

class T(unittest.TestCase):
 def test_ids_and_channel(self):
  self.assertEqual(m.article_id('https://post.smzdm.com/p/apqv7447/'),'apqv7447')
  self.assertEqual(m.article_id('apqv7447'),'apqv7447')
  old=m.get
  m.get=lambda u,p,t,r:{'raw':b'<script>{"channel_id":"6"}</script>','status':200}
  try:
   self.assertEqual(m.detect_channel('', 'apqv7447', None, 10),6)
  finally:
   m.get=old
 def test_collect(self):
  calls=[]
  def fake(url,proxy,timeout,referer):
   calls.append(url)
   if 'root_id=0' in url:
    raw=ROOT1 if 'comment_id=' not in url else ROOT2
   else:
    raw=REPLY
   return {'raw':raw,'status':200}
  old=m.get
  m.get=fake
  try:
   with tempfile.TemporaryDirectory() as d:
    out=pathlib.Path(d)
    r=m.collect('apqv7447',6,None,10,5,3,out)
    self.assertEqual(r['roots_read'],3)
    self.assertEqual(r['replies_read'],1)
    self.assertEqual(r['root_hint'],2)
    self.assertEqual(r['reply_hint'],1)
    self.assertFalse(r['complete'])
    self.assertFalse(r['cookies_read'])
    self.assertEqual(r['automatic_retries'],0)
    self.assertEqual(len(r['receipts']),3)
    for rec in r['receipts']:
     p=out/rec['file']
     self.assertTrue(p.exists())
     self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),rec['sha256'])
    self.assertTrue(any('comment_id=101' in u for u in calls))
    self.assertTrue(any('root_id=101' in u for u in calls))
  finally:
   m.get=old
if __name__=='__main__': unittest.main()
