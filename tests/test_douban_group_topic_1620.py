import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"scripts"))
import research_douban_group_topic as d

class Douban1620(unittest.TestCase):
 def test_balanced_div(self):
  s='x<div class="a">one<div>nested</div>end</div>y'
  self.assertEqual(d.balanced_div(s,s.find('<div')),'one<div>nested</div>end')
 def test_normalize(self):
  s='<title>T</title><div class="rich-content topic-richtext"><p>hello</p></div><li class="comment-item reply-item" data-cid="9"><a href="https://www.douban.com/people/1/" class="">u</a><span class="pubtime">now</span><div class="reply-content"><div class="markdown"><p>hi</p></div></div></li>'
  r=d.normalize_topic('https://example.com/?_spm_id=x',s,200)
  self.assertEqual(r['title'],'T');self.assertEqual(r['body_text'],'hello')
  self.assertEqual(r['replies'][0]['body'],'hi');self.assertEqual(r['replies'][0]['author'],'u')

if __name__=='__main__':unittest.main()
