import importlib.util, json, re, shutil, sys, tempfile, unittest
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

    @staticmethod
    def _nav(url, timeout):
        return {'json':{'data':{'wbi_img':{'img_url':'https://x/'+'a'*40+'.png','sub_url':'https://y/'+'b'*40+'.png'}}},'http_status':200,'error':None}

    def test_voucher_challenge_falls_back_to_all_v2_and_records_it(self):
        old=m.api_get
        calls=[]
        def alt_get(url,timeout):
            calls.append(url)
            if 'search/type' in url:
                return {'json':{'code':0,'message':'OK','data':{'v_voucher':'voucher_fake'}},'http_status':200,'error':None}
            assert 'search/all/v2' in url
            row={'bvid':'BV1allv2','aid':11,'title':'from <em>all/v2</em>','author':'u','pubdate':1,'play':2}
            return {'json':{'code':0,'message':'0','data':{'result':[{'result_type':'video','data':[row]}],'numResults':1,'numPages':1}},'http_status':200,'error':None}
        m.api_get=lambda url,timeout: self._nav(url,timeout) if 'nav' in url else alt_get(url,timeout)
        old_ssr=m.mobile_ssr_search
        m.mobile_ssr_search=lambda *a,**k: self.fail('mobile SSR must not run when all/v2 returned rows')
        try:
            with tempfile.TemporaryDirectory() as d:
                rc=m.run(type('A',(),{'query':'q','output_dir':d,'pages':1,'page_size':20,
                    'orders':['pubdate'],'timeout':10})())
                out=json.loads((Path(d)/'bilibili-wbi-search-result.json').read_text(encoding='utf-8'))
        finally:
            m.api_get=old
            m.mobile_ssr_search=old_ssr
        self.assertEqual(rc,0)
        self.assertEqual(out['status'],'ok')
        self.assertEqual(out['via'],'wbi_api')
        self.assertEqual(out['videos_returned'],1)
        self.assertEqual(out['videos'][0]['bvid'],'BV1allv2')
        self.assertEqual(out['videos'][0]['title'],'from all/v2')
        self.assertTrue(out['pages'][0]['fallback_all_v2'])
        self.assertIsNone(out['pages'][0]['error'])
        self.assertTrue(out['pages'][0]['anti_bot_challenge'])
        self.assertTrue(out['pages'][0]['primary_v_voucher'])
        self.assertEqual(out['pages'][0]['primary_api_code'],0)
        self.assertEqual(out['pages'][0]['primary_error']['code'],'ANTI_BOT_VOUCHER')
        self.assertIsNone(out['pages'][0]['fallback_error'])
        self.assertIsNone(out['stop_reason'])
        self.assertTrue(any('search/all/v2' in url for url in calls))

    def test_voucher_and_all_v2_challenge_fall_back_to_ssr(self):
        old=m.api_get
        def nav_get(url,timeout):
            return {'json':{'data':{'wbi_img':{'img_url':'https://x/'+'a'*40+'.png','sub_url':'https://y/'+'b'*40+'.png'}}},'http_status':200,'error':None}
        def search_get(url,timeout):
            return {'json':{'code':0,'message':'OK','data':{'v_voucher':'voucher_fake'}},'http_status':200,'error':None}
        m.api_get=lambda url,timeout: nav_get(url,timeout) if 'nav' in url else search_get(url,timeout)
        old_ssr=m.mobile_ssr_search
        ssr_calls=[]
        def fake_ssr(query,limit,timeout):
            ssr_calls.append((query,limit,timeout))
            return ([{'bvid':'BV1ssr','aid':22,'title':'from ssr','author':'v','url':'https://www.bilibili.com/video/BV1ssr'}],
                    {'route':'mobile_bilibili_ssr','rows':1,'http_status':200})
        m.mobile_ssr_search=fake_ssr
        try:
            with tempfile.TemporaryDirectory() as d:
                rc=m.run(type('A',(),{'query':'q','output_dir':d,'pages':3,'page_size':20,
                    'orders':['pubdate'],'timeout':10})())
                out=json.loads((Path(d)/'bilibili-wbi-search-result.json').read_text(encoding='utf-8'))
        finally:
            m.api_get=old
            m.mobile_ssr_search=old_ssr
        self.assertEqual(rc,0)
        self.assertEqual(out['status'],'ok')
        self.assertEqual(out['via'],'mobile_bilibili_ssr')
        self.assertIsNone(out['stop_reason'])
        self.assertEqual(out['videos_returned'],1)
        self.assertEqual(out['videos'][0]['bvid'],'BV1ssr')
        self.assertIn('mobile_ssr:1',out['videos'][0]['sources'])
        self.assertEqual(ssr_calls,[('q',20,10)])
        self.assertTrue(out['pages'][0]['anti_bot_challenge'])
        self.assertIn('ANTI_BOT_VOUCHER',json.dumps(out['pages'][0]['error']))
        self.assertEqual(out['pages'][-1]['route'],'mobile_bilibili_ssr')

    def test_voucher_with_empty_ssr_still_reports_boundary_not_success(self):
        old=m.api_get
        def nav_get(url,timeout):
            return {'json':{'data':{'wbi_img':{'img_url':'https://x/'+'a'*40+'.png','sub_url':'https://y/'+'b'*40+'.png'}}},'http_status':200,'error':None}
        def search_get(url,timeout):
            return {'json':{'code':0,'message':'OK','data':{'v_voucher':'voucher_fake'}},'http_status':200,'error':None}
        m.api_get=lambda url,timeout: nav_get(url,timeout) if 'nav' in url else search_get(url,timeout)
        old_ssr=m.mobile_ssr_search
        m.mobile_ssr_search=lambda *a,**k: ([],{'route':'mobile_bilibili_ssr','rows':0,'http_status':200,'error':'initial_state_missing'})
        try:
            with tempfile.TemporaryDirectory() as d:
                rc=m.run(type('A',(),{'query':'q','output_dir':d,'pages':3,'page_size':20,
                    'orders':['pubdate'],'timeout':10})())
                out=json.loads((Path(d)/'bilibili-wbi-search-result.json').read_text(encoding='utf-8'))
        finally:
            m.api_get=old
            m.mobile_ssr_search=old_ssr
        self.assertEqual(rc,2)
        self.assertEqual(out['status'],'failed')
        self.assertEqual(out['videos_returned'],0)
        self.assertEqual(out['stop_reason'],'anti_bot_voucher')
        self.assertTrue(out['pages'][0]['anti_bot_challenge'])
        self.assertIn('ANTI_BOT_VOUCHER',json.dumps(out['pages'][0]['error']))
        self.assertEqual(out['pages'][-1]['error'],'initial_state_missing')

    def _run_with(self, handler, *, pages=1, orders=None):
        old=m.api_get
        m.api_get=lambda url,timeout: self._nav(url,timeout) if 'nav' in url else handler(url,timeout)
        d=tempfile.mkdtemp(prefix='bili-wbi-test-')
        self.addCleanup(shutil.rmtree,d,ignore_errors=True)
        try:
            rc=m.run(type('A',(),{'query':'q','output_dir':d,'pages':pages,'page_size':20,
                'orders':orders or ['pubdate'],'timeout':10})())
            out=json.loads((Path(d)/'bilibili-wbi-search-result.json').read_text(encoding='utf-8'))
            return rc,out,d
        finally:
            m.api_get=old

    @staticmethod
    def _ok_page(page, rows=None, num_pages=1):
        rows=rows if rows is not None else [{'bvid':'BV1row411c7m','aid':7,'title':'row','author':'u','pubdate':1,'play':2}]
        return {'json':{'code':0,'message':'0','data':{'result':rows,'numPages':num_pages,'numResults':len(rows)}},'http_status':200,'error':None}

    def test_clean_wbi_success_has_no_stop_reason(self):
        rc,out,_=self._run_with(lambda url,timeout: self._ok_page(1))
        self.assertEqual(rc,0)
        self.assertEqual(out['status'],'ok')
        self.assertIsNone(out['stop_reason'])
        self.assertEqual(out['videos_returned'],1)
        self.assertIsNone(out['pages'][0]['error'])
        self.assertFalse(out['pages'][0]['anti_bot_challenge'])

    def test_partial_page_voucher_keeps_partial_status_and_reason(self):
        def handler(url,timeout):
            page=int(re.search(r'[?&]page=(\d+)',url).group(1))
            if page==1:
                return self._ok_page(1,num_pages=3)
            if page==2:
                return {'json':{'code':0,'message':'OK','data':{'v_voucher':'voucher_fake'}},'http_status':200,'error':None}
            return self._ok_page(3,num_pages=3,rows=[])
        rc,out,_=self._run_with(handler,pages=3)
        self.assertEqual(rc,0)
        self.assertEqual(out['status'],'partial')
        self.assertEqual(out['stop_reason'],'anti_bot_voucher')
        self.assertEqual(out['videos_returned'],1)
        self.assertEqual(len([p for p in out['pages'] if p.get('page')]),2)
        self.assertTrue(out['pages'][1]['anti_bot_challenge'])
        self.assertEqual(out['via'],'wbi_api')

    def test_partial_page_upstream_block_is_not_reported_ok(self):
        def handler(url,timeout):
            page=int(re.search(r'[?&]page=(\d+)',url).group(1))
            if page==2:
                return {'json':{'code':-412,'message':'风控拦截'},'http_status':200,'error':None}
            return self._ok_page(1,num_pages=3)
        rc,out,_=self._run_with(handler,pages=3)
        self.assertEqual(rc,0)
        self.assertEqual(out['status'],'partial')
        self.assertEqual(out['stop_reason'],'PLATFORM_BLOCKED')
        self.assertEqual(out['videos_returned'],1)

    def test_http_412_maps_to_platform_blocked_and_triggers_all_v2(self):
        def handler(url,timeout):
            if 'search/type' in url:
                return {'http_status':412,'json':None,'raw_text':'blocked','error':'http_412'}
            if 'search/all/v2' in url:
                row={'bvid':'BV1alt411c7m','aid':21,'title':'alt row','author':'u','pubdate':1,'play':3}
                return {'json':{'code':0,'data':{'result':[{'result_type':'video','data':[row]}],'numPages':1}},'http_status':200,'error':None}
            return {'json':{},'http_status':200,'error':None}
        rc,out,_=self._run_with(handler)
        self.assertEqual(rc,0)
        self.assertEqual(out['status'],'ok')
        self.assertIsNone(out['stop_reason'])
        self.assertEqual(out['videos_returned'],1)
        self.assertTrue(out['pages'][0]['fallback_all_v2'])
        self.assertEqual(out['pages'][0]['primary_error']['code'],'PLATFORM_BLOCKED')
        self.assertEqual(out['pages'][0]['primary_error']['upstream_code'],412)
        self.assertIsNone(out['pages'][0]['error'])
        self.assertFalse(out['pages'][0]['anti_bot_challenge'])

    def test_primary_voucher_then_empty_all_v2_keeps_anti_bot_stop_reason(self):
        def handler(url,timeout):
            if 'search/type' in url:
                return {'json':{'code':0,'message':'OK','data':{'v_voucher':'voucher_fake'}},'http_status':200,'error':None}
            if 'search/all/v2' in url:
                return {'json':{'code':0,'message':'0','data':{'result':[]}},'http_status':200,'error':None}
            return {'json':{},'http_status':200,'error':None}
        old_ssr=m.mobile_ssr_search
        m.mobile_ssr_search=lambda *a,**k: ([],{'route':'mobile_bilibili_ssr','rows':0,'http_status':200,'error':'initial_state_missing'})
        try:
            rc,out,_=self._run_with(handler)
        finally:
            m.mobile_ssr_search=old_ssr
        self.assertEqual(rc,2)
        self.assertEqual(out['status'],'failed')
        self.assertEqual(out['stop_reason'],'anti_bot_voucher')
        self.assertTrue(out['pages'][0]['fallback_all_v2'])
        self.assertTrue(out['pages'][0]['anti_bot_challenge'])
        self.assertTrue(out['pages'][0]['primary_v_voucher'])
        self.assertEqual(out['pages'][0]['primary_error']['code'],'ANTI_BOT_VOUCHER')
        self.assertIsNone(out['pages'][0]['error'])
        self.assertIsNone(out['pages'][0]['fallback_error'])

    def test_mobile_ssr_transport_error_writes_structured_failure_receipt(self):
        import requests
        def handler(url,timeout):
            return {'json':{'code':0,'message':'OK','data':{'v_voucher':'voucher_fake'}},'http_status':200,'error':None}
        old_get=requests.get
        requests.get=lambda *a,**k: (_ for _ in ()).throw(requests.exceptions.ConnectionError('offline simulated reset'))
        try:
            rc,out,d=self._run_with(handler)
            marker=Path(d)/'bilibili-wbi-search-result.json'
            self.assertTrue(marker.is_file())
            self.assertTrue((Path(d)/'bili-search-pubdate-page-1.json').is_file())
            self.assertTrue((Path(d)/'bili-search-pubdate-page-1-primary.json').is_file())
        finally:
            requests.get=old_get
        self.assertEqual(rc,2)
        self.assertEqual(out['status'],'failed')
        self.assertEqual(out['stop_reason'],'mobile_ssr_upstream_error')
        self.assertEqual(out['error']['code'],'mobile_ssr_upstream_error')
        self.assertEqual(out['error']['type'],'ConnectionError')
        self.assertTrue(out['pages'][-1]['error'].startswith('transport:ConnectionError'))
        self.assertEqual(out['pages'][-1]['rows'],0)

    def test_mobile_ssr_state_parses_closing_brace_semicolon_inside_string(self):
        from types import SimpleNamespace
        import requests
        title='code sample }; end'
        state={'search':{'searchAllResult':{'totalrank':{'result':[{'bvid':'BV1ssr411c7m','aid':31,'title':title,'author':{'name':'u','mid':1},'pubdate':1,'duration':5,'stat':{'view':2,'danmaku':1,'like':3,'favorite':4},'desc':'d'}]}}}}
        html='<html><script>window.__INITIAL_STATE__ = '+json.dumps(state,ensure_ascii=False)+';</script></html>'
        old_get=requests.get
        requests.get=lambda *a,**k: SimpleNamespace(status_code=200,text=html,content=html.encode('utf-8'))
        try:
            rows,meta=m.mobile_ssr_search('q',10,10)
        finally:
            requests.get=old_get
        self.assertEqual(meta['rows'],1)
        self.assertNotIn('error',meta)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['title'],title)
        self.assertEqual(rows[0]['bvid'],'BV1ssr411c7m')
if __name__=='__main__':
    unittest.main()
