"""Offline public-source tests: real URL, HTML and HTTP parsers; no network."""
from __future__ import annotations

import io
import socket
import ssl
from types import SimpleNamespace

import pytest

from scripts.tools import research_public_sources as public


URL = 'https://docs.example.org/article'
IP = '93.184.216.34'
V6 = '2606:4700:4700::1111'


class FakeNetwork:
    AF_INET = socket.AF_INET
    AF_INET6 = socket.AF_INET6
    SOCK_STREAM = socket.SOCK_STREAM
    IPPROTO_TCP = socket.IPPROTO_TCP

    def __init__(self):
        self.answers = [IP]
        self.lookups = []
        self.connections = []
        self.requests = []
        self.sni = []
        self.families = []
        self.timeouts = []
        self.cert_error = False
        self.reply(b'Public source')

    def reply(self, body, *, status=200, mime='text/html; charset=UTF-8', headers=''):
        head = f'HTTP/1.1 {status} Test\r\n'
        if mime is not None:
            head += f'Content-Type: {mime}\r\n'
        self.stream = io.BytesIO((head + headers + '\r\n').encode('ascii') + body)

    def getaddrinfo(self, name, port, **kwargs):
        self.lookups.append((name, port))
        return [(self.AF_INET6 if ':' in ip else self.AF_INET, self.SOCK_STREAM,
                 self.IPPROTO_TCP, '', (ip, port)) for ip in self.answers]

    def socket(self, family, kind):
        assert kind == self.SOCK_STREAM
        self.families.append(family)
        return self

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def settimeout(self, timeout):
        assert 0 < timeout <= public._IDLE_TIMEOUT
        self.timeouts.append(timeout)

    def connect(self, address):
        self.connections.append(address)

    def wrap_socket(self, raw, *, server_hostname):
        assert raw is self
        self.sni.append(server_hostname)
        if self.cert_error:
            raise ssl.SSLCertVerificationError('fixture mismatch')
        return self

    def sendall(self, request):
        self.requests.append(request)

    def recv_into(self, buffer, size):
        return self.stream.readinto(memoryview(buffer)[:size])


@pytest.fixture(autouse=True)
def net(monkeypatch):
    network = FakeNetwork()
    monkeypatch.setattr(public, 'socket', network)

    def context(protocol):
        assert protocol == ssl.PROTOCOL_TLS_CLIENT
        return SimpleNamespace(load_default_certs=lambda: None, wrap_socket=network.wrap_socket)

    monkeypatch.setattr(public, 'ssl', SimpleNamespace(
        SSLContext=context, PROTOCOL_TLS_CLIENT=ssl.PROTOCOL_TLS_CLIENT))
    return network


def test_url_is_static_canonical_and_idempotent(net):
    cases = {
        'HTTPS://Docs.Example.ORG.:443/article#news': URL,
        'https://example.org': 'https://example.org/',
        'https://bücher.de/文?q=é&n=1': 'https://xn--bcher-kva.de/%E6%96%87?q=%C3%A9&n=1',
        'https://[2606:4700:4700:0:0:0:0:1111]:443/': f'https://[{V6}]/',
        URL + '?q=x%20y&tag=a&tag=b': URL + '?q=x%20y&tag=a&tag=b',
    }
    for raw, canonical in cases.items():
        assert public.validate_url(raw) == canonical
        assert public.validate_url(canonical) == canonical
    assert not net.lookups and not net.families


@pytest.mark.parametrize('url', [
    None, b'bad', '', 'file:///tmp/test', 'http://example.org', '/relative', 'https:///a',
    'https://example.org:80', 'https://example.org:444', 'https://example.org:',
    'https://user:pass@example.org/', 'https://@example.org/', 'https://u@example.org/',
    'https://example.org\\@invalid.org', 'https://%65xample.org/', 'https://bad..org',
    'https://-bad.org/', 'https://example.org\r\n/Header', URL + '%0a', URL + '%xx',
    URL + '?access_Token=fixture', URL + '?%61pi_key=fixture', URL + '?X-Amz-Signature=x',
    URL + ';jsessionid=x', URL + '?q=hi&password=fixture', URL + '?auth=fixture',
    'https://localhost', 'https://localhost.', 'https://service.localhost/',
    'https://service.internal', 'https://intranet', 'https://printer.local',
    'https://127.1', 'https://2130706433', 'https://0x7f.0.0.1', 'https://0177.0.0.1',
    'https://127.0.0.1', 'https://10.0.0.1', 'https://192.168.0.2', 'https://172.16.0.1',
    'https://100.64.0.1', 'https://169.254.169.254', 'https://224.0.0.1', 'https://0.0.0.0',
    'https://192.0.2.5/', 'https://[::1]', 'https://[::ffff:127.0.0.1]',
    'https://[fe80::1%25eth0]', 'https://[2001:db8::1]', 'https://[fc00::1]',
    'https://[64:ff9b::7f00:1]', 'https://[2002:7f00:1::]', 'https://[ff02::1]',
])
def test_invalid_url_never_reaches_network(net, url):
    with pytest.raises(ValueError):
        public.fetch_public(url)
    assert not net.lookups and not net.families


def test_extract_visible_text_and_preserve_inline_words():
    source = '''<head><title>Metadata</title></head><body>
        <style>bad</style><script>bad <p>bad</p></script><!-- bad -->
        <p> An&nbsp;inter<b>national</b>   report &amp; data</p>
        <div hidden><div>nested</div>bad</div><span aria-hidden="true">bad</span>
        <template>bad</template><div style="display: none">bad</div>
        <noscript>bad</noscript><p>中文<br>正文</p></body>'''
    assert public.extract_text(source.encode()) == 'An international report & data 中文 正文'
    assert public.extract_text(b'\xef\xbb\xbf  alpha\n beta\t2 < 3') == 'alpha beta 2 < 3'
    assert public.extract_text(b'<script>nothing</script>') == ''
    with pytest.raises(ValueError):
        public.extract_text(b'\xff')


def test_one_pinned_connection_with_original_hostname_and_original_bytes(net):
    body = '\ufeff<p>公开 &amp; text</p>\n'.encode()
    net.reply(body, headers=f'Content-Length: {len(body)}\r\nSet-Cookie: ignore=x\r\n')
    assert public.fetch_public('https://DOCS.Example.org:443/article?q=文#note') == body
    assert net.lookups == [('docs.example.org.', 443)]
    assert net.connections == [(IP, 443)]
    assert net.sni == ['docs.example.org']
    assert net.families == [socket.AF_INET]
    assert len(net.timeouts) >= 4
    request, = net.requests
    assert request.startswith(b'GET /article?q=%E6%96%87 HTTP/1.1\r\nHost: docs.example.org\r\n')
    assert b'Accept-Encoding: identity' in request
    assert not any(name in request.lower() for name in (b'cookie', b'authorization', b'proxy', b'#note'))
    assert public.extract_text(body) == '公开 & text'


def test_public_ipv6_preserves_brackets_only_in_host_header(net):
    assert public.fetch_public(f'https://[{V6}]') == b'Public source'
    assert not net.lookups
    assert net.connections == [(V6, 443)] and net.families == [socket.AF_INET6]
    assert net.sni == [V6] and f'Host: [{V6}]'.encode() in net.requests[0]


@pytest.mark.parametrize('answers', [[], ['::1'], [IP, '10.0.0.1'], ['192.168.1.1', V6],
                                    [IP, '169.254.169.254'], ['203.0.113.7'], ['ff02::1']])
def test_no_connection_if_any_dns_answer_is_nonpublic(net, answers):
    net.answers = answers
    with pytest.raises((ValueError, OSError)):
        public.fetch_public(URL)
    assert len(net.lookups) == 1 and not net.families


def test_verification_failure_precedes_get(net):
    net.cert_error = True
    with pytest.raises(ssl.SSLCertVerificationError):
        public.fetch_public(URL)
    assert net.sni == ['docs.example.org'] and not net.requests


@pytest.mark.parametrize('status', [204, 206, 301, 302, 307, 308, 401, 403, 429, 500])
def test_no_redirects_or_error_responses(net, status):
    net.reply(b'Other page', status=status, headers='Location: https://other.example.org/\r\n')
    with pytest.raises(ValueError):
        public.fetch_public(URL)
    assert len(net.lookups) == len(net.requests) == 1


@pytest.mark.parametrize('mime', [None, 'image/png', 'application/pdf', 'application/octet-stream',
                                  'text/javascript', 'text/html; charset=GBK'])
def test_fail_closed_on_content_type(net, mime):
    net.reply(b'plain looking content', mime=mime)
    with pytest.raises(ValueError):
        public.fetch_public(URL)


@pytest.mark.parametrize('body', [
    b'', b' \r\n\t', b'\xff\xfe', b'x\x00y', b'%PDF-1.4', b'<script>x</script>',
    b'<html><title>Just a moment...</title>Loading</html>', b'Please sign in to continue',
    b'<form><input type="PASSWORD">User account</form>', b'Verify you are human',
    b'<form id="challenge-form">Please wait</form>', '<h1>请先登录</h1>'.encode(),
    '<title>安全验证</title><p>访问中</p>'.encode(),
])
def test_no_empty_binary_or_login_evidence(net, body):
    net.reply(body)
    with pytest.raises(ValueError):
        public.fetch_public(URL)


@pytest.mark.parametrize('headers', [
    'Content-Encoding: gzip\r\n', 'Content-Length: 42\r\n', 'Content-Length: -1\r\n',
    'Content-Length: 4\r\nContent-Length: 4\r\n', 'Transfer-Encoding: gzip\r\n',
    'Transfer-Encoding: chunked\r\nContent-Length: 4\r\n', 'Content-Length: 99999999\r\n',
])
def test_no_compressed_ambiguous_or_incomplete_response(net, headers):
    net.reply(b'text', headers=headers)
    with pytest.raises(ValueError):
        public.fetch_public(URL)


def test_stream_limit_applies_even_without_length(net, monkeypatch):
    monkeypatch.setattr(public, '_MAX_BYTES', 4)
    net.reply(b'four', mime='text/plain')
    assert public.fetch_public(URL) == b'four'
    net.reply(b'extra')
    with pytest.raises(ValueError):
        public.fetch_public(URL)
    headers = 'Transfer-Encoding: chunked\r\n'
    net.reply(b'4\r\nfour\r\n0\r\n\r\n', headers=headers)
    assert public.fetch_public(URL) == b'four'
    net.reply(b'4\r\nfour\r\n1\r\n!\r\n0\r\n\r\n', headers=headers)
    with pytest.raises(ValueError):
        public.fetch_public(URL)


def test_malformed_http_is_a_value_error(net):
    net.stream = io.BytesIO(b'Not HTTP\r\n')
    with pytest.raises(ValueError):
        public.fetch_public(URL)


def test_deadline_is_shared_across_reads(net, monkeypatch):
    now = [0.0]
    monkeypatch.setattr(public, 'time', SimpleNamespace(monotonic=lambda: now[0]))
    recv = net.recv_into

    def slow_recv(buffer, size):
        now[0] += 1.0
        return recv(buffer, min(1, size))

    monkeypatch.setattr(net, 'recv_into', slow_recv)
    with pytest.raises(TimeoutError):
        public.fetch_public(URL)
    assert now[0] == public._TIMEOUT


def test_resolver_failure_never_opens_socket(net, monkeypatch):
    def dns_timeout(*args, **kwargs):
        raise TimeoutError('fixture')

    monkeypatch.setattr(net, 'getaddrinfo', dns_timeout)
    with pytest.raises(TimeoutError):
        public.fetch_public(URL)
    assert not net.families


def test_fresh_lookup_and_no_cookie_replay(net):
    net.reply(b'First source', headers='Set-Cookie: fake=fixture\r\n')
    assert public.fetch_public(URL) == b'First source'
    net.answers = [V6]
    net.reply(b'Second source')
    assert public.fetch_public(URL) == b'Second source'
    assert net.connections == [(IP, 443), (V6, 443)]
    assert net.requests[0] == net.requests[1]
    net.answers = ['127.0.0.1']
    with pytest.raises(ValueError):
        public.fetch_public(URL)
    assert len(net.requests) == 2


@pytest.mark.parametrize('parameter', ['username', 'AWSAccessKeyId', 'secret_key', 'access_token'])
def test_no_account_or_credential_query(net, parameter):
    with pytest.raises(ValueError):
        public.fetch_public(f'{URL}?year=2020&{parameter}=fixture')
    assert not net.lookups


@pytest.mark.parametrize('page', ['Please solve the CAPTCHA', '登录以继续阅读',
                                  '本文仅供会员阅读。请先登录', 'Verify you are not a robot'])
def test_obvious_text_challenge_is_not_evidence(net, page):
    net.reply(page.encode(), mime='text/plain')
    with pytest.raises(ValueError):
        public.fetch_public(URL)
