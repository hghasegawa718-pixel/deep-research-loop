import json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import research_bilibili_danmaku_segments as m
class T(unittest.TestCase):
 def test_normalize_json_content_slot(self):
  self.assertEqual(m.normalize_text('["280","10","1-1","3","弹","0"]'),'弹')
  self.assertEqual(m.normalize_text('普通弹幕'),'普通弹幕')
 def test_offline_result_receipt(self):
  fake={'segments':[{'index':1,'bytes':100,'sha256':'a'*64,'messages':2,'texts':2},
                    {'index':2,'bytes':0,'sha256':'b'*64,'messages':0,'texts':0}],
        'texts':['["280","10","1-1","3","弹","0"]','普通弹幕','普通弹幕'],
        'total_messages':2,'text_count':3,'unique_texts':2,'complete':False}
  with tempfile.TemporaryDirectory() as d:
   with patch.object(m,'run_browser',return_value=fake):
    code=m.main(['--bvid','BV1xx411c7mD','--oid','62131','--output-dir',d])
   self.assertEqual(code,0)
   out=json.loads((pathlib.Path(d)/'danmaku-segments-result.json').read_text(encoding='utf-8'))
   self.assertEqual(out['status'],'ok')
   self.assertEqual(out['danmaku_returned'],2)
   self.assertEqual([r['text'] for r in out['danmaku']],['弹','普通弹幕'])
   self.assertFalse(out['complete'])
   self.assertFalse(out['cookies_read'])
   self.assertEqual(out['files'][0]['sha256'],m.sha256_bytes((pathlib.Path(d)/out['files'][0]['relative_path']).read_bytes()))
if __name__=='__main__': unittest.main()
