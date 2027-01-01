"""Offline Web port contract; mock the wire, not the shared Jina transport."""
import json
from unittest.mock import Mock
import urllib.error
import urllib.request

import pytest

import research_web_public as web


URL = 'https://example.org/news'


@pytest.fixture
def wire(monkeypatch):
    opener = Mock()
    monkeypatch.setattr(web, '_opener', lambda *args: opener)
    return opener.open


def response(text):
    obj = Mock(status=200)
    obj.__enter__ = Mock(return_value=obj)
    obj.__exit__ = Mock(return_value=False)
    obj.geturl.return_value = 'https://r.jinaai.cn/' + URL
    obj.read.return_value = text.encode()
    return obj


def exa(text, error=False):
    return json.dumps({'jsonrpc': '2.0', 'id': 1, 'result': {
        'content': [{'type': 'text', 'text': text}], 'isError': error}})


@pytest.mark.parametrize('sse', [True, False])
def test_index_public_only_and_bounded(wire, sse):
    data = exa('Title: private\nURL: http://127.0.0.1/\nTitle: secret\nURL: https://example.org/?token=bad\n'
               'Title: 新闻\nURL: ' + URL + '#anchor\nPublished: 2026\nAuthor: A\nHighlights:\n摘要\n'
               'Title: duplicate\nURL: ' + URL + '\nTitle: title only\nURL: https://example.org/more\n'
               'Title: over budget\nURL: https://example.org/evenmore')
    wire.return_value = response('event: message\ndata: ' + data + '\n\ndata: [DONE]\n' if sse else data)
    rows = web.search('新闻 site:example.org', 2, 7)
    assert [row['url'] for row in rows] == [URL, 'https://example.org/more']
    assert rows[0]['kind'] == 'search_result' and rows[0]['text'] == '摘要'
    assert rows[0]['title'] == '新闻' and rows[0]['published_at'] == '2026' and rows[0]['author'] == 'A'
    assert rows[0]['id'] and rows[0]['id'] != rows[1]['id']
    wire.assert_called_once()
    request = wire.call_args.args[0]
    assert request.full_url == 'https://mcp.exa.ai/mcp' and wire.call_args.kwargs['timeout'] == 7
    assert not {'authorization', 'cookie', 'x-api-key'} & {k.lower() for k, v in request.header_items()}
    assert json.loads(request.data)['params'] == {'name': 'web_search_exa', 'arguments': {
        'query': '新闻 site:example.org', 'objective': '新闻 site:example.org', 'numResults': 2}}


@pytest.mark.parametrize(('body', 'reason'), [
    (exa('insufficient credits', True), 'rate-limited'),
    (json.dumps({'error': {'code': 429}}), 'http-429'),
    (json.dumps({'error': {'message': 'Access denied'}}), 'access-denied'),
    ('not JSON', 'invalid-response'), ('{}', 'invalid-response'),
    (exa('no hits'), 'upstream-error'), (exa('Title: A\nURL: file:///not-public'), 'no-usable-results'),
])
def test_exa_refusal_or_invalid_is_not_zero_hits(wire, body, reason):
    wire.return_value = response(body)
    with pytest.raises(web.WebError, match=reason):
        web.search('q')
    wire.assert_called_once()


@pytest.mark.parametrize('url', [
    'file:///x', 'javascript:alert(1)', 'http://localhost/', 'https://home.lan/', 'https://host.internal',
    'https://user:pw@example.org/', 'https://example.org:bad/', 'https://example.org:8443',
    'http://127.0.0.1/', 'http://0x7f.1', 'https://[::1]', 'https://2130706433/', 'http://10.0.0.1',
    'https://example.org\\@internal/', 'https://example.org/%0d', 'https://example.org/?api%5fkey=x',
    'https://example.org/?xsec_token=abc', 'https://example.org/path;jsessionid=abc',
])
def test_reject_unsafe_read_before_network(wire, url):
    with pytest.raises(web.WebError, match='invalid-url'):
        web.read(url)
    wire.assert_not_called()


def test_reader_parse_header_only_with_no_spurious_refusal(wire):
    body = '正文\nWarning: Target URL returned error 404\n[Log in](https://example.org/login)'
    wire.return_value = response('Title: 登录指南\nURL Source: ' + URL + '\nPublished Time: 2026\nMarkdown Content:\n' + body)
    item = web.read(URL, 7)
    assert item['title'] == '登录指南' and item['text'] == body and item['published_at'] == '2026'
    assert item['url'] == URL and item['kind'] == 'page_text' and item['reader'] == 'https://r.jinaai.cn/'
    wire.assert_called_once()
    request = wire.call_args.args[0]
    assert request.full_url == item['reader'] + URL and wire.call_args.kwargs['timeout'] == 7
    assert not {'authorization', 'cookie'} & {k.lower() for k, v in request.header_items()}


@pytest.mark.parametrize(('action', 'code'), [('search', 403), ('search', 429), ('read', 401), ('read', 429), ('read', 302)])
def test_no_http_retries(wire, action, code):
    wire.side_effect = urllib.error.HTTPError(URL, code, 'refused', {}, None)
    with pytest.raises(web.WebError) as caught:
        web.read(URL) if action == 'read' else web.search('q')
    assert caught.value.boundary and caught.value.http_status == code
    wire.assert_called_once()


@pytest.mark.parametrize('code', [404, 410, 401, 403, 429])
def test_target_refusal_is_not_page_text(wire, code):
    wire.return_value = response(f'Title: Hello\nWarning: Target URL returned error {code}: Error\nMarkdown Content:\nOops')
    with pytest.raises(web.WebError) as caught:
        web.read(URL)
    assert caught.value.boundary and caught.value.http_status == code
    assert str(caught.value) == ('not-found' if code in (404, 410) else f'http-{code}')
    wire.assert_called_once()


@pytest.mark.parametrize(('page', 'reason'), [
    ('Title: Log In | Example\nMarkdown Content:\nEnter your details', 'login-required'),
    ('Title: Story\nMarkdown Content:\n请登录后继续', 'login-required'),
    ('Title: Story\nMarkdown Content:\nSign in\nLog in to continue.', 'login-required'),
    ('Title: Story\nMarkdown Content:\n## Performing security verification\nWait.', 'captcha'),
    ('Title: Story\nMarkdown Content:\nAccess denied\nRef: 123', 'access-denied'),
    ('Title: Attention Required! | Cloudflare\nMarkdown Content:\nRay ID: abc', 'access-denied'),
    ('Title: Just a moment...\nWarning: This page may be requiring CAPTCHA\nMarkdown Content:\nWait', 'captcha'),
    ("Title: post\nMarkdown Content:\n# You've been blocked by network security.\nTo continue, log in to your Reddit account or use your developer token.", 'access-denied'),
    ('Whoa there, pardner! Your request has been blocked due to a network policy.', 'access-denied'),
    ('Title: story\nMarkdown Content:\nstory', 'insufficient-content'),
    ('Title: shell\nURL Source: https://example.org/', 'insufficient-content'),
])
def test_reject_walls_and_shells(wire, page, reason):
    wire.return_value = response(page)
    with pytest.raises(web.WebError, match=reason):
        web.read('https://www.reddit.com/r/example/')
    wire.assert_called_once()


def test_cli_read_search_and_failure_receipts(wire, tmp_path):
    argv = ['--output-dir', str(tmp_path), '--timeout', '5']
    path = tmp_path / 'result.json'
    wire.return_value = response('Title: 标题\nMarkdown Content:\n正文')
    assert web.main([*argv, '--url', URL]) == 0
    receipt = json.loads(path.read_text(encoding='utf-8'))
    assert receipt['status'] == 'ok' and receipt['complete'] is False and receipt['stop_reason'] == 'OK'
    assert receipt['items'][0]['text'] == '正文' and receipt['action'] == 'read'
    wire.return_value = response(exa('Title: story\nURL: ' + URL + '\nText:\nsnippet'))
    assert web.main([*argv, '--query', 'story', '--limit', '1']) == 0
    receipt = json.loads(path.read_text(encoding='utf-8'))
    assert receipt['items'][0]['kind'] == 'search_result' and receipt['complete'] is False
    wire.return_value = response(exa('rate limited, private detail', True))
    assert web.main([*argv, '--query', 'story']) == 2
    receipt = json.loads(path.read_text(encoding='utf-8'))
    assert receipt['status'] == 'blocked' and receipt['stop_reason'] == 'rate-limited'
    assert not receipt['items'] and receipt['complete'] is False and 'private detail' not in str(receipt)


def test_budget_and_size_checks(wire, monkeypatch):
    with pytest.raises(web.WebError, match='bad-input'):
        web.search('q', 0)
    with pytest.raises(web.WebError, match='bad-input'):
        web.read(URL, float('nan'))
    wire.assert_not_called()
    monkeypatch.setattr(web, '_MAX_BYTES', 16)
    wire.return_value = response('public article too long')
    with pytest.raises(web.WebError, match='response-too-large'):
        web.read(URL)
    with pytest.raises(web.WebError, match='response-too-large'):
        web.search('q')
    assert wire.call_count == 2


def test_no_redirects_or_environment_proxy(monkeypatch):
    monkeypatch.setenv('HTTPS_PROXY', 'http://127.0.0.1:1234')
    handlers = web._opener().handlers
    assert not any(isinstance(h, urllib.request.ProxyHandler) and h.proxies for h in handlers)
    redirects = [h for h in handlers if isinstance(h, urllib.request.HTTPRedirectHandler)]
    assert len(redirects) == 1 and redirects[0].redirect_request() is None
