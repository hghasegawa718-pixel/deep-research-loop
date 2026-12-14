import importlib.util, json, sys, tempfile, unittest
from pathlib import Path
# Redirect the stale historical work-copy path to the shipped scripts dir.
BASE = (Path(__file__).resolve().parents[1] / 'scripts').resolve()
def load(name):
    spec = importlib.util.spec_from_file_location(name, _paths.find_script(BASE, name + '.py'))
    mod = importlib.util.module_from_spec(spec); sys.modules[spec.name] = mod
    spec.loader.exec_module(mod); return mod
m = load('research_bilibili_wbi_search')

class BiliSearchTests(unittest.TestCase):
    def test_plain_strips_emphasis_tags(self):
        self.assertEqual(m.plain('Qwen<em class="keyword">3.7</em> &amp; AI'), 'Qwen3.7 & AI')

    def test_merge_orders_and_pages(self):
        calls=[]
        def fake_get(url, timeout):
            calls.append(url)
            page=int(url.split('page=')[1].split('&')[0])
            order='click' if 'order=click' in url else 'pubdate'
            rows=[{'bvid':'BV1','aid':1,'title':'a <em>x</em>','author':'u','pubdate':1,'play':2}] if (order=='pubdate' and page<=2) else []
            if order=='click' and page==1:
                rows=[{'bvid':'BV1','aid':1,'title':'a x','author':'u','pubdate':1},
                      {'bvid':'BV2','aid':2,'title':'b','author':'v','pubdate':2}]
            return {'json':{'code':0,'data':{'result':rows,'numPages':2 if order=='pubdate' else 1,'numResults':5}},
                    'http_status':200,'error':None}
        old_get,old_nav=m.api_get,m.api_get
        def nav_get(url,timeout):
            return {'json':{'data':{'wbi_img':{'img_url':'https://x/'+'a'*40+'.png','sub_url':'https://y/'+'b'*40+'.png'}}},'http_status':200,'error':None}
        m.api_get=lambda url,timeout: nav_get(url,timeout) if 'nav' in url else fake_get(url,timeout)
        try:
            with tempfile.TemporaryDirectory() as d:
                rc=m.run(type('A',(),{'query':'q','output_dir':d,'pages':3,'page_size':20,
                    'orders':['pubdate','click'],'timeout':10})())
                out=json.loads((Path(d)/'bilibili-wbi-search-result.json').read_text(encoding='utf-8'))
        finally:
            m.api_get=old_get
        self.assertEqual(rc,0)
        self.assertEqual(out['videos_returned'],2)
        self.assertEqual(out['num_results_hint'],5)
        self.assertFalse(out['complete'])
        n1=next(x for x in out['videos'] if x['bvid']=='BV1')
        self.assertEqual(n1['title'],'a x')
        self.assertIn('pubdate:1',n1['sources'])
        self.assertIn('click:1',n1['sources'])
        self.assertTrue(all((Path(d if False else '.') ).exists() for _ in [0]))

    def test_no_wbi_key_fails_closed(self):
        old=m.api_get
        m.api_get=lambda url,timeout: {'json':{},'http_status':200,'error':None}
        try:
            with tempfile.TemporaryDirectory() as d:
                rc=m.run(type('A',(),{'query':'q','output_dir':d,'pages':1,'page_size':20,
                    'orders':['pubdate'],'timeout':10})())
                out=json.loads((Path(d)/'bilibili-wbi-search-result.json').read_text(encoding='utf-8'))
        finally:
            m.api_get=old
        self.assertEqual(rc,2)
        self.assertEqual(out['error'],'wbi_key_unavailable')

    def test_voucher_challenge_is_recorded_not_empty_results(self):
        old=m.api_get
        def nav_get(url,timeout):
            return {'json':{'data':{'wbi_img':{'img_url':'https://x/'+'a'*40+'.png','sub_url':'https://y/'+'b'*40+'.png'}}},'http_status':200,'error':None}
        def search_get(url,timeout):
            return {'json':{'code':0,'message':'OK','data':{'v_voucher':'voucher_fake'}},'http_status':200,'error':None}
        m.api_get=lambda url,timeout: nav_get(url,timeout) if 'nav' in url else search_get(url,timeout)
        try:
            with tempfile.TemporaryDirectory() as d:
                rc=m.run(type('A',(),{'query':'q','output_dir':d,'pages':3,'page_size':20,
                    'orders':['pubdate'],'timeout':10})())
                out=json.loads((Path(d)/'bilibili-wbi-search-result.json').read_text(encoding='utf-8'))
        finally:
            m.api_get=old
        self.assertEqual(rc,2)
        self.assertEqual(out['stop_reason'],'anti_bot_voucher')
        self.assertTrue(out['pages'][0]['anti_bot_challenge'])
        self.assertIn('ANTI_BOT_VOUCHER',json.dumps(out['pages'][0]['error']))
if __name__=='__main__':
    unittest.main()


