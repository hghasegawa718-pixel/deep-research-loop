import sys,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'scripts'))
import research_jd_comment_gate as j

class Jd1103(unittest.TestCase):
 def test_sanitize(self):
  s='h5st=abc123&uuid=999&x-api-eid-token=xyz&build=100000'
  out=j.sanitize(s)
  for v in ('abc123','999','xyz'):
   self.assertNotIn(v,out)
  self.assertIn('h5st=<redacted>',out)
 def test_frequency_boundary(self):
  args=type('A',(),{'sku':'100012043978','output_dir':None,'proxy':None,'timeout':90})()
  with tempfile.TemporaryDirectory() as d:
   args.output_dir=d
   fake={'network':[{'status':403,'url':'https://api.m.jd.com/?functionId=getLegoWareDetailComment&h5st=secret','body':'The Request Forbidden'}],'url':'https://pc-frequent-pro.pf.jd.com/?from=pc_item&reason=403'}
   with patch.object(j,'capture',return_value=fake):
    self.assertEqual(j.run(args),0)
   r=json.loads((Path(d)/'jd-comment-gate-result.json').read_text(encoding='utf-8'))
   self.assertEqual(r['classification'],'frequency_control_or_login_gate')
   self.assertFalse(r['complete'])
   self.assertNotIn('secret',json.dumps(r,ensure_ascii=False))
   self.assertTrue(r['receipts'][0]['raw_sha256'])
 def test_public_response(self):
  self.assertEqual(j.classify('{"comments":[]}',200,'https://item.jd.com/1.html'),'public_comment_response')

if __name__=='__main__':unittest.main()
