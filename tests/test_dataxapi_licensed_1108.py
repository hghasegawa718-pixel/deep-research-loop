import sys, json, tempfile, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import research_dataxapi as m

class _A: pass

def test_catalog_and_gap_plan():
    cat, sha, path = m.load_catalog()
    cap = m.capabilities(cat)
    contracts = m.load_contracts(Path(path).parent)
    cap['wechat_mp.articles.comments.list'].update(contracts['wechat_mp.articles.comments.list'])
    assert len(cap) == 237
    assert 'wechat_mp.articles.comments.list' in cap
    plan = m.build_plan(cap['wechat_mp.articles.comments.list'], {'url': 'https://example.invalid/a'}, None, path, sha, 'wechat_mp_comments')
    assert plan['method'] == 'GET'
    assert plan['path'] == '/v1/wechat_mp/articles/comments/list'
    assert plan['x_max_price_usd'] == 0.02
    assert plan['complete'] is False and plan['licensed_route'] is True
    assert plan['missing_required'] == []

def test_post_body_and_price_cap():
    cat, sha, path = m.load_catalog()
    row = {'id': 'demo.posts.search', 'path': '/v1/demo/posts/search', 'required': ['keywords'], 'pricing': {'max_charge': '0.5'}}
    plan = m.build_plan(row, {'keywords': 'q'}, 0.05, path, sha, None)
    assert plan['method'] == 'POST'
    assert plan['x_max_price_usd'] == 0.05

def test_missing_required_and_unmapped_gap():
    cat, sha, path = m.load_catalog()
    row = dict(m.capabilities(cat)['wechat_mp.articles.comments.list'])
    row.update(m.load_contracts(Path(path).parent)['wechat_mp.articles.comments.list'])
    assert m.build_plan(row, {}, None, path, sha, None)['status'] == 'incomplete'
    assert m.build_plan({'id': 'demo.list'}, {}, None, path, sha, None)['status'] == 'needs_contract'
    assert m.GAP_ENDPOINTS['x_following_timeline'] == ()

def test_no_key_send_never_calls_network(monkeypatch):
    monkeypatch.delenv('DATAXAPI_API_KEY', raising=False)
    plan = {'status': 'planned', 'method': 'GET', 'path': '/v1/x', 'params': {}, 'x_max_price_usd': 0.01,
            'idempotency_key': 'test', 'missing_required': []}
    import requests
    def forbidden(*a, **k): raise AssertionError('network must not be called without key')
    monkeypatch.setattr(requests, 'get', forbidden)
    monkeypatch.setattr(requests, 'post', forbidden)
    with tempfile.TemporaryDirectory() as t:
        result = m.send_plan(plan, None, 5, Path(t))
    assert result['status'] == 'failed' and result['attempted'] is False
    assert result['error'] == 'DATAXAPI_API_KEY_not_configured'

def test_key_never_persisted_in_error_text(monkeypatch):
    key = 'dx_SECRET_VALUE_FOR_TEST'
    monkeypatch.setenv('DATAXAPI_API_KEY', key)
    assert '<redacted-key>' in m.redact('failed for ' + key, key)
    assert key not in m.redact('failed for ' + key, key)

def test_local_search_finds_known_and_unknown():
    cat, _, _ = m.load_catalog()
    assert any(r['id'] == 'wechat_mp.articles.comments.list' for r in m.local_search(cat, 'wechat article comments', 10))
    assert m.local_search(cat, 'dianping reviews', 10) == []
