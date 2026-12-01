import sys, json, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import research_reddit_fetcher as m


def test_bundled_official_contract_digests():
    texts, digests = m.load_bundle()
    assert digests['ai-catalog.json'] == '0a0aa0095cbc863196588f22a925f5da1314a40cca584c7b997acfed71af410d'
    assert digests['post-comments-402.http.txt'] == '4d575049afc5eb786d5e4579029faaecf379361d1625aff308ef2e61f09b6600'
    catalog = json.loads(texts['ai-catalog.json'])
    assert catalog['host']['identifier'] == 'did:web:reddit.fetcher.sh'
    assert 'payment' in texts['index.md'].lower()


def test_plan_is_licensed_not_anonymous_and_keeps_402_boundary():
    _, digests = m.load_bundle()
    plan = m.build_plan('reddit_comments', {'id': '1xtzyoo', 'sort': 'new', 'limit': 5}, digests)
    assert plan['status'] == 'planned'
    assert plan['url'] == 'https://reddit.fetcher.sh/api/post/1xtzyoo/comments?limit=5&sort=new'
    assert plan['licensed_route'] is True and plan['anonymous'] is False
    assert plan['cookies_read'] is False and plan['complete'] is False
    assert plan['automatic_x402_payment'] is False
    assert plan['automatic_retries'] == 0
    assert plan['anonymous_probe']['http_status'] == 402
    assert plan['credential_in_package'] is False


def test_required_params_sort_and_limit_are_checked():
    _, digests = m.load_bundle()
    missing = m.build_plan('reddit_comment_replies', {'id': 'x'}, digests)
    assert missing['status'] == 'incomplete' and missing['missing_required'] == ['commentId']
    unknown = m.build_plan('reddit_comments', {'id': 'x', 'cookie': 'secret'}, digests)
    assert unknown['status'] == 'incomplete' and unknown['unknown_params'] == ['cookie']
    for bad in ({'id': 'x', 'limit': 0}, {'id': 'x', 'limit': 101}):
        try:
            m.build_plan('reddit_comments', bad, digests)
        except ValueError as exc:
            assert 'limit' in str(exc)
        else:
            raise AssertionError('limit boundary not enforced')
    try:
        m.build_plan('reddit_comments', {'id': 'x', 'sort': 'bogus'}, digests)
    except ValueError as exc:
        assert 'sort' in str(exc)
    else:
        raise AssertionError('sort boundary not enforced')


def test_send_without_key_makes_no_network_call(monkeypatch):
    monkeypatch.delenv(m.KEY_ENV, raising=False)
    import requests
    def forbidden(*a, **k): raise AssertionError('network must not be called without key')
    monkeypatch.setattr(requests, 'get', forbidden)
    plan = {'status': 'planned', 'url': m.BASE_URL + '/api/post/x/comments'}
    with tempfile.TemporaryDirectory() as t:
        result = m.send_plan(plan, 5, Path(t))
    assert result['status'] == 'failed' and result['attempted'] is False
    assert result['error'] == 'FETCHER_REDDIT_API_KEY_not_configured'


def test_send_never_persists_key(monkeypatch):
    key = 'bby_live_SECRET_FOR_TEST'
    monkeypatch.setenv(m.KEY_ENV, key)
    import requests
    class R:
        status_code = 200
        text = '{"status":200,"data":{"comments":[]}}'
    captured = {}
    def fake_get(url, **kwargs):
        captured.update(url=url, headers=kwargs['headers'])
        return R()
    monkeypatch.setattr(requests, 'get', fake_get)
    plan = {'status': 'planned', 'url': m.BASE_URL + '/api/post/x/comments'}
    with tempfile.TemporaryDirectory() as t:
        result = m.send_plan(plan, 5, Path(t))
        bodies = ''.join(p.read_text(encoding='utf-8') for p in Path(t).iterdir())
    assert result['status'] == 'ok' and result['attempted'] is True
    assert captured['headers']['Authorization'] == 'Bearer ' + key
    assert key not in bodies and result['complete'] is False
