import pathlib,sys,tempfile,unittest,json,hashlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import research_smzdm_comments as m

class T(unittest.TestCase):
 def test_first_root_request_includes_folded_comments(self):
  calls=[]
  def fake(url,proxy,timeout,referer):
   calls.append(url)
   if 'root_id=0' in url and 'comment_id=' not in url:
    raw=json.dumps({"error_code":0,"data":{"total_root":1,"rows":[{"comment_id":7,"child_total":0}],"next_comment_id":0}}).encode()
   elif 'root_id=7' in url:
    raw=json.dumps({"error_code":0,"data":{"total":0,"rows":[]}}).encode()
   else:
    raw=b'{"error_code":-1,"data":{}}'
   return {'raw':raw,'status':200}
  old=m.get; m.get=fake
  try:
   with tempfile.TemporaryDirectory() as d:
    r=m.collect('apqv7447',6,None,10,3,3,pathlib.Path(d))
    self.assertEqual(r['roots_read'],1)
    self.assertTrue(any('is_fold_comment=0' in u for u in calls))
    self.assertTrue(all('is_fold_comment=-1' not in u or 'root_id=7' in u for u in calls))
    self.assertFalse(r['complete'])
  finally: m.get=old
if __name__=='__main__': unittest.main()
