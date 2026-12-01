import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import research_dianping_rank_pages as m


def test_with_start_preserves_other_query_params():
    url = 'https://m.dianping.com/an/ranklist/musteat2023/page/index?cityid=1&ranktype=3'
    assert m.with_start(url, 20).endswith('cityid=1&ranktype=3&start=20')


def _html(shop_id, name):
    state = {"baseInfo": {}, "shopInfo": {
        "shopIds": [shop_id, 999], "shopList": [{"shopId": shop_id, "shopName": name}]}}
    return ('<html><script>window.__INITIAL_STATE__ = ' +
            json.dumps(state, ensure_ascii=False) + '</script></html>').encode('utf-8')


def test_pages_union_by_shop_id(monkeypatch, tmp_path):
    pages = {0: _html(1, 'a'), 10: _html(2, 'b'), 20: _html(1, 'a-again')}
    def fake_fetch(url, timeout, proxy):
        start = int(url.rsplit('start=', 1)[1])
        return 200, pages[start]
    monkeypatch.setattr(m, 'fetch', fake_fetch)
    args = type('Args', (), {'url': 'https://m.dianping.com/x?cityid=1', 'step': 10,
                             'max_start': 20, 'output_dir': str(tmp_path),
                             'proxy': None, 'timeout': 10})()
    assert m.run(args) == 0
    d = json.loads((tmp_path/'dianping-rank-pages-result.json').read_text(encoding='utf-8'))
    assert d['unique_rows'] == 2 and d['shop_id_hint'] == 2
    assert d['receipts'][0]['fresh'] == 1 and d['receipts'][2]['fresh'] == 0
    assert d['complete'] is False and d['cookies_read'] is False


def test_packaged_live_rank_pages_gain():
    root = Path(__file__).resolve().parent.parent
    p = root/'assets/live-receipts-1.6.132/dianping-rank-pages/dianping-rank-pages-result.json'
    d = json.loads(p.read_text(encoding='utf-8'))
    assert d['schema'] == m.SCHEMA and d['shop_id_hint'] == 158
    assert d['starts'] == 16 and d['unique_ids_seen'] == 158
    assert d['unique_rows'] == 73 and d['complete'] is False
    assert all(r['sha256'] for r in d['receipts'] if r.get('status') == 200)
