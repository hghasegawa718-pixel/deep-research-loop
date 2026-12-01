import pathlib,sys,tempfile,unittest,json,hashlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import research_qq_channel_comments as m

BODY=json.dumps({"error":{"code":0},"data":{"totalNum":65,"isFinish":1,"vecComment":[
 {"id":"c1","createTime":"1","replyCount":1,"postUser":{"nickname":"甲"},
  "richContents":{"contents":[{"text_content":{"text":"主评论"}}]},
  "vecReply":[{"id":"r1","postUser":{"nickname":"乙"},"richContents":{"contents":[{"text_content":{"text":"回复"}}]}}]}]}})

class T(unittest.TestCase):
 def test_text_and_project(self):
  row={"richContents":{"contents":[{"text_content":{"text":"你好"}},{"url_content":{"url":"https://x.test"}}]},"postUser":{"nick":"甲"},"id":"c","vecReply":[]}
  self.assertEqual(m.text_of(row),'你好https://x.test')
  self.assertEqual(m.author_of(row),'甲')
  p=m.project(row); self.assertEqual(p['id'],'c'); self.assertEqual(p['body'],'你好https://x.test')
 def test_run_with_captured_network(self):
  old=m.capture
  m.capture=lambda url,proxy,timeout,rewrite=None:{"network":[{"url":"https://pd.qq.com/qunng/guild/gotrpc/noauth/trpc.qchannel.commreader.ComReader/GetFeedComments","body":BODY}],"error":None}
  try:
   with tempfile.TemporaryDirectory() as d:
    out=pathlib.Path(d)
    a=m.argparse.Namespace(url='https://pd.qq.com/g/tianshengshop/post/B_1',output_dir=str(out),proxy=None,timeout=5,probe_cursor=False,reply_list_num=20)
    m.run(a)
    r=json.loads((out/'qq-channel-comments-result.json').read_text(encoding='utf-8'))
    self.assertEqual(r['roots_read'],1); self.assertEqual(r['replies_read'],1)
    self.assertEqual(r['comment_count_hint'],65); self.assertTrue(r['is_finish'])
    self.assertFalse(r['complete']); self.assertFalse(r['cookies_read'])
    self.assertEqual(hashlib.sha256((out/r['receipts'][0]['raw_file']).read_bytes()).hexdigest(),r['receipts'][0]['sha256'])
  finally: m.capture=old
if __name__=='__main__': unittest.main()
