import sys,unittest,json,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"scripts"))
import research_kuaishou_h5_photo as k

class Kuaishou1622(unittest.TestCase):
 def test_parse_id(self):
  self.assertEqual(k.parse_photo_id('https://www.kuaishou.com/short-video/3x5pf8ia4zc76tc'),'3x5pf8ia4zc76tc')
 def test_normalize(self):
  d=k.normalize({'result':1,'photo':{'photoId':'p','caption':'C','viewCount':10,'mainMvUrls':['u']},'counts':{'fanCount':5}})
  self.assertEqual(d['caption'],'C');self.assertEqual(d['view_count_hint'],10);self.assertEqual(d['media_urls'],['u'])
 def test_boundary_recorded(self):
  info=json.dumps({'result':1,'photo':{'photoId':'p','caption':'C'}}).encode()
  boundary=b'{"result":2}'
  args=type('A',(),{'url':None,'photo_id':'3x5pf8ia4zc76tc','output_dir':None,'proxy':None,'probe_comments':True,'timeout':30})()
  with tempfile.TemporaryDirectory() as d:
   args.output_dir=d
   with patch.object(k,'post',side_effect=[{'http_status':200,'raw':info,'error':None},{'http_status':200,'raw':boundary,'error':None}]):
    self.assertEqual(k.run(args),0)
   r=json.loads((Path(d)/'kuaishou-photo-result.json').read_text(encoding='utf-8'))
   self.assertEqual(r['comment_boundary']['classification'],'site_signature_required')

if __name__=='__main__':unittest.main()
