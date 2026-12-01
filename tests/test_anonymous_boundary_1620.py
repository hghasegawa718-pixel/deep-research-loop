import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"scripts"))
import research_anonymous_boundary as b

class Boundary1620(unittest.TestCase):
 def test_sanitize(self):
  self.assertEqual(b.sanitize('x?captchaSession=abc&z=1'),'x?captchaSession=<redacted>&z=1')
 def test_targets(self):
  for name in ['kuaishou_graphql','zhihu_api','jd_comments','xianyu_item','taobao_search','zhihu_circle','zhihu_salt','fliggy_home','amap_search','qq_channel_post','wechat_sogou_link']:
   self.assertIn(name,b.TARGETS)
   self.assertTrue(b.TARGETS[name]['expect'])

if __name__=='__main__':unittest.main()
