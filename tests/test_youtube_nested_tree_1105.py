import sys,json,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'scripts'))
import research_youtube_nested_tree as m

class YoutubeNested1105(unittest.TestCase):
 def test_explicit_edges_projected(self):
  with tempfile.TemporaryDirectory() as t:
   d=Path(t)
   (d/'u.json').write_text(json.dumps({'video_id':'aaa','comments':[
    {'id':'r1','text':'root'},{'id':'c1','parent_id':'r1','text':'child'},
    {'id':'g1','parent':'c1','text':'grandchild'},{'id':'o1','parent_id':'missing','text':'orphan'}]}),encoding='utf-8')
   class A: pass
   a=A(); a.receipt=str(d/'u.json'); a.output_dir=str(d/'out')
   self.assertEqual(m.run(a),0)
   r=json.loads((d/'out'/'youtube-nested-tree-result.json').read_text(encoding='utf-8'))
   self.assertEqual(r['root_count'],1); self.assertEqual(r['edges'],2)
   self.assertEqual(r['orphan_count'],1); self.assertEqual(r['max_depth'],2)
   self.assertEqual(r['nodes'][1]['depth'],1)
   self.assertFalse(r['complete']); self.assertFalse(r['recomputed_local_edges'])
 def test_ytdlp_root_sentinel(self):
  tree=m.project([{'id':'a','parent_id':'root'},{'id':'b','parent_id':'a'}])
  self.assertEqual(tree['roots'],['a'])
  self.assertEqual(tree['orphans'],[])
  self.assertEqual(tree['max_depth'],1)

 def test_cycle_kept_visible(self):
  tree=m.project([{'id':'a','parent_id':'b'},{'id':'b','parent_id':'a'}])
  self.assertEqual(len(tree['roots']),0)
  self.assertEqual(len(tree['cycles']),2)

if __name__=='__main__':unittest.main()
