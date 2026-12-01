import pathlib,sys,tempfile,unittest,json,argparse,hashlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import research_tiktok_adlicio as m

class T(unittest.TestCase):
 def test_normalize_url(self):
  self.assertEqual(m.normalize_url('https://www.tiktok.com/@tiktok/video/7304809083817774382')[1],'7304809083817774382')
  self.assertEqual(m.normalize_url('https://tiktok.com/video/123'),('https://www.tiktok.com/video/123','123'))
  self.assertEqual(m.normalize_url('https://example.com/x'),(None,None))
 def test_run_parses_bounded_sample(self):
  payload={'ok':True,'result':{'url':'https://www.tiktok.com/video/123','count':2,
    'comments':[{'body':'one','author':'a','score':5,'isReply':False},
                {'body':'two','author':'b','score':1,'isReply':False}],
    'totalComments':3026},'cached':True,'scrapedAt':'2026-11-20T00:00:00Z'}
  got={'status':200,'body':json.dumps(payload,ensure_ascii=False)}
  old=m.fetch;m.fetch=lambda url,timeout:got
  try:
   with tempfile.TemporaryDirectory() as d:
    rc=m.run(argparse.Namespace(url='https://www.tiktok.com/video/123',video_id=None,output_dir=d,max_comments=10,timeout=60))
    self.assertEqual(rc,0)
    r=json.loads((pathlib.Path(d)/'tiktok-adlicio-result.json').read_text(encoding='utf-8'))
    self.assertEqual(r['comment_count'],2); self.assertEqual(r['total_hint'],3026)
    self.assertFalse(r['complete']); self.assertFalse(r['cookies_read'])
    self.assertFalse(r['browser_profile_used']); self.assertEqual(r['automatic_retries'],0)
    self.assertEqual(r['sha256'],hashlib.sha256((pathlib.Path(d)/'api-response.json').read_bytes()).hexdigest())
  finally:
   m.fetch=old
if __name__=='__main__': unittest.main()
