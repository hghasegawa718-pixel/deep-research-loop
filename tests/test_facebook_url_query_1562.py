from pathlib import Path
import importlib.util, unittest
S=Path(__file__).resolve().parents[1]/'scripts'
spec=importlib.util.spec_from_file_location('research_facebook_mobile_replies_1562',_paths.find_script(S, "research_facebook_mobile_replies.py"))
mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
class TestFbUrlCommentId(unittest.TestCase):
 def test_extracts_root_id_from_pasted_url(self):
  self.assertEqual(mod.comment_ids_from_url('https://m.facebook.com/NASA/posts/1587860636042640?comment_id=1032857456032245'),['1032857456032245'])
  self.assertEqual(mod.comment_ids_from_url('https://www.facebook.com/NASA/posts/1587860636042640?comment_id=1032857456032245&_rdr'),['1032857456032245'])
  self.assertEqual(mod.comment_ids_from_url('https://m.facebook.com/NASA/posts/1587860636042640'),[])
if __name__=='__main__': unittest.main()
