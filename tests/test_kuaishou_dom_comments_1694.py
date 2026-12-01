import pathlib,sys,tempfile,unittest,json,hashlib,argparse
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import research_kuaishou_dom_comments as m

class T(unittest.TestCase):
 def test_video_id(self):
  self.assertEqual(m.video_id('https://www.kuaishou.com/short-video/3x939pzdn2kawvw'),'3x939pzdn2kawvw')
  self.assertEqual(m.video_id('3x939pzdn2kawvw'),'3x939pzdn2kawvw')
 def test_run(self):
  rows=[{'text':'评论一','head':'用户甲','all':'用户甲 1天前 评论一'}]
  old=m.capture
  m.capture=lambda url,proxy,timeout,expands:{'url':url,'title':'t','results':[
   {'action':'wait','ok':True},
   {'action':'evaluate','label':'comments','value':rows},
   {'action':'evaluate','label':'expanders','value':[]},
   {'action':'evaluate','label':'comments_expanded','value':rows},
  ],'error':None}
  try:
   with tempfile.TemporaryDirectory() as d:
    out=pathlib.Path(d)
    a=argparse.Namespace(url='https://www.kuaishou.com/short-video/3x939pzdn2kawvw',video_id=None,output_dir=str(out),proxy=None,timeout=5,expands=0)
    m.run(a)
    r=json.loads((out/'kuaishou-dom-comments-result.json').read_text(encoding='utf-8'))
    self.assertEqual(r['comments_read'],1); self.assertEqual(r['comments'][0]['text'],'评论一')
    self.assertFalse(r['complete']); self.assertFalse(r['cookies_read'])
    self.assertEqual(hashlib.sha256((out/'comments_expanded.json').read_bytes()).hexdigest(),[x for x in r['receipts'] if x['label']=='comments_expanded'][0]['sha256'])
  finally: m.capture=old
if __name__=='__main__': unittest.main()
