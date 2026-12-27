import sys,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'scripts'))
import research_amap_review_gate as a

class Amap102(unittest.TestCase):
 def test_sanitize(self):
  s='x5secdata=xg404179abc&x5step=2'
  self.assertEqual(a.sanitize(s),'x5secdata=<redacted>&x5step=2')
 def test_challenge_boundary(self):
  args=type('A',(),{'poi_id':'B00155E7A7','output_dir':None,'proxy':None,'timeout':90})()
  with tempfile.TemporaryDirectory() as d:
   args.output_dir=d
   fake={'network':[{'status':200,'url':'https://www.amap.com/ssr/api/getPoiComment?id=B00155E7A7&x5secdata=abcdef','body':'{"ret":["FAIL_SYS_USER_VALIDATE"],"data":{"url":"https://www.amap.com/_____tmd_____/punish?x5secdata=abcdef"}}'}],'url':'https://www.amap.com/ssr/place/B00155E7A7'}
   with patch.object(a,'capture',return_value=fake), patch.object(a,'app_protocol_reviews',side_effect=RuntimeError("mock-fallback-down")):
    self.assertEqual(a.run(args),0)
   r=json.loads((Path(d)/'amap-review-gate-result.json').read_text(encoding='utf-8'))
   self.assertEqual(r['classification'],'anti_automation_challenge')
   self.assertFalse(r['complete'])
   self.assertNotIn('abcdef',json.dumps(r,ensure_ascii=False))
   self.assertNotIn('abcdef',(Path(d)/'amap-api-1.txt').read_text(encoding='utf-8'))
   self.assertTrue(r['receipts'][0]['raw_sha256'])

if __name__=='__main__':unittest.main()
