import importlib.util, json, sys, tempfile, unittest
from pathlib import Path

# Redirect the stale historical work-copy path to the shipped scripts dir.
BASE = (Path(__file__).resolve().parents[1] / 'scripts').resolve()

def load(name):
    spec = importlib.util.spec_from_file_location(name, _paths.find_script(BASE, name + '.py'))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod

ig = load('research_instagram_comment_union')
reddit = load('research_reddit_receipt_union')

class ReceiptUnionTests(unittest.TestCase):
    def test_instagram_union_dedupes_and_keeps_reply_sources(self):
        anon = {'schema':'anon','shortcode':'abc','comments':[
            {'pk':'1','text':'a','author':'u1','parent_id':None},
            {'pk':'2','text':'b','author':'u2','parent_id':'1'},
        ], 'stop_reason':'cursor_exhausted'}
        igw = {'schema':'igw','shortcode':'abc','comment_count_hint':10,
               'comments':[{'id':'2','body':'b2','author':'u2','parent_id':None}],
               'replies':[{'id':'3','body':'c','author':'u3','parent_id':'2'}],
               'stop_reason':'cursor_exhausted'}
        out = ig.build_union(anon, igw, 'a'*64, 'b'*64)
        self.assertEqual(out['anon_unique'], 2)
        self.assertEqual(out['igwatcher_unique'], 2)
        self.assertEqual(out['overlap'], 1)
        self.assertEqual(out['unique_nodes'], 3)
        node2 = next(n for n in out['nodes'] if n['id']=='2')
        self.assertEqual(node2['sources'], ['instagram_anon_graphql','igwatcher_public_widget'])
        self.assertTrue(out['complete'] is False)
        self.assertTrue(any(n['kind']=='reply' for n in out['nodes']))

    def test_reddit_union_dedupes_across_sorts(self):
        a = {'schema':'reddit','post_id':'t3_1','sort':'CONFIDENCE','comment_count_hint':5,
             'comments':[{'id':'t1_a','parent_id':None,'body':'a'},{'id':'t1_b','parent_id':'t1_a','body':'b'}]}
        b = {'schema':'reddit','post_id':'t3_1','sort':'NEW','comment_count_hint':5,
             'comments':[{'id':'t1_b','parent_id':'t1_a','body':'b'},{'id':'t1_c','parent_id':None,'body':'c'}]}
        out = reddit.build_union([(a,'a'*64,'one.json'),(b,'b'*64,'two.json')])
        self.assertEqual(out['unique_comments'], 3)
        self.assertEqual(out['roots'], 2)
        self.assertEqual(out['replies'], 1)
        self.assertEqual(len(out['sources']), 2)
        self.assertFalse(out['complete'])

    def test_reddit_union_rejects_post_mismatch(self):
        a = {'post_id':'t3_1','comments':[]}
        b = {'post_id':'t3_2','comments':[]}
        with self.assertRaises(ValueError):
            reddit.build_union([(a,'a'*64,'one'),(b,'b'*64,'two')])

if __name__ == '__main__':
    unittest.main()
