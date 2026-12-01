import pathlib,sys,tempfile,unittest,json,hashlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import research_bilibili_dynamic_browser_comments as m

BODY=json.dumps({"code":0,"data":{"cursor":{"all_count":1192,"is_end":True},"replies":[
 {"rpid":1,"ctime":123,"like":4,"member":{"uname":"甲"},"content":{"message":"主评论"},
  "replies":[{"rpid":2,"member":{"uname":"乙"},"content":{"message":"回复"}}]}]}})

class T(unittest.TestCase):
 def test_id_and_project(self):
  self.assertEqual(m.dynamic_id('https://www.bilibili.com/opus/1270116370284019812'),'1270116370284019812')
  p=m.project(json.loads(BODY)['data']['replies'][0])
  self.assertEqual(p['text'],'主评论'); self.assertEqual(p['author'],'甲'); self.assertEqual(len(p['replies']),1)
 def test_run(self):
  old=m.capture
  m.capture=lambda url,proxy,timeout:{"network":[{"url":"https://api.bilibili.com/x/v2/reply/wbi/main?oid=1","body":BODY}],"error":None}
  try:
   with tempfile.TemporaryDirectory() as d:
    out=pathlib.Path(d)
    a=m.argparse.Namespace(dynamic_id='1270116370284019812',url=None,output_dir=str(out),proxy=None,timeout=5)
    m.run(a)
    r=json.loads((out/'bilibili-dynamic-browser-comments-result.json').read_text(encoding='utf-8'))
    self.assertEqual(r['roots_read'],1); self.assertEqual(r['replies_read'],1)
    self.assertEqual(r['comment_count_hint'],1192); self.assertFalse(r['complete']); self.assertFalse(r['cookies_read'])
    self.assertEqual(hashlib.sha256((out/r['receipts'][0]['raw_file']).read_bytes()).hexdigest(),r['receipts'][0]['sha256'])
  finally: m.capture=old
if __name__=='__main__': unittest.main()
