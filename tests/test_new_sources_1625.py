import sys,unittest,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"scripts"))
import research_zhihu_tardis as z
import research_ctrip_travel as c
import research_mafengwo_weng as m
import research_wechat_mp_article as w
import research_ctrip_ask as ca
import research_qq_channel as qq

class NewSources1625(unittest.TestCase):
 def test_zhihu_parse_target(self):
  self.assertEqual(z.parse_target('https://www.zhihu.com/question/19550225/answer/1993418784334177262'),('answer','1993418784334177262'))
  self.assertEqual(z.parse_target('https://www.zhihu.com/tardis/landing/zm/ans/1993418784334177262'),('answer','1993418784334177262'))
  self.assertEqual(z.parse_target('https://zhuanlan.zhihu.com/p/2062463440527136754'),('article','2062463440527136754'))
  self.assertIsNone(z.parse_target('https://example.com/p/123'))
  self.assertEqual(z.endpoint('answer','123'),'https://www.zhihu.com/tardis/zm/ans/123')
 def test_zhihu_normalize(self):
  props={'renderHtml':{'type':'ans','title':'T','content':'<script>bad()</script><p>你好 <b>世界</b></p>','desc':'<p>问题</p>','question_token':'42','author':{'name':'作者'},'upvoted_count':7,'comment_count':2,'prev_answer':'https://www.zhihu.com/tardis/landing/zm/ans/99'}}
  item=z.normalize('answer','123',props)
  self.assertIsNotNone(item);self.assertEqual(item['text'],'你好 世界');self.assertEqual(item['question_id'],'42');self.assertEqual(item['stats']['comment_count'],2);self.assertTrue(item['complete'] if 'complete' in item else True)
  self.assertIsNone(z.normalize('answer','1',{}))
 def test_ctrip_extract(self):
  md='Title: X\nMarkdown Content:\n[游记](https://you.ctrip.com/travels/Chengdu104/3951304.html)\n正文第一行\n正文第二行\n[图片](https://dimg04.c-ctrip.com/a.jpg)'
  got=c.extract(md)
  self.assertEqual(got['detail_urls'],['https://you.ctrip.com/travels/Chengdu104/3951304.html'])
  self.assertTrue(c.is_detail('https://you.ctrip.com/travels/Chengdu104/3951304.html'))
  self.assertFalse(c.is_detail('https://you.ctrip.com/travels/chengdu104.html'))
 def test_mafengwo_extract(self):
  self.assertEqual(m.parse_weng('1738033707659078'),'1738033707659078')
  self.assertEqual(m.parse_weng('https://m.mafengwo.cn/weng/detail?id=1738033707659078'),'1738033707659078')
  md='Title: 标题\nMarkdown Content:\n正文\n小明：\n好看\n查看 26 条评论\n/C2WF946J0/probe.js'
  got=m.extract(md)
  self.assertEqual(got['title'],'标题');self.assertEqual(got['comment_count'],1);self.assertEqual(got['comment_hint'],26);self.assertTrue(got['verification_page'])
  self.assertFalse(m.extract('Title: 标题\n正文')['verification_page'])

 def test_wechat_mp_article(self):
  page='<html><head><meta property="og:title" content="标题 &amp; 正文" /></head><body><div id="js_content"><p>第一段</p><script>bad()</script><p>第二段</p></div><div class="rich_media_tool">工具</div></body></html>'
  got=w.parse_article(page)
  self.assertEqual(got['title'],'标题 & 正文')
  self.assertEqual(got['text'],'第一段\n第二段')
  self.assertTrue(got['content_found'])
  self.assertFalse(w.parse_article('<html><body>shell</body></html>')['content_found'])

 def test_ctrip_ask_modes(self):
  self.assertEqual(ca.parse_mode('https://you.ctrip.com/asks/detail?askId=1'),'ask')
  self.assertEqual(ca.parse_mode('https://you.ctrip.com/asks/list/t106443-chengdu104'),'list')
  self.assertEqual(ca.parse_mode('https://you.ctrip.com/food/chengdu104/1.html'),'food')
  self.assertEqual(ca.parse_mode('https://you.ctrip.com/sight/chengdu104/1.html'),'sight')
 def test_ctrip_ask_parsers(self):
  listing='ask https://you.ctrip.com/asks/detail?askId=16826114 and https://you.ctrip.com/asks/detail?askId=16826437'
  self.assertEqual(ca.parse_list(listing)['ask_ids'],['16826114','16826437'])
  ask='Title: x\n# #酒店#能不能规划路线？\n## 全部回答 (2)\nA1\n发布于 2026-05-22\n### 推荐路线\nA2\n发布于 2026-06-13\n### 建议宽窄巷子'
  got=ca.parse_ask(ask);self.assertEqual(got['answer_hint'],2);self.assertEqual(got['answer_count'],2);self.assertEqual(got['answers'][0]['text'],'推荐路线')
  sight='Title: y\n用户点评(13719)\n用户问答\n能带狗吗\n（5个回答）\nuser1\n5分 超棒\n环境很好\n2026-01-01IP属地：四川'
  got=ca.parse_sight(sight);self.assertEqual(got['review_hint'],13719);self.assertEqual(got['reviews'][0]['text'],'环境很好');self.assertEqual(got['user_questions'][0]['answer_hint'],5)
  food='Title: z\n游友点评(301 条点评)\n4.6/5分\n全部 (301)\n小明\n人均消费：40元\n口味：5环境：5服务：5\n好吃\n2023-07-04 发布点评\n小红\n口味：4环境：4服务：4\n一般\n2023-05-16 发布点评'
  got=ca.parse_food(food);self.assertEqual(got['review_hint'],301);self.assertEqual(got['review_count'],2);self.assertEqual(got['reviews'][0]['author'],'小明');self.assertEqual(got['reviews'][1]['text'],'一般')

 def test_qq_channel(self):
  self.assertEqual(qq.parse_mode('https://pd.qq.com/g/guild/post/B_1'),'post')
  self.assertEqual(qq.parse_mode('https://pd.qq.com/g/guild'),'guild')
  post='Title: 标题 | 频道 | 腾讯频道\nPublished Time: 2026-09-25T07:44:39+08:00\nMarkdown Content:\n## 标题\n正文一行\n浏览13851'
  got=qq.parse_post(post);self.assertEqual(got['title'],'标题 | 频道 | 腾讯频道');self.assertEqual(got['view_hint'],13851);self.assertIn('正文一行',got['body_lines'])
  guild='Markdown Content:\n[![avatar] ### 张三 ### 1天前 帖子内容 点赞 65](https://pd.qq.com/g/guild/post/B_1?subc=1)\n[标题](https://pd.qq.com/g/guild/post/B_2)'
  got=qq.parse_guild(guild);self.assertEqual(got['post_count'],2);self.assertEqual(got['posts'][0]['url'],'https://pd.qq.com/g/guild/post/B_1')

if __name__=='__main__':unittest.main()
