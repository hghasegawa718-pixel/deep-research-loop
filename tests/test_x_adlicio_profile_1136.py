import pathlib,sys,tempfile,unittest,json,argparse,hashlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import research_x_adlicio_profile as m

class T(unittest.TestCase):
 def test_normalize_url(self):
  self.assertEqual(m.normalize_url('https://x.com/levelsio')[1],'levelsio')
  self.assertEqual(m.normalize_url('https://twitter.com/levelsio/status/1')[1],'levelsio')
  self.assertEqual(m.normalize_url('@levelsio')[1],'levelsio')
  self.assertEqual(m.normalize_url('https://example.com/x'),(None,None))
 def test_run_parses_bounded_profile(self):
  payload={'ok':True,'result':{'kind':'profile','profile':{'handle':'levelsio','posts':183082,'followers':9},
    'posts':[{'id':'1','text':'one','likes':5},{'id':'2','text':'two','likes':1}]},'cached':False,'scrapedAt':'2026-11-20T00:00:00Z'}
  got={'status':200,'body':json.dumps(payload,ensure_ascii=False)}
  old=m.fetch;m.fetch=lambda url,timeout:got
  try:
   with tempfile.TemporaryDirectory() as d:
    rc=m.run(argparse.Namespace(url='https://x.com/levelsio',handle=None,output_dir=d,max_posts=10,timeout=60))
    self.assertEqual(rc,0)
    r=json.loads((pathlib.Path(d)/'x-adlicio-result.json').read_text(encoding='utf-8'))
    self.assertEqual(r['kind'],'profile'); self.assertEqual(r['post_count'],2); self.assertEqual(r['post_hint'],183082)
    self.assertFalse(r['complete']); self.assertFalse(r['cookies_read']); self.assertFalse(r['browser_profile_used'])
    self.assertEqual(r['automatic_retries'],0)
    self.assertEqual(r['sha256'],hashlib.sha256((pathlib.Path(d)/'api-response.json').read_bytes()).hexdigest())
  finally:
   m.fetch=old
if __name__=='__main__': unittest.main()
