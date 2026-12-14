import importlib.util, json, sys, tempfile, unittest
from pathlib import Path
# Redirect the stale historical work-copy path to the shipped scripts dir.
BASE = (Path(__file__).resolve().parents[1] / 'scripts').resolve()
def load(name):
    spec = importlib.util.spec_from_file_location(name, _paths.find_script(BASE, name + '.py'))
    mod = importlib.util.module_from_spec(spec); sys.modules[spec.name] = mod
    spec.loader.exec_module(mod); return mod
m = load('research_weibo_pc_search')

class WeiboPCSearchTests(unittest.TestCase):
    def test_plain_text_strips_tags_and_entities(self):
        self.assertEqual(m.plain_text('a<br />&amp;b'), 'a&b')
        self.assertEqual(m.plain_text(None), '')

    def test_run_merges_windows_and_keeps_sources(self):
        calls = []
        def fake_fetch(url, opener, timeout):
            calls.append(url)
            page = int(url.split('page=')[1].split('&')[0])
            if 'sort=hot' in url:
                rows = [{'idstr':'2','text':'hot <b>text</b>','user':{'id':9,'screen_name':'u2'},
                         'created_at':'x','attitudes_count':7,'mblogid':'B'}] if page == 1 else []
            else:
                rows = [{'idstr':'1','text':'a &amp; b','user':{'id':8,'screen_name':'u1'},
                         'created_at':'y','comments_count':3,'mblogid':'A'}] if page <= 2 else []
            raw = json.dumps({'ok':1,'statuses':rows,'total_number':10}).encode()
            return {'http_status':200,'raw':raw,'error':None}
        old_boot, old_fetch = m.ajax_visitor_bootstrap, m.ajax_fetch
        m.ajax_visitor_bootstrap = lambda opener, timeout: (True, None)
        m.ajax_fetch = fake_fetch
        try:
            with tempfile.TemporaryDirectory() as d:
                rc = m.run(type('A',(),{'query':'q','output_dir':d,'pages':3,
                    'sorts':['default','hot'],'proxy':None,'timeout':10})())
                out = json.loads((Path(d)/'weibo-pc-search-result.json').read_text(encoding='utf-8'))
        finally:
            m.ajax_visitor_bootstrap, m.ajax_fetch = old_boot, old_fetch
        self.assertEqual(rc, 0)
        self.assertEqual(out['statuses_returned'], 2)
        self.assertEqual(out['total_hint'], 10)
        self.assertFalse(out['complete'])
        node1 = next(x for x in out['statuses'] if x['id']=='1')
        self.assertEqual(node1['text'], 'a & b')
        self.assertIn('default:1', node1['sources'])
        self.assertIn('default:2', node1['sources'])
        node2 = next(x for x in out['statuses'] if x['id']=='2')
        self.assertEqual(node2['text'], 'hot text')
        self.assertIn('hot:1', node2['sources'])

    def test_visitor_failure_is_recorded(self):
        old_boot = m.ajax_visitor_bootstrap
        m.ajax_visitor_bootstrap = lambda opener, timeout: (False, 'boom')
        try:
            with tempfile.TemporaryDirectory() as d:
                rc = m.run(type('A',(),{'query':'q','output_dir':d,'pages':1,
                    'sorts':['default'],'proxy':None,'timeout':10})())
                out = json.loads((Path(d)/'weibo-pc-search-result.json').read_text(encoding='utf-8'))
        finally:
            m.ajax_visitor_bootstrap = old_boot
        self.assertEqual(rc, 2)
        self.assertEqual(out['error'], 'visitor_bootstrap_failed')

if __name__ == '__main__':
    unittest.main()
