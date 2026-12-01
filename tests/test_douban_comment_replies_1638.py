import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import research_douban_comment_replies as m
COMMENTS=b'{"comments":[{"id":"1","text":"root","author":{"name":"a"}}],"total":1}'
SINGLE=b'{"comment":{"id":"1","replies":[{"id":"2","text":"child","author":{"name":"b"},"parent_comment_id":"1"}],"total_replies":1}}'
class T(unittest.TestCase):
 def test_topic_id(self):
  self.assertEqual(m.topic_id('https://www.douban.com/group/topic/506062472/?_spm_id=x'),'506062472')
  self.assertEqual(m.topic_id('506062472'),'506062472')
 def test_replies_payload(self):
  calls=[]
  def fake(url,proxy,timeout,referer):
   calls.append(url)
   raw=COMMENTS if '/comments?' in url else SINGLE
   return {'raw':raw,'status':200}
  old=m.get;m.get=fake
  try:
   r=m.collect('506062472',None,10,10,10)
  finally:
   m.get=old
  self.assertEqual(r['roots_read'],1)
  self.assertEqual(r['replies_read'],1)
  self.assertEqual(r['replies'][0]['text'],'child')
  self.assertEqual(r['reply_hint'],1)
  self.assertFalse(r['complete'])
  self.assertTrue(all(set(('endpoint','status','bytes','sha256'))<=set(x) for x in r['receipts']))
  self.assertEqual(len(calls),2)
if __name__=='__main__': unittest.main()
