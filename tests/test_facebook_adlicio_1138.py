import pathlib,sys,tempfile,unittest,json,argparse,hashlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import research_facebook_adlicio as m

class T(unittest.TestCase):
 def test_normalize_url_and_body(self):
  u,i=m.normalize_url('https://www.facebook.com/NASA/posts/1587860636042640')
  self.assertEqual(i,'1587860636042640'); self.assertTrue('facebook.com' in u)
  self.assertEqual(m.normalize_url('https://example.com/x'),(None,None))
 def test_run_parses_bounded_comments(self):
  payload={'ok':True,'result':{'url':'https://www.facebook.com/NASA/posts/1','count':2,'source':'facebook',
    'comments':[{'body':'one','author':'a','score':5},{'body':'two','author':'b','score':1}]},'cached':True}
  got={'status':200,'body':json.dumps(payload,ensure_ascii=False)}
  old=m.fetch;m.fetch=lambda url,timeout:got
  try:
   with tempfile.TemporaryDirectory() as d:
    rc=m.run(argparse.Namespace(url='https://www.facebook.com/NASA/posts/1',post_id=None,output_dir=d,max_comments=10,timeout=60))
    self.assertEqual(rc,0)
    r=json.loads((pathlib.Path(d)/'facebook-adlicio-result.json').read_text(encoding='utf-8'))
    self.assertEqual(r['comment_count'],2); self.assertEqual(r['comment_hint'],2)
    self.assertEqual(r['tool'],'facebook-scraper'); self.assertFalse(r['complete'])
    self.assertFalse(r['cookies_read']); self.assertFalse(r['browser_profile_used'])
    self.assertEqual(r['automatic_retries'],0)
    self.assertEqual(r['sha256'],hashlib.sha256((pathlib.Path(d)/'api-response.json').read_bytes()).hexdigest())
  finally:
   m.fetch=old

 def test_rate_limit_is_surfaced_not_unknown(self):
  payload={'ok':False,'code':'rate_limited','retryAfterMs':3073475,'error':'Too many tries from this network.'}
  got={'status':429,'body':json.dumps(payload,ensure_ascii=False)}
  old=m.fetch;m.fetch=lambda url,timeout:got
  try:
   with tempfile.TemporaryDirectory() as d:
    m.run(argparse.Namespace(url='https://www.facebook.com/NASA/posts/1',post_id=None,output_dir=d,max_comments=10,timeout=60))
    r=json.loads((pathlib.Path(d)/'facebook-adlicio-result.json').read_text(encoding='utf-8'))
    self.assertTrue(r['rate_limited']); self.assertEqual(r['error_code'],'rate_limited')
    self.assertEqual(r['retry_after_ms'],3073475); self.assertFalse(r['ok'])
    self.assertFalse(r['complete']); self.assertEqual(r['http_status'],429)
  finally:
   m.fetch=old
if __name__=='__main__': unittest.main()
