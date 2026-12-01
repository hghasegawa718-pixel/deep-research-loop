import pathlib,sys,unittest,zlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import research_bilibili_danmaku_xml as m
XML=b'<i><d p="1,2,3,4,5,6,7,8">hello</d><d p="2,2,3,4,5,6,7,8">&#x4F60;&#x597D;</d></i>'
class T(unittest.TestCase):
 def test_parse(self):
  rows=m.parse_danmaku(XML)
  self.assertEqual([r['text'] for r in rows],['hello','你好'])
  self.assertEqual(rows[0]['attribs']['p'],'1,2,3,4,5,6,7,8')
 def test_deflate(self):
  raw=zlib.compress(XML)[2:-4]
  self.assertEqual(m.decode_body(raw,'deflate'),XML)
if __name__=='__main__': unittest.main()
