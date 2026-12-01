import sys,unittest,json,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"scripts"))
import research_xianyu_item_mtop as x

class Xianyu1622(unittest.TestCase):
 def test_parse_id(self):
  self.assertEqual(x.parse_item_id('https://www.goofish.com/item?id=843689572363'),'843689572363')
 def test_normalize(self):
  d=x.normalize({'ret':['SUCCESS::调用成功'],'data':{'itemId':'1','title':'T','description':'D','reservePrice':'88.00','imageInfos':['a','b']}})
  self.assertEqual(d['title'],'T');self.assertEqual(d['image_count'],2)
 def test_no_secret_written(self):
  payload=json.dumps({'ret':['SUCCESS'],'data':{'itemId':'1','title':'T','description':'D'}}).encode()
  args=type('A',(),{'url':None,'item_id':'1','output_dir':None,'proxy':None,'timeout':30})()
  with tempfile.TemporaryDirectory() as d:
   args.output_dir=d
   with patch.object(x,'call',return_value=({'http_status':200,'raw':payload,'error':None},{'token_obtained':True,'sign':'<redacted>'})):
    self.assertEqual(x.run(args),0)
   text=''.join(p.read_text(encoding='utf-8') for p in Path(d).rglob('*.json'))
   self.assertNotIn('sign',text.replace('"sign": "<redacted>"',''))
   self.assertNotIn('_m_h5_tk',text)

if __name__=='__main__':unittest.main()
