import pathlib,sys,unittest,json
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import research_bilibili_dynamic_comments as m
PAGE=json.dumps({"code":0,"data":{"replies":[{"rpid":1,"member":{"uname":"a"},"content":{"message":"root"},"replies":[{"rpid":2,"member":{"uname":"b"},"content":{"message":"child"}}]}],"cursor":{"all_count":2,"next":2,"is_end":False}}}).encode()
LAST=json.dumps({"code":0,"data":{"replies":[{"rpid":2,"member":{"uname":"b"},"content":{"message":"child"}}],"cursor":{"all_count":2,"next":2,"is_end":True}}}).encode()
class T(unittest.TestCase):
 def test_pages_and_children(self):
  urls=[]
  def fake(url,proxy,timeout):
   urls.append(url);return {'raw':PAGE if 'next=0' in url else LAST,'status':200}
  old=m.get;m.get=fake
  try:r=m.collect('415253806',11,None,5,[3],3)
  finally:m.get=old
  self.assertEqual(r['roots_read'],2)
  self.assertEqual(r['comment_count_hint'],2)
  self.assertTrue(any(x['text']=='child' for x in r['comments']))
  self.assertEqual(len(r['receipts']),2)
  self.assertFalse(r['complete'])
 def test_type_fallback(self):
  calls=[]
  def fake(url,proxy,timeout):
   calls.append(url)
   raw=json.dumps({'code':-404,'data':None}).encode() if 'type=1&' in url else PAGE
   return {'raw':raw,'status':200}
  old=m.get;m.get=fake
  try:r=m.collect('oid',1,None,5,[3],2)
  finally:m.get=old
  self.assertEqual(r['reply_type'],11)
  self.assertTrue(any('type=1&' in u for u in calls))
if __name__=='__main__': unittest.main()
