import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import research_wechat_search as m
PAGE='<li id="sogou_vr_11002601_box_0"><h3><a href="/link?url=SECRET">标<em>题</em></a></h3><p class="txt-info">摘 要</p><span class="all-time-y2">账号</span><script>timeConvert(\'1628483431\')</script></li>'
class T(unittest.TestCase):
 def test_parse(self):
  rows=m.parse_results(PAGE)
  self.assertEqual(len(rows),1)
  self.assertEqual(rows[0]['title'],'标题')
  self.assertEqual(rows[0]['snippet'],'摘 要')
  self.assertEqual(rows[0]['account'],'账号')
  self.assertEqual(rows[0]['timestamp'],'1628483431')
  self.assertNotIn('SECRET',repr(rows))
if __name__=='__main__': unittest.main()
