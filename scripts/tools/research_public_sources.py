"""Small, anonymous HTTPS reader for independent public-source checks.

No general redirect following, proxy lookup, cookie jar, browser state, client certificates or
caller-controlled headers. URL validation alone does not establish reachability.
"""
from __future__ import annotations

import http.client
import io
import ipaddress
import json
import os
from contextlib import contextmanager
from contextvars import ContextVar
import re
import socket
import ssl
import threading
import time
from concurrent.futures import Future, TimeoutError as FutureTimeout
from html.parser import HTMLParser
from urllib.parse import parse_qsl, quote, unquote, urljoin, urlsplit, urlunsplit

__all__ = ["validate_url", "fetch_public", "extract_text"]

_MAX_BYTES = 2 * 1024 * 1024
_MAX_URL = 8192
_TIMEOUT = 12.0
_IDLE_TIMEOUT = 5.0
_DNS_SLOTS = threading.BoundedSemaphore(16)
_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
_LOCAL = (".localhost", ".local", ".localdomain", ".lan", ".internal", ".home",
          ".corp", ".intranet", ".arpa", ".onion", ".invalid", ".test")
_CREDENTIAL = re.compile(
    r"(?:token|apikey|accesskey(?:id)?|privatekey|secret(?:key)?|password|passwd|"
    r"credentials?|signature|authorization|cookie|sessionid|sessionkey|authticket|"
    r"username|authkey|clientid)$"
    r"|^(?:user|login|auth|xauth|bearer|key|sig|pwd|pass|session|sid|jwt|oauth|code|ticket|hmac)$"
)
# Be conservative across Python versions with different IANA registry snapshots.
_V4_SPECIAL = tuple(map(ipaddress.ip_network, (
    "192.0.0.0/24", "192.88.99.0/24", "168.63.129.16/32",
)))
_V6_UNICAST = ipaddress.ip_network("2000::/3")
_V6_SPECIAL = tuple(map(ipaddress.ip_network, (
    "2001::/23", "2001:db8::/32", "2002::/16", "3fff::/20",
)))


def _public_ip(address: str):
    ip = ipaddress.ip_address(address)
    if (not ip.is_global or ip.is_multicast or ip.is_reserved or '%' in address
            or (ip.version == 4 and any(ip in net for net in _V4_SPECIAL))
            or (ip.version == 6 and (ip not in _V6_UNICAST
                                     or any(ip in net for net in _V6_SPECIAL)))):
        raise ValueError("non-public source address")
    return ip


def _authority(value: str) -> str:
    if not value or '@' in value or '%' in value:
        raise ValueError("missing host, credentials or scoped address")
    host = value.removesuffix(':443')
    if host.startswith('[') and host.endswith(']'):
        ip = _public_ip(host[1:-1])
        if ip.version != 6:
            raise ValueError("invalid IPv6 literal")
        return f'[{ip}]'
    if ':' in host:
        raise ValueError("only HTTPS port 443 is allowed")
    host = host.encode('idna').decode('ascii').lower().removesuffix('.')
    if re.fullmatch(r'[0-9.]+', host):
        return str(_public_ip(host))
    labels = host.split('.')
    if (len(host) > 253 or len(labels) < 2 or host.endswith(_LOCAL)
            or not all(_LABEL.fullmatch(part) for part in labels)
            or not re.fullmatch(r'[a-z]{2,63}|xn--[a-z0-9-]+', labels[-1])):
        raise ValueError("invalid or local source host")
    return host


def validate_url(url: str) -> str:
    """Canonicalize an HTTPS URL without DNS; discard the client-only fragment."""
    if (not isinstance(url, str) or not url or len(url) > _MAX_URL
            or re.search(r'[\s\x00-\x1f\x7f\\]|%(?![a-fA-F0-9]{2})', url)):
        raise ValueError("invalid source URL")
    parts = urlsplit(url)
    if parts.scheme != 'https':
        raise ValueError("HTTPS required")
    authority = _authority(parts.netloc)
    target = unquote(parts.path + '?' + parts.query, errors='strict')
    if re.search(r'[\x00-\x1f\x7f\\]', target):
        raise ValueError("invalid source request target")
    # Also check percent-encoded names and path parameters such as ;jsessionid.
    for field in re.split(r'[?&;]', target)[1:]:
        name = field.partition('=')[0].lower()
        if '%' in name or _CREDENTIAL.search(re.sub('[^a-z0-9]', '', name)):
            raise ValueError("credential parameters are not public sources")
    safe = "/%:@!$&'()*+,;=-._~"
    path = quote(parts.path or '/', safe=safe)
    query = quote(parts.query, safe=safe + '?')
    result = urlunsplit(('https', authority, path, query, ''))
    if len(result) > _MAX_URL:
        raise ValueError("source URL too long")
    return result


def _remaining(deadline: float) -> float:
    left = deadline - time.monotonic()
    if left <= 0:
        raise TimeoutError("public source deadline exceeded")
    return min(left, _IDLE_TIMEOUT)


_TUN_RANGE = ipaddress.ip_network('198.18.0.0/15')
_RESOLVERS = {'google': '8.8.8.8', 'alidns': '223.5.5.5'}
_TRACE = ContextVar('public_source_trace', default=None)


@contextmanager
def fetch_trace():
    # Per attempt, including concurrent collections and independent reviewer reads.
    trace = {}
    token = _TRACE.set(trace)
    try:
        yield trace
    finally:
        _TRACE.reset(token)


def _trace(**fields):
    trace = _TRACE.get()
    if trace is not None:
        trace.update(fields)


def _dns_answer(raw, host):
    # Require exactly the requested question and a complete, non-branching CNAME chain.
    if len(raw) > 65536:
        raise ValueError('invalid DNS response')
    try:
        data = json.loads(raw)
        q = data['Question']
        if isinstance(q, list):
            q, = q
        if (type(data['Status']) is not int or data['Status'] != 0 or data['TC'] is not False
                or type(q['type']) is not int or q['type'] != 1
                or q['name'].lower().removesuffix('.') != host):
            raise ValueError('DNS question or status mismatch')
        records = data['Answer']
        if not isinstance(records, list) or not 1 <= len(records) <= 64:
            raise ValueError('missing DNS answer')
        aliases, addresses = {}, {}
        for row in records:
            if type(row['type']) is not int:
                raise ValueError('invalid DNS type')
            owner = row['name'].lower().removesuffix('.')
            value = row['data']
            if row['type'] == 5 and owner not in aliases:
                alias = value.lower().removesuffix('.')
                if _authority(alias) != alias or re.fullmatch(r'[0-9.]+', alias):
                    raise ValueError('invalid DNS alias')
                aliases[owner] = alias
            elif row['type'] == 1 and isinstance(value, str):
                ip = _public_ip(value)
                if ip.version != 4:
                    raise ValueError('unexpected address family')
                addresses.setdefault(owner, []).append(ip)
            else:
                raise ValueError('unexpected DNS record')
        visited = set()
        target = host
        for _ in range(8):
            if target not in aliases:
                break
            visited.add(target)
            target = aliases.pop(target)
            if target in visited:
                raise ValueError('invalid DNS chain')
        if aliases or set(addresses) != {target}:
            raise ValueError('unbound DNS answer')
        return addresses[target][0]
    except (AttributeError, IndexError, KeyError, TypeError, RecursionError) as exc:
        raise ValueError('invalid DNS response') from exc


def _tun_address(host, deadline):
    # Explicit per-process choice. No source URL, headers or query parameters go to DNS.
    provider = os.environ.get('DRL_TUN_DNS', 'system')
    _trace(fake_ip=True, stage='dns', resolver='system')
    if provider not in _RESOLVERS:
        raise ValueError('synthetic DNS address')
    endpoint = _RESOLVERS[provider]
    _trace(resolver=provider, stage='dns-https')
    try:
        raw = _https_get(urlsplit(f'https://{endpoint}/resolve?name={host}&type=A'),
                         _public_ip(endpoint), deadline)
        return _dns_answer(raw, host)
    except (ValueError, OSError) as exc:
        _trace(dns_error=failure_code(exc))
        raise ValueError('TUN DNS verification failed') from exc


def _resolve(host: str, deadline: float):
    if ':' in host or re.fullmatch(r'[0-9.]+', host):
        return _public_ip(host)
    # getaddrinfo has no timeout. Bound both the caller's wait and the number of
    # outstanding resolver threads. A late answer can never initiate a connection.
    result = Future()

    def lookup():
        try:
            answers = socket.getaddrinfo(host + '.', 443, type=socket.SOCK_STREAM,
                                         proto=socket.IPPROTO_TCP)
            result.set_result(answers)
        except Exception as exc:
            result.set_exception(exc)
        finally:
            _DNS_SLOTS.release()

    if not _DNS_SLOTS.acquire(timeout=_remaining(deadline)):
        raise TimeoutError("public source resolver busy")
    try:
        threading.Thread(target=lookup, daemon=True).start()
    except RuntimeError as exc:
        _DNS_SLOTS.release()
        raise OSError("public source resolver unavailable") from exc
    try:
        answers = result.result(timeout=_remaining(deadline))
    except FutureTimeout as exc:
        raise TimeoutError("public source DNS timeout") from exc
    if not answers:
        raise OSError("no public source address")
    # Reject mixed answers as a unit, then pin exactly one numeric address.
    if all(ipaddress.ip_address(item[4][0]) in _TUN_RANGE for item in answers):
        return _tun_address(host, deadline)
    addresses = [_public_ip(item[4][0]) for item in answers]
    return addresses[0]


class _Wire(io.RawIOBase):
    """HTTPResponse socket adapter: budget every read, including headers/chunks."""

    def __init__(self, tls, deadline):
        self.tls = tls
        self.deadline = deadline
        self.left = _MAX_BYTES + 65536  # bound framing overhead too

    def makefile(self, mode):
        return io.BufferedReader(self)

    def readable(self):
        return True

    def readinto(self, buffer):
        if not self.left:
            raise ValueError("source response exceeds wire limit")
        self.tls.settimeout(_remaining(self.deadline))
        size = self.tls.recv_into(buffer, min(len(buffer), self.left))
        self.left -= size
        return size


_TEXT_TYPE = re.compile(
    r'(?:text/(?:plain|html|markdown|csv|xml)|application/(?:xhtml\+xml|json|xml))'
    r'(?:\s*;\s*charset\s*=\s*"?(?:utf-?8|us-ascii)"?)?', re.I,
)


class _Redirect(ValueError):
    def __init__(self, status, location):
        super().__init__(f'public source HTTP {status}')
        self.status = status
        self.location = location


def _article_destination(parts, redirect):
    # Narrow legacy mobile-to-canonical mapping, not general redirect support.
    if (parts.hostname != 'www.chuapp.com' or parts.path != '/mobile.php'
            or not redirect.location or not redirect.location.isascii()
            or re.search(r'[\s\x00-\x1f\x7f\\#]', redirect.location)):
        raise redirect
    dest = urlsplit(validate_url(urljoin(parts.geturl(), redirect.location)))
    fields = parse_qsl(parts.query, keep_blank_values=True, max_num_fields=3)
    values = dict(fields)
    if (dest.netloc != parts.netloc or dest.path != '/' or len(fields) != 3
            or set(values) != {'c', 'a', 'id'} or values['c'] != 'Article'
            or values['a'] != 'index' or not re.fullmatch('[0-9]{1,15}', values['id'])
            or sorted(fields) != sorted(parse_qsl(dest.query, keep_blank_values=True, max_num_fields=3))):
        raise redirect
    return dest


def _read_response(tls, deadline: float) -> bytes:
    with http.client.HTTPResponse(_Wire(tls, deadline), method='GET') as response:
        response.begin()
        if response.status in (301, 302, 307, 308):
            raise _Redirect(response.status, response.getheader('Location'))
        if response.status != 200:
            raise ValueError(f"public source HTTP {response.status}")
        if not _TEXT_TYPE.fullmatch(response.getheader('Content-Type', '').strip()):
            raise ValueError("expected a UTF-8 text or HTML response")
        if response.getheader('Content-Encoding', 'identity').lower() != 'identity':
            raise ValueError("compressed sources are not accepted")
        length = response.getheader('Content-Length')
        transfer = response.getheader('Transfer-Encoding')
        if transfer is not None and (transfer.lower() != 'chunked' or length is not None):
            raise ValueError("ambiguous response framing")
        if length is not None and (not re.fullmatch(r'[0-9]{1,10}', length)
                                   or not 0 < int(length) <= _MAX_BYTES):
            raise ValueError("invalid public source size")
        body = response.read(_MAX_BYTES + 1)
        if len(body) > _MAX_BYTES or (length is not None and len(body) != int(length)):
            raise ValueError("oversize or incomplete public source")
        return body


_HIDDEN = set('head title script style template noscript iframe object canvas svg'.split())
_VOID = set('area base br col embed hr img input link meta param source track wbr'.split())
_BLOCK = set(('address article aside blockquote br dd div dl dt fieldset figure figcaption '
              'footer form h1 h2 h3 h4 h5 h6 header hr li main nav ol p pre section table '
              'td th tr ul').split())
_INVISIBLE = re.compile(r'(?:display\s*:\s*none|visibility\s*:\s*hidden)\b', re.I)
_GATE = re.compile(
    r'^(?:sign[ -]?in|log[ -]?in|access denied|just a moment|attention required|'
    r'authentication required|security check|captcha|robot check|are you (?:a )?human)\b'
    r'|^(?:请先登录|请登录|登录后|登录以|登录(?:\s|$)|安全验证|人机验证|访问受限|请输入验证码|验证码)'
    r'|(?:please |must )(?:sign in|log in)|(?:sign in|log in) (?:to|for) (?:view|continue|access|read)'
    r'|verify (?:that )?you(?: are|\'re) (?:a )?human|checking your browser|'
    r'(?:complete|solve|enter) (?:the |a )?captcha|verify (?:that )?you are not a robot|'
    r'enable javascript (?:and cookies to continue|to run this app)|'
    r'请完成(?:安全|人机|滑块)验证|登录后(?:才能|方可|可见|查看|继续)|请先登录', re.I,
)


class _Document(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text = []
        self.title = []
        self.in_title = False
        self.skip = []
        self.challenge = False
        self.menu_login = False
        self.menu_depth = None
        self.product_heading = False

    def handle_starttag(self, tag, attrs):
        attr = {k: v or '' for k, v in attrs}
        if tag == 'title':
            self.in_title = True
        if not self.skip and tag == 'a' and 'menuitem' in attr.get('class', '').split():
            if len(self.text) <= 32 and not ''.join(self.text).strip():
                self.menu_depth = len(self.text)
        if not self.skip and attr.get('id') == 'appHubAppName':
            self.product_heading = True
        if tag == 'input' and attr.get('type', '').lower() == 'password':
            self.challenge = True
        if tag == 'form' and re.search(r'captcha|challenge-form', attr.get('id', ''), re.I):
            self.challenge = True
        if self.skip:
            if tag == self.skip[-1]:
                self.skip.append(tag)
        elif tag not in _VOID and (tag in _HIDDEN or 'hidden' in attr
                                   or attr.get('aria-hidden', '').lower() == 'true'
                                   or _INVISIBLE.search(attr.get('style', ''))):
            self.skip.append(tag)
        elif tag in _BLOCK:
            self.text.append(' ')

    def handle_endtag(self, tag):
        if tag == 'a' and self.menu_depth is not None:
            label = ' '.join(''.join(self.text[self.menu_depth:]).split()).lower()
            self.menu_login = label in ('sign in', 'log in')
            self.menu_depth = None
        if tag == 'title':
            self.in_title = False
        if self.skip:
            if tag == self.skip[-1]:
                self.skip.pop()
        elif tag in _BLOCK:
            self.text.append(' ')

    def handle_data(self, data):
        if self.in_title:
            self.title.append(data)
        elif not self.skip:
            self.text.append(data)


def _parse(body: bytes, *, steam_product=False) -> tuple[str, bool]:
    if not isinstance(body, bytes) or len(body) > _MAX_BYTES:
        raise ValueError("invalid source bytes")
    source = body.decode('utf-8-sig', errors='strict')
    if re.search(r'[\x00-\x08\x0b\x0e-\x1f\x7f]', source) or source.startswith('%PDF-'):
        raise ValueError("non-text source")
    doc = _Document()
    try:
        doc.feed(source)
        doc.close()
    except AssertionError as exc:
        raise ValueError("malformed source markup") from exc
    visible = ' '.join(''.join(doc.text).split())
    title = ' '.join(''.join(doc.title).split())
    # Keep original visible text for citation and hash checks. A leading navigation
    # link is not itself an access gate on a fully rendered Steam product page.
    probe = visible
    if (steam_product and doc.menu_login and doc.product_heading and title.endswith(' on Steam')
            and 'About This Game' in visible and 'Release Date' in visible and len(visible) >= 500
            and not re.match(r'^(?:sign|log) in (?:to|for|or|required|please)\b', visible, re.I)):
        probe = re.sub(r'^(?:sign|log) in\s+', '', visible, count=1, flags=re.I)
    blocked = doc.challenge or bool(_GATE.search(title[:256]) or _GATE.search(probe[:512]))
    return visible, blocked


def extract_text(body: bytes) -> str:
    """Return whitespace-normalized visible text without executing page content."""
    return _parse(body)[0]


def fetch_public(url: str) -> bytes:
    """Fetch one public source; return its original bytes or raise ValueError/OSError."""
    parts = urlsplit(validate_url(url))
    host = parts.hostname
    deadline = time.monotonic() + _TIMEOUT
    _trace(stage='dns', resolver='system')
    ip = _resolve(host, deadline)
    _trace(stage='https', pinned_ip=str(ip))
    try:
        body = _https_get(parts, ip, deadline)
    except _Redirect as redirect:
        dest = _article_destination(parts, redirect)
        _trace(redirect_status=redirect.status, final_url=dest.geturl())
        body = _https_get(dest, ip, deadline)
    _trace(stage='content')
    steam_product = host == 'store.steampowered.com' and bool(re.fullmatch(r'/app/[0-9]+(?:/[^/]*)?/?', parts.path))
    text, blocked = _parse(body, steam_product=steam_product)
    if blocked:
        raise ValueError('login or verification page')
    if not text:
        raise ValueError('empty source page')
    _remaining(deadline)
    return body


def _https_get(parts, ip, deadline):
    host = parts.hostname
    ip = _public_ip(str(ip))
    target = parts.path + ('?' + parts.query if parts.query else '')
    request = (f'GET {target} HTTP/1.1\r\nHost: {parts.netloc}\r\n'
               'User-Agent: DRL-Public-Source/1.0\r\nAccept-Encoding: identity\r\n'
               'Connection: close\r\n\r\n').encode('ascii')
    # PROTOCOL_TLS_CLIENT requires certificates and checks the original hostname.
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_default_certs()
    family = socket.AF_INET6 if ip.version == 6 else socket.AF_INET
    with socket.socket(family, socket.SOCK_STREAM) as raw:
        raw.settimeout(_remaining(deadline))
        is_lookup = host in _RESOLVERS.values() and parts.path == '/resolve'
        if not is_lookup:
            _trace(stage='connect')
        raw.connect((str(ip), 443))
        raw.settimeout(_remaining(deadline))
        if not is_lookup:
            _trace(stage='tls')
        with context.wrap_socket(raw, server_hostname=host) as tls:
            if not is_lookup:
                _trace(stage='http')
            tls.settimeout(_remaining(deadline))
            tls.sendall(request)
            try:
                body = _read_response(tls, deadline)
            except http.client.HTTPException as exc:
                raise ValueError("malformed public source response") from exc
    return body


def failure_code(exc):
    """Return fixed diagnostic codes; exception strings may contain untrusted data."""
    if isinstance(exc, ssl.SSLCertVerificationError):
        return 'TLS_CERTIFICATE_INVALID'
    if isinstance(exc, ssl.SSLError):
        return 'TLS_FAILED'
    if isinstance(exc, TimeoutError):
        return 'FETCH_TIMEOUT'
    if isinstance(exc, socket.gaierror):
        return 'DNS_FAILED'
    if isinstance(exc, UnicodeError):
        return 'INVALID_TEXT_ENCODING'
    message = str(exc)
    match = re.fullmatch(r'public source HTTP ([1-5][0-9]{2})', message)
    if match:
        return 'HTTP_' + match[1]
    return {
        'synthetic DNS address': 'DNS_FAKE_IP',
        'TUN DNS verification failed': 'DNS_HTTPS_FAILED',
        'non-public source address': 'NON_PUBLIC_ADDRESS',
        'no public source address': 'DNS_NO_ANSWER',
        'login or verification page': 'ACCESS_GATE',
        'empty source page': 'SOURCE_EMPTY',
        'SOURCE_EMPTY': 'SOURCE_TOO_SHORT',
        'expected a UTF-8 text or HTML response': 'UNSUPPORTED_CONTENT_TYPE',
        'compressed sources are not accepted': 'UNSUPPORTED_COMPRESSION',
        'invalid public source size': 'INVALID_SIZE',
        'oversize or incomplete public source': 'INVALID_SIZE',
    }.get(message, 'NETWORK_ERROR' if isinstance(exc, OSError) else 'SOURCE_REJECTED')
