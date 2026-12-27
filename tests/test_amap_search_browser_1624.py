import sys,unittest,json,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"scripts"))
import research_amap_search_browser as a

class Amap1624(unittest.TestCase):
 def test_sanitize(self):
  self.assertEqual(a.sanitize('x?x5secdata=abc&y=1'),'x?x5secdata=<redacted>&y=1')
 def test_classification(self):
  args=type('A',(),{'query':'火锅','city':'110000','output_dir':None,'proxy':None,'timeout':90})()
  with tempfile.TemporaryDirectory() as d:
   args.output_dir=d
   with patch.object(a,'capture',return_value={'network':[{'status':200,'body':'{"ret":["FAIL_SYS_USER_VALIDATE"],"data":{"url":"https://x/?x5secdata=abc"}}','url':'https://www.amap.com/service/poiInfo?x5secdata=abc'}],'url':'https://www.amap.com/'}):
    self.assertEqual(a.run(args),0)
   r=json.loads((Path(d)/'amap-search-result.json').read_text(encoding='utf-8'))
   self.assertEqual(r['classification'],'anti_automation_challenge')
   self.assertNotIn('abc',json.dumps(r))

if __name__=='__main__':unittest.main()
