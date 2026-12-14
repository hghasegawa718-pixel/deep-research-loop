"""Ensure a detached, loopback-only, read-only research workbench.

    python research_workbench.py ensure --db runtime.db --manuscript-dir manuscript
    python research_workbench.py status --db runtime.db
    python research_workbench.py stop --db runtime.db

JSON stdout contains only verified reader links and public run/question bindings.
The host must open returned links with its authorized browser/CUA interface and
include the link in each research response. This program never opens a browser.
The private lifecycle record is not a web resource; never attach it to a reply.
"""
import sys as _sys
from pathlib import Path as _Path
_ROOT = _Path(__file__).resolve().parent
while _ROOT.name != "scripts" and _ROOT.parent != _ROOT:
    _ROOT = _ROOT.parent
_SKILL_ROOT = _ROOT.parent
for _p in [_ROOT] + [q for q in _ROOT.rglob("*") if q.is_dir()]:
    _s = str(_p)
    if _s not in _sys.path:
        _sys.path.insert(0, _s)
import _paths


import argparse
from contextlib import closing, contextmanager
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

import research_dashboard as dashboard


SCHEMA = 'research-workbench-v1'
HEALTH = '/_workbench/health'
STOP = '/_workbench/stop'
MAX_RECORD_BYTES = 128 * 1024
OPENER = build_opener(ProxyHandler({}))  # Never send local lifecycle credentials through a proxy.


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_json(path):
    with Path(path).open('rb') as handle:
        raw = handle.read(MAX_RECORD_BYTES + 1)
    if len(raw) > MAX_RECORD_BYTES:
        raise ValueError('Lifecycle record exceeds size limit')
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError('Expected JSON object')
    return value


def atomic_json(path, value):
    path = Path(path)
    temp = path.with_name(path.name + '.' + secrets.token_hex(8) + '.tmp')
    try:
        with temp.open('x', encoding='utf-8') as handle:
            if os.name != 'nt':
                os.chmod(temp, 0o600)
            json.dump(value, handle, ensure_ascii=False)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def read_binding(db_path):
    """Read an existing runtime without initialization, migration, or consent changes."""
    path = Path(db_path).resolve(strict=True)
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=3)) as db:
        db.execute('PRAGMA query_only=ON')
        row = db.execute('SELECT value FROM state WHERE id=1').fetchone()
    state = json.loads(row[0]) if row else {}
    if (state.get('schema') != 2 or not isinstance(state.get('run_id'), str)
            or not 0 < len(state['run_id']) <= 160 or not isinstance(state.get('question'), str)
            or not state['question'].strip()):
        raise ValueError('Need an initialized schema-2 runtime with a run ID and question')
    return {'run_id': state['run_id'], 'question_sha256': digest(state['question'].encode('utf-8'))}


def configuration(db_path, manuscript_dir=None, display_notes=None, title=None):
    db_path = str(Path(db_path).resolve(strict=True))
    config = {'db': db_path,
              'manuscript_dir': str(Path(manuscript_dir).resolve()) if manuscript_dir else None,
              'display_notes': str(Path(display_notes).resolve(strict=True)) if display_notes else None,
              'title': title,
              'binding': read_binding(db_path),
              'code_sha256': {str(p.name): digest(p.read_bytes()) for p in (
                  Path(__file__).resolve(), Path(dashboard.__file__).resolve(),
                  _SKILL_ROOT / 'assets' / 'research-dashboard.html')}}
    config['config_sha256'] = digest(json.dumps(config, sort_keys=True, ensure_ascii=False).encode('utf-8'))
    return config


def state_directory(db_path=None, state_dir=None):
    if state_dir:
        return Path(state_dir).resolve()
    if not db_path:
        raise ValueError('Need --db or --state-dir')
    path = Path(db_path).resolve()
    return path.parent / (path.stem + '-workbench')


@contextmanager
def lifecycle_lock(root, timeout=12):
    root.mkdir(parents=True, exist_ok=True)
    if os.name != 'nt':
        os.chmod(root, 0o700)
    with (root / 'workbench.lock').open('a+b') as handle:
        handle.seek(0, 2)
        if handle.tell() == 0:
            handle.write(b'\0')
            handle.flush()
        deadline = time.monotonic() + timeout
        while True:
            try:
                handle.seek(0)
                if os.name == 'nt':
                    import msvcrt
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise TimeoutError('Another lifecycle operation is still running')
                time.sleep(0.05)
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == 'nt':
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle, fcntl.LOCK_UN)


def record_or_none(root):
    try:
        record = read_json(root / 'workbench.json')
        return record if record.get('schema') == SCHEMA else None
    except (OSError, ValueError, UnicodeError):
        return None


def local_request(record, endpoint, method='GET', timeout=1):
    """Use only a numeric loopback port from a validated private lifecycle record."""
    port, token = record.get('port'), record.get('control_token')
    if (type(port) is not int or not 0 < port < 65536 or not isinstance(token, str)
            or not 32 <= len(token) <= 160):
        raise ValueError('Invalid lifecycle endpoint')
    request = Request(f'http://127.0.0.1:{port}{endpoint}', method=method,
                      headers={'X-Research-Workbench': token}, data=b'' if method == 'POST' else None)
    try:
        response = OPENER.open(request, timeout=timeout)
    except HTTPError as error:
        response = error
    with response:
        raw = response.read(MAX_RECORD_BYTES + 1)
        if len(raw) > MAX_RECORD_BYTES:
            raise ValueError('Oversized lifecycle response')
        return response.status, json.loads(raw)


def probe(record, config=None, reader=False):
    if not record:
        return None
    try:
        code, health = local_request(record, HEALTH)
        if (code not in (200, 409) or health.get('schema') != SCHEMA
                or type(record.get('pid')) is not int or record['pid'] <= 0
                or health.get('pid') != record['pid']
                or health.get('instance_id') != record.get('instance_id')
                or health.get('config_sha256') != record.get('config_sha256')
                or health.get('binding') != record.get('binding')
                or health.get('read_only') is not True):
            return None
        if config and (health['binding'] != config['binding']
                       or health['config_sha256'] != config['config_sha256']):
            return None
        if code != 200 or health.get('binding_status') != 'current':
            return None if config else health
        if reader:
            url = f'http://127.0.0.1:{record["port"]}'
            with OPENER.open(url + '/snapshot', timeout=2) as response:
                data = json.loads(response.read(8 * 1024 * 1024 + 1))
                if (response.status != 200 or data.get('schema') != 'research-dashboard-v1'
                        or data.get('workbench', {}).get('binding') != record['binding']
                        or data.get('workbench', {}).get('instance_id') != record['instance_id']
                        or data.get('controls', {}).get('enabled')):
                    return None
            with OPENER.open(url + '/', timeout=2) as response:
                if response.status != 200 or b'<!doctype html>' not in response.read(256).lower():
                    return None
        return health
    except (OSError, ValueError, TypeError, KeyError, URLError):
        return None


def stop_record(record, timeout=5):
    """Never signal a stored PID: only an authenticated, identity-checked worker can stop itself."""
    if not probe(record):
        return False
    try:
        code, result = local_request(record, STOP, 'POST')
        if code != 200 or result.get('instance_id') != record['instance_id']:
            return False
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if not probe(record):
                return True
            time.sleep(0.05)
    except (OSError, ValueError, URLError):
        return False
    return False


def snapshot(config, instance_id=None):
    if read_binding(config['db']) != config['binding']:
        raise ValueError('Runtime binding changed')
    data = dashboard.project(config['db'], config['display_notes'], config['manuscript_dir'])
    if read_binding(config['db']) != config['binding']:
        raise ValueError('Runtime binding changed')
    data['title'] = dashboard.text(config['title'])
    data['workbench'] = {'binding': config['binding'], 'read_only': True}
    if instance_id:
        data['workbench']['instance_id'] = instance_id
    return data


def export_static(root, config):
    data = snapshot(config)
    raw = dashboard.render(data).encode('utf-8')
    target = root / 'workbench.html'
    temp = root / ('workbench.' + secrets.token_hex(8) + '.tmp')
    try:
        temp.write_bytes(raw)
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)
    info = {'binding': config['binding'], 'sha256': digest(raw), 'revision': data['revision'],
            'generated_at': data['generated_at']}
    atomic_json(root / 'static.json', info)
    return info


def public_static(root, config=None):
    try:
        info = read_json(root / 'static.json')
        path = root / 'workbench.html'
        if (config and info.get('binding') != config['binding']) or digest(path.read_bytes()) != info['sha256']:
            return {}
        return {'static_path': str(path), 'static_url': path.as_uri(),
                'static_binding': info['binding'], 'static_revision': info['revision'],
                'static_generated_at': info['generated_at']}
    except (OSError, ValueError, KeyError):
        return {}


def public_result(root, config, record, state, health=None):
    result = {'schema': SCHEMA, 'status': state, 'binding': config['binding'],
              'read_only': True, 'browser_opened': False,
              'host_action': 'Open live_url (or static_path fallback) with the authorized browser/CUA; include a reader link in every research reply.',
              **public_static(root, config)}
    if health:
        result.update(live_url=f'http://127.0.0.1:{record["port"]}/', pid=record['pid'],
                      instance_id=record['instance_id'], health_checked_at=time.time(),
                      port_binding='sticky_state_file',
                      preferred_port=record.get('preferred_port', record['port']))
    return result


def start_worker(root, config, preferred_port=None):
    record = {'schema': SCHEMA, **config, 'instance_id': secrets.token_hex(24),
              'control_token': secrets.token_urlsafe(48), 'created_at': time.time(),
              'preferred_port': (preferred_port if type(preferred_port) is int
                                 and 0 < preferred_port < 65536 else 0)}
    path = root / 'workbench.json'
    atomic_json(path, record)
    kwargs = {'stdin': subprocess.DEVNULL, 'stdout': subprocess.DEVNULL, 'stderr': subprocess.DEVNULL,
              'close_fds': True, 'cwd': str(Path(__file__).resolve().parent)}
    if os.name == 'nt':
        kwargs['creationflags'] = (subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
                                   | subprocess.CREATE_NO_WINDOW)
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = subprocess.SW_HIDE
        kwargs['startupinfo'] = startup
    else:
        kwargs['start_new_session'] = True
    process = subprocess.Popen([sys.executable, '-B', str(Path(__file__).resolve()), '_worker',
                                '--record', str(path), '--instance', record['instance_id']], **kwargs)
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        current = record_or_none(root)
        if current and current.get('instance_id') == record['instance_id']:
            if probe(current, config, reader=True):
                return current
            if current.get('startup_error'):
                break
        if process.poll() is not None:
            break
        time.sleep(0.08)
    # A late but identified worker is asked to stop; never kill an unverified PID.
    current = record_or_none(root)
    if current and current.get('instance_id') == record['instance_id']:
        stop_record(current)
    raise RuntimeError('Live worker did not pass run-bound health and reader checks')


def ensure(db_path, state_dir=None, manuscript_dir=None, display_notes=None, title=None):
    config = configuration(db_path, manuscript_dir, display_notes, title)
    root = state_directory(db_path, state_dir)
    with lifecycle_lock(root):
        export_static(root, config)
        record = record_or_none(root)
        health = probe(record, config, reader=True)
        if health:
            return public_result(root, config, record, 'reused', health)
        if probe(record) and not stop_record(record):
            result = public_result(root, config, None, 'static_only')
            result['reason'] = 'Previous identified worker could not be stopped; live link withheld.'
            return result
        try:
            record = start_worker(root, config, record.get('port') if record else None)
            # Check after startup too: a DB replacement must not produce a stale live link.
            health = probe(record, config, reader=True)
            if not health:
                stop_record(record)
                raise RuntimeError('Reader became unavailable')
            return public_result(root, config, record, 'started', health)
        except (OSError, ValueError, RuntimeError):
            result = public_result(root, config, None, 'static_only')
            result['reason'] = 'Live worker unavailable; static snapshot is the verified fallback.'
            return result


def status(db_path, state_dir=None, manuscript_dir=None, display_notes=None, title=None):
    root = state_directory(db_path, state_dir)
    record = record_or_none(root)
    if record and record.get('db') == str(Path(db_path).resolve()):
        # A plain status call inspects the current viewer, including its configured article.
        manuscript_dir = manuscript_dir if manuscript_dir is not None else record.get('manuscript_dir')
        display_notes = display_notes if display_notes is not None else record.get('display_notes')
        title = title if title is not None else record.get('title')
    config = configuration(db_path, manuscript_dir, display_notes, title)
    health = probe(record, config, reader=True)
    return public_result(root, config, record, 'running' if health else 'not_running', health)


def stop(db_path=None, state_dir=None):
    root = state_directory(db_path, state_dir)
    if not root.exists():
        return {'schema': SCHEMA, 'status': 'not_running', 'browser_opened': False}
    with lifecycle_lock(root):
        record = record_or_none(root)
        health = probe(record)
        if not health:
            return {'schema': SCHEMA, 'status': 'not_running', 'browser_opened': False}
        stopped = stop_record(record)
        return {'schema': SCHEMA, 'status': 'stopped' if stopped else 'stop_failed',
                'pid': record['pid'], 'instance_id': record['instance_id'],
                'binding': record['binding'], 'browser_opened': False}


def worker(record_path, instance_id):
    record = read_json(record_path)
    if record.get('schema') != SCHEMA or record.get('instance_id') != instance_id:
        raise ValueError('Wrong worker instance')
    config = {key: record[key] for key in ('db', 'manuscript_dir', 'display_notes', 'title',
                                          'binding', 'config_sha256', 'code_sha256')}
    if read_binding(config['db']) != config['binding']:
        raise ValueError('Runtime binding changed before startup')
    server = dashboard.make_server(config['db'], port=record.get('preferred_port', 0),
                                   manuscript_dir=config['manuscript_dir'],
                                   display_notes_path=config['display_notes'], title=config['title'])
    original = server.RequestHandlerClass

    class Handler(original):
        def authenticated(self):
            supplied = self.headers.get_all('X-Research-Workbench', [])
            return (self.origin_ok() and len(supplied) == 1
                    and hmac.compare_digest(supplied[0], record['control_token']))

        def snapshot(self):
            return snapshot(config, instance_id)

        def do_GET(self):
            if self.path != HEALTH:
                return super().do_GET()
            if not self.authenticated():
                self.send_error(403)
                return
            try:
                current = read_binding(config['db']) == config['binding']
            except (OSError, ValueError, sqlite3.Error):
                current = False
            data = {'schema': SCHEMA, 'pid': os.getpid(), 'instance_id': instance_id,
                    'config_sha256': config['config_sha256'], 'binding': config['binding'],
                    'read_only': True, 'binding_status': 'current' if current else 'stale'}
            self.response(200 if current else 409, json.dumps(data).encode('utf-8'))

        def do_POST(self):
            if self.path != STOP:
                return super().do_POST()
            if not self.authenticated() or self.headers.get('Transfer-Encoding') or self.headers.get('Content-Length') != '0':
                self.send_error(403)
                return
            self.response(200, json.dumps({'instance_id': instance_id, 'status': 'stopping'}).encode('utf-8'))
            threading.Thread(target=server.shutdown, daemon=True).start()

    server.RequestHandlerClass = Handler
    record.update(pid=os.getpid(), port=server.server_port, ready_at=time.time())
    atomic_json(record_path, record)
    try:
        server.serve_forever(poll_interval=0.1)
    finally:
        server.server_close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('ensure', 'status'):
        sub = commands.add_parser(name)
        sub.add_argument('--db', required=True)
        sub.add_argument('--state-dir')
        sub.add_argument('--manuscript-dir')
        sub.add_argument('--display-notes')
        sub.add_argument('--title')
    sub = commands.add_parser('stop')
    sub.add_argument('--db')
    sub.add_argument('--state-dir')
    internal = commands.add_parser('_worker', help=argparse.SUPPRESS)
    internal.add_argument('--record', required=True)
    internal.add_argument('--instance', required=True)
    args = parser.parse_args()
    if args.command == '_worker':
        try:
            worker(args.record, args.instance)
        except Exception:
            # Avoid logging DB paths, payloads, or the private control credential.
            try:
                record = read_json(args.record)
                if record.get('instance_id') == args.instance:
                    record['startup_error'] = 'Worker initialization failed'
                    atomic_json(args.record, record)
            except Exception:
                pass
            return 1
        return 0
    try:
        kwargs = {key: value for key, value in vars(args).items() if key != 'command'}
        result = {'ensure': ensure, 'status': status, 'stop': stop}[args.command](
            **{('db_path' if key == 'db' else key): value for key, value in kwargs.items()})
        print(json.dumps(result, ensure_ascii=False))
        return 1 if result['status'] == 'stop_failed' else 0
    except (OSError, ValueError, TypeError, sqlite3.Error, TimeoutError):
        print(json.dumps({'schema': SCHEMA, 'status': 'unavailable', 'browser_opened': False,
                          'reason': 'Runtime or private lifecycle state is unavailable; no live URL was verified.',
                          'hint': 'Initialize runtime first: python scripts/drl.py start --dir <task_dir> --question "..."'}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
