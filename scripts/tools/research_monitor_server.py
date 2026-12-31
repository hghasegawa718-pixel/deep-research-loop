"""Ephemeral loopback monitor. No mutating routes, remote resources, or shared case list."""
import hashlib
import hmac
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit

import research_rounds as rounds

PAGE = Path(__file__).resolve().parents[2] / 'assets/controlled-dashboard.html'


def _file(tid):
    return rounds.store(tid).with_suffix('.monitor')


def _info(tid):
    try:
        packet = json.loads(_file(tid).read_bytes())
        signature = packet.pop('signature')
        if (packet['task_id'] != tid or packet['root'] != str(PAGE) or not
                hmac.compare_digest(signature, rounds.gateway._lease_sign(rounds.encode(packet)))):
            return None
        link = urlsplit(packet['live_url'])
        if link.hostname != '127.0.0.1' or link.scheme != 'http' or not link.port:
            return None
        # Don't send the private path until the listener has proved it knows it.
        nonce = secrets.token_hex(16)
        conn = http.client.HTTPConnection('127.0.0.1', link.port, timeout=1)
        try:
            conn.request('GET', '/ping/' + nonce)
            expected = hmac.new(link.path.encode(), nonce.encode(), hashlib.sha256).hexdigest().encode()
            if hmac.compare_digest(conn.getresponse().read(65), expected):
                return {'live_url': packet['live_url']}
        finally:
            conn.close()
    except (OSError, ValueError, TypeError, KeyError, http.client.HTTPException):
        pass
    return None


def ensure(tid):
    setting = os.environ.get('DRL_DASHBOARD', 'auto').lower()
    if setting in ('off','0','false') or (setting == 'auto' and 'PYTEST_CURRENT_TEST' in os.environ):
        return {'disabled': True}
    if os.environ.get('DRL_WORKBENCH_ROLE', 'main') != 'main' or not PAGE.is_file():
        return {'error': 'MONITOR_UNAVAILABLE'}
    try:
        if not (rounds.gateway._policy_allow('workbench_status')[0] and
                rounds.gateway._policy_allow('workbench_monitor')[0]):
            return {'error': 'MONITOR_POLICY_DENIED'}
        info = _info(tid)
        if info:
            return info
        kwargs = {'start_new_session': True} if os.name != 'nt' else {
            'creationflags': subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP}
        proc = subprocess.Popen([sys.executable, '-B', str(Path(__file__).resolve()), tid],
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                close_fds=True, **kwargs)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and proc.poll() is None:
            if _file(tid).exists():
                info = _info(tid)
                if info:
                    return info
            time.sleep(.06)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return {'error': 'MONITOR_START_FAILED'}


class Reader(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def setup(self):
        self.request.settimeout(4)
        super().setup()

    def answer(self, body=b'', mime='text/plain', code=200):
        self.send_response(code)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'unsafe-inline'; "
                         "style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        srv = self.server
        if (self.headers.get_all('Host') != [srv.authority] or self.headers.get('Origin', srv.origin) != srv.origin
                or self.headers.get('Sec-Fetch-Site','none') not in ('none','same-origin') and
                self.path != srv.prefix):
            return self.answer(code=403)
        ping = re.fullmatch('/ping/([a-f0-9]{32})', self.path)
        if ping:
            return self.answer(hmac.new(srv.prefix.encode(), ping[1].encode(), hashlib.sha256).hexdigest().encode())
        if not self.path.startswith(srv.prefix):
            return self.answer(code=404)
        route = self.path[len(srv.prefix):]
        try:
            if not route:
                payload, mime = PAGE.read_bytes(), 'text/html'
            elif route == 'state':
                payload, mime = rounds.encode(srv.wb.monitor_state(srv.tid)), 'application/json'
            elif match := re.fullmatch(r'source/(S[0-9]{3,12})(?:\?offset=([0-9]{1,7}))?', route):
                data = srv.wb.monitor_source(srv.tid, match[1], int(match[2] or 0))
                payload, mime = rounds.encode(data), 'application/json'
            else:
                return self.answer(code=404)
        except Exception:
            return self.answer(b'{"error":"SNAPSHOT_UNAVAILABLE"}', 'application/json', 503)
        srv.last_read = time.monotonic()
        self.answer(payload, mime)


def listen(tid, wb):
    if wb.ROLE != 'main' or wb._resolve(tid)[1]:
        raise ValueError('MONITOR_UNAVAILABLE')
    with HTTPServer(('127.0.0.1', 0), Reader) as srv:
        srv.wb, srv.tid = wb, tid
        srv.authority = '127.0.0.1:' + str(srv.server_port)
        srv.origin = 'http://' + srv.authority
        srv.prefix = '/' + secrets.token_urlsafe(32) + '/'
        srv.timeout, srv.last_read = 1, time.monotonic()
        info = dict(task_id=tid, live_url=srv.origin + srv.prefix, root=str(PAGE))
        info['signature'] = rounds.gateway._lease_sign(rounds.encode(info))
        rounds.atomic(_file(tid), info)
        # A forgotten tab cannot pin a deleted case. No action on the case itself.
        while time.monotonic()-srv.last_read < 1800 and rounds.store(tid).is_file():
            srv.handle_request()


if __name__ == '__main__':
    import research_drl_workbench as wb
    listen(sys.argv[1], wb)
