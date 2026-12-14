from pathlib import Path
import importlib.util, unittest
SCRIPTS=Path(__file__).resolve().parents[1]/'scripts'
spec=importlib.util.spec_from_file_location('research_tiktok_comments_1560',_paths.find_script(SCRIPTS, "research_tiktok_comments.py"))
mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
class TestTiktokPageSize(unittest.TestCase):
 def test_default_and_validation_allow_upstream_50(self):
  captured={}
  original=mod.run
  mod.run=lambda args: (captured.update(vars(args)) or 0)
  try:
   self.assertEqual(mod.main(['--url','6718335390845095173','--output-dir','C:/tmp/unused-1560']),0)
   self.assertEqual(captured['count'],50)
   self.assertEqual(captured['pages'],100)
   self.assertEqual(captured['total_limit'],4000)
   self.assertEqual(mod.main(['--url','6718335390845095173','--output-dir','C:/tmp/unused-1560b','--count','50']),0)
  finally:
   mod.run=original
if __name__=='__main__': unittest.main()
