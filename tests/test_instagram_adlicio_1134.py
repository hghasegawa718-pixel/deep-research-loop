import pathlib,sys,tempfile,unittest,json,argparse
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import research_instagram_adlicio as m

class T(unittest.TestCase):
 def test_normalize_url(self):
  self.assertEqual(m.normalize_url('https://www.instagram.com/p/DdG4RIxIPyf/')[1],'DdG4RIxIPyf')
  self.assertEqual(m.normalize_url('https://instagram.com/reel/ABC123/')[1],'ABC123')
  self.assertEqual(m.normalize_url('https://example.com/x'),(None,None))
 def test_run_parses_bounded_sample(self):
  payload={'ok':True,'result':{'url':'https://www.instagram.com/p/DdG4RIxIPyf/','count':2,
    'comments':[{'body':'one','author':'a','score':3,'isReply':False},
                {'body':'@a two','author':'b','score':1,'isReply':True}],
    'totalComments':590},'cached':True,'scrapedAt':'2026-11-20T00:00:00Z'}
  got={'status':200,'body':json.dumps(payload,ensure_ascii=False)}
  old=m.fetch;m.fetch=lambda url,timeout:got
  try:
   with tempfile.TemporaryDirectory() as d:
    rc=m.run(argparse.Namespace(url='https://www.instagram.com/p/DdG4RIxIPyf/',shortcode=None,output_dir=d,max_comments=10,timeout=60))
    self.assertEqual(rc,0)
    r=json.loads((pathlib.Path(d)/'instagram-adlicio-result.json').read_text(encoding='utf-8'))
    self.assertEqual(r['comment_count'],2); self.assertEqual(r['reply_count'],1)
    self.assertEqual(r['total_hint'],590); self.assertFalse(r['complete'])
    self.assertFalse(r['cookies_read']); self.assertFalse(r['browser_profile_used'])
    self.assertEqual(r['automatic_retries'],0)
    self.assertEqual(r['sha256'],__import__('hashlib').sha256((pathlib.Path(d)/'api-response.json').read_bytes()).hexdigest())
  finally:
   m.fetch=old
if __name__=='__main__': unittest.main()
