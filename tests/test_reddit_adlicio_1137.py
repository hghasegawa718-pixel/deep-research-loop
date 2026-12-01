import pathlib,sys,tempfile,unittest,json,argparse,hashlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import research_reddit_adlicio as m

class T(unittest.TestCase):
 def test_normalize_url(self):
  u,i=m.normalize_url('https://www.reddit.com/r/Test/comments/abc123/title/')
  self.assertEqual(i,'abc123'); self.assertTrue(u.startswith('https://www.reddit.com/r/Test/comments/abc123/'))
  self.assertEqual(m.normalize_url('https://example.com/x'),(None,None))
 def test_run_parses_depth_tree(self):
  payload={'ok':True,'result':{'kind':'post','more':0,'post':{'id':'abc123','comments':42},
    'comments':[{'id':'a','body':'root','depth':0},{'id':'b','body':'child','depth':1}]},'cached':True,'scrapedAt':'2026-11-20T00:00:00Z'}
  got={'status':200,'body':json.dumps(payload,ensure_ascii=False)}
  old=m.fetch;m.fetch=lambda url,timeout:got
  try:
   with tempfile.TemporaryDirectory() as d:
    rc=m.run(argparse.Namespace(url='https://www.reddit.com/r/Test/comments/abc123/title/',post_id=None,output_dir=d,max_comments=10,timeout=60))
    self.assertEqual(rc,0)
    r=json.loads((pathlib.Path(d)/'reddit-adlicio-result.json').read_text(encoding='utf-8'))
    self.assertEqual(r['comment_count'],2); self.assertEqual(r['comment_hint'],42)
    self.assertEqual(r['depth_histogram'],{'0':1,'1':1}); self.assertFalse(r['complete'])
    self.assertFalse(r['cookies_read']); self.assertFalse(r['browser_profile_used'])
    self.assertEqual(r['automatic_retries'],0)
    self.assertEqual(r['sha256'],hashlib.sha256((pathlib.Path(d)/'api-response.json').read_bytes()).hexdigest())
  finally:
   m.fetch=old
if __name__=='__main__': unittest.main()
