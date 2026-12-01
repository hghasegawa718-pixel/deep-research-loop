import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"scripts"))
import research_smzdm_article as s

class Smzdm1620(unittest.TestCase):
 def test_normalize(self):
  h='<title>T</title><article class="comment-item" data-comment-id="1"><a class="comment-user-info__nickname" href="#">u</a><p class="comment-content__text"><span>hi</span></p><time>2026-01-01</time></article><article class="comment-reply-item" data-comment-id="2"><a class="comment-user-info__nickname" href="#">v</a><p class="comment-content__text">yo</p><time>2026-01-02</time></article>'
  d=s.normalize('https://www.smzdm.com/p/1/',h,200)
  self.assertEqual(d['title'],'T');self.assertEqual(d['roots_returned'],1);self.assertEqual(d['replies_returned'],1)
  self.assertEqual(d['comments'][1]['parent_id'],'1');self.assertEqual(d['comments'][0]['body'],'hi')
 def test_url(self):
  self.assertIsNone(s.ARTICLE.match('https://example.com/p/1/'))

if __name__=='__main__':unittest.main()
