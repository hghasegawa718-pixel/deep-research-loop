import importlib.util, sys, unittest
from pathlib import Path
# Redirect the stale historical work-copy path to the shipped scripts dir.
BASE = (Path(__file__).resolve().parents[1] / 'scripts').resolve()
def load(name):
    spec = importlib.util.spec_from_file_location(name, _paths.find_script(BASE, name + '.py'))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod
wb = load('research_weibo_receipt_union')

class WeiboUnionTests(unittest.TestCase):
    def test_union_flattens_nested_replies_and_dedupes(self):
        a = {'post_id':'1','ajax_max_id_type':1,'comments_returned':2,'total_hint':10,
             'items':[{'id':'r1','root_id':'r1','text':'a','child_comments':[{'id':'c1','root_id':'r1','text':'c'}]},
                      {'id':'r2','root_id':'r2','text':'b','ajax_reply_comments':[{'id':'c2','root_id':'r2','text':'d'}]}]}
        b = {'post_id':'1','ajax_max_id_type':0,'comments_returned':3,'replies_returned':1,'total_hint':10,
             'items':[{'id':'r1','root_id':'r1','text':'a','child_comments':[{'id':'c1','root_id':'r1','text':'c'}]},
                      {'id':'r3','root_id':'r3','text':'e','embedded_replies':[{'id':'c3','root_id':'r3','text':'f'}]}]}
        out = wb.build_union([(a,'a'*64,'one.json'),(b,'b'*64,'two.json')])
        self.assertEqual(out['unique_nodes'], 6)
        self.assertEqual(out['roots'], 3)
        self.assertEqual(out['replies'], 3)
        self.assertFalse(out['complete'])
        node = next(n for n in out['comments'] if n['id']=='c1')
        self.assertEqual(node['sources'], ['one.json','two.json'])
        self.assertNotIn('child_comments', node)

    def test_rejects_post_mismatch(self):
        with self.assertRaises(ValueError):
            wb.build_union([({'post_id':'1'},'a'*64,'one'),({'post_id':'2'},'b'*64,'two')])

if __name__ == '__main__':
    unittest.main()
