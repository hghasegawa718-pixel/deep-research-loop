import importlib.util,json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
SCRIPTS=Path(__file__).resolve().parents[1]/"scripts"; sys.path.insert(0,str(SCRIPTS))
spec=importlib.util.spec_from_file_location("research_youtube_comment_union",SCRIPTS/"research_youtube_comment_union.py")
mod=importlib.util.module_from_spec(spec); sys.modules[spec.name]=mod; spec.loader.exec_module(mod)
class T(unittest.TestCase):
 def test_union(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)
   y=root/"y.json"; i=root/"i.json"; out=root/"out"
   y.write_text(json.dumps({"info":[{"summary":{"comments":[{"id":"a","text":"A"},{"id":"b","text":"B"}]}}]}),encoding="utf-8")
   i.write_text(json.dumps({"comment_count_hint":4,"comments":[{"id":"b","text":"B2"},{"id":"c","text":"C"}]}),encoding="utf-8")
   args=SimpleNamespace(ytdlp_result=str(y),innertube_result=str(i),output_dir=str(out))
   self.assertEqual(mod.run(args),0)
   d=json.loads((out/"youtube-comment-union-result.json").read_text(encoding="utf-8"))
   self.assertEqual(d["union_unique"],3)
   self.assertEqual(d["innertube_only"],1)
   self.assertEqual(d["coverage_hint"],0.75)
   self.assertFalse(d["complete"])
if __name__=="__main__": unittest.main()
