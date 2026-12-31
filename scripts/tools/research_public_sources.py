"""Small, anonymous HTTPS reader for independent public-source checks.

No redirects, proxy lookup, cookie jar, browser state, client certificates or
caller-controlled headers. URL validation alone does not establish reachability.
"""
from __future__ import annotations

import http.client
import io
import ipaddress
import re
import socket
import ssl
import threading
import time
from concurrent.futures import Future, TimeoutError as FutureTimeout
from html.parser import HTMLParser
from urllib.parse import quote, unquote, urlsplit, urlunsplit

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


def _read_response(tls, deadline: float) -> bytes:
    with http.client.HTTPResponse(_Wire(tls, deadline), method='GET') as response:
        response.begin()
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

    def handle_starttag(self, tag, attrs):
        attr = {k: v or '' for k, v in attrs}
        if tag == 'title':
            self.in_title = True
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


def _parse(body: bytes) -> tuple[str, bool]:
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
    blocked = doc.challenge or bool(_GATE.search(title[:256]) or _GATE.search(visible[:512]))
    return visible, blocked


def extract_text(body: bytes) -> str:
    """Return whitespace-normalized visible text without executing page content."""
    return _parse(body)[0]


def fetch_public(url: str) -> bytes:
    """Fetch one public source; return its original bytes or raise ValueError/OSError."""
    parts = urlsplit(validate_url(url))
    host = parts.hostname
    deadline = time.monotonic() + _TIMEOUT
    ip = _resolve(host, deadline)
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
        raw.connect((str(ip), 443))
        raw.settimeout(_remaining(deadline))
        with context.wrap_socket(raw, server_hostname=host) as tls:
            tls.settimeout(_remaining(deadline))
            tls.sendall(request)
            try:
                body = _read_response(tls, deadline)
            except http.client.HTTPException as exc:
                raise ValueError("malformed public source response") from exc
    text, blocked = _parse(body)
    if not text or blocked:
        raise ValueError("empty, login or verification page")
    _remaining(deadline)
    return body
