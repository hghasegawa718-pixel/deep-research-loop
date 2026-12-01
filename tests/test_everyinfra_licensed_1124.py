import sys, json, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import research_everyinfra as m


def test_official_catalog_counts_and_gap_projection():
    cat, sha, path = m.load_catalog()
    assert len(cat['platforms']) == 106
    assert len(cat['capabilities']) == 626
    assert sha == '353b92bc525a94b0a7c2eea9d9bb5878bec1f5cc778536de2af50954f0269b2d'
    p = json.loads((Path(path).parent / 'gap-contracts.json').read_text(encoding='utf-8'))
    assert p['source_sha256'] == sha
    assert p['catalog_platforms'] == 106 and p['catalog_capabilities'] == 626
    assert p['gaps']['x_following_timeline']['mapped'] is False
    for gap, target in m.GAPS.items():
        if target is None:
            continue
        assert p['gaps'][gap]['mapped'] is True
        assert m.find_capability(cat, *target) is not None


def test_plan_required_params_and_licensing_boundary():
    cat, sha, path = m.load_catalog()
    plan = m.build_plan(cat, 'zhihu', 'comment_replies',
                        {'url': 'https://www.zhihu.com/question/1/answer/2', 'comment_id': 'c1'},
                        'zhihu_comment_replies', 0.01, path, sha)
    assert plan['status'] == 'planned'
    assert plan['platform'] == 'zhihu' and plan['action'] == 'comment_replies'
    assert plan['x_max_price_usd'] <= 0.01
    assert plan['licensed_route'] is True and plan['anonymous'] is False
    assert plan['cookies_read'] is False and plan['complete'] is False
    assert plan['automatic_retries'] == 0
    missing = m.build_plan(cat, 'zhihu', 'comment_replies', {}, None, None, path, sha)
    assert missing['status'] == 'incomplete' and missing['missing_required'] == ['url', 'comment_id']
    unknown = m.build_plan(cat, 'zhihu', 'comment_replies',
                           {'url': 'u', 'comment_id': 'c', 'cookie': 'x'}, None, None, path, sha)
    assert unknown['status'] == 'incomplete' and unknown['unknown_params'] == ['cookie']


def test_unknown_capability_and_unmapped_gap_are_explicit():
    cat, sha, path = m.load_catalog()
    plan = m.build_plan(cat, 'example', 'comments', {}, None, None, path, sha)
    assert plan['status'] == 'unknown_capability'
    assert m.GAPS['x_following_timeline'] is None


def test_no_key_send_never_calls_network(monkeypatch):
    monkeypatch.delenv(m.KEY_ENV, raising=False)
    import requests
    def forbidden(*a, **k): raise AssertionError('network must not be called without key')
    monkeypatch.setattr(requests, 'post', forbidden)
    plan = {'status': 'planned', 'platform': 'jd', 'action': 'reviews',
            'params': {'item_id': '1'}, 'idempotency_key': 'test'}
    with tempfile.TemporaryDirectory() as t:
        result = m.send_plan(plan, None, 5, Path(t))
    assert result['status'] == 'failed' and result['attempted'] is False
    assert result['error'] == 'EVERYINFRA_API_KEY_not_configured'


def test_send_never_persists_key(monkeypatch):
    key = 'ei_SECRET_VALUE_FOR_TEST'
    monkeypatch.setenv(m.KEY_ENV, key)
    import requests
    class R:
        status_code = 200
        text = '{"request_id":"r1","billing":{"charged_usd":0.000556},"data":[]}'
    captured = {}
    def fake_post(url, **kwargs):
        captured.update(url=url, headers=kwargs['headers'], json=kwargs['json'])
        return R()
    monkeypatch.setattr(requests, 'post', fake_post)
    plan = {'status': 'planned', 'platform': 'jd', 'action': 'reviews',
            'params': {'item_id': '1'}, 'idempotency_key': 'test'}
    with tempfile.TemporaryDirectory() as t:
        result = m.send_plan(plan, None, 5, Path(t))
        files = list(Path(t).iterdir())
        bodies = ''.join(p.read_text(encoding='utf-8') for p in files)
    assert result['status'] == 'ok' and result['attempted'] is True
    assert captured['url'] == m.BASE_URL + m.SOCIAL_PATH
    assert captured['headers']['Authorization'] == 'Bearer ' + key
    assert captured['json'] == {'platform': 'jd', 'action': 'reviews',
                                'params': {'item_id': '1'}, 'mode': 'sync'}
    assert key not in bodies and '<redacted-key>' in m.redact(key, key)


def test_param_parser_rejects_cookie_style_arguments():
    assert m.parse_params(['url=https://example.invalid/a', 'limit=10']) == {
        'url': 'https://example.invalid/a', 'limit': '10'}
