"""Research progress/article projection, static export or loopback live viewer.

Never executes queued actions or exposes raw results, tokens, headers or arbitrary files.
Only persisted operational summaries are shown; they are not certified evidence.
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
from collections import Counter
from contextlib import closing
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import threading
import time
from urllib.parse import urlsplit, urlunsplit


def text(value):
    value = str(value or '')
    value = re.sub(r'(?i)\bBearer\s+\S+', '[redacted credential]', value)
    value = re.sub(r'(?i)\b(token|api[_-]?key|password|authorization|cookie|otp)\s*[:=]\s*[^\s,;]+', r'\1=[redacted]', value)
    value = re.sub(r'[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}', '[redacted email]', value)
    return value


def locator(value):
    value = str(value or '')
    if value.startswith(('https://', 'http://')):
        p = urlsplit(value)
        if not p.hostname:
            return '[invalid URL]'
        return urlunsplit((p.scheme, p.hostname, p.path, '', ''))
    # Provider reference IDs are useful; local paths and unknown objects are not exported.
    return value if re.fullmatch(r'[\w-]{1,100}', value) else '[local or non-URL locator omitted]'


def operations(payload):
    out = []
    for kind, keys in [('search_query', ('q',)), ('open', ('ref_id', 'lineno')),
                       ('find', ('ref_id', 'pattern')), ('click', ('ref_id', 'id')),
                       ('screenshot', ('ref_id', 'pageno'))]:
        rows = payload.get(kind, [])
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict):
                continue
            out.append({'type': kind, **{k: locator(row[k]) if k == 'ref_id' else text(row[k])
                                        for k in keys if k in row}})
    for k in ('needle', 'start', 'chars'):
        if k in payload:
            out.append({'type': 'local_read', k: text(payload[k])})
    return out


def receipt_health(receipt, db_path):
    if not receipt:
        return 'absent'
    try:
        root = db_path.parent / (db_path.stem + '-artifacts')
        p = Path(receipt['path']).resolve(strict=True)
        if not p.is_relative_to(root.resolve()) or not p.is_file():
            return 'outside-artifact-root'
        if p.stat().st_size != receipt['bytes'] or p.stat().st_size > 8 * 1024 * 1024:
            return 'size-mismatch'
        sha = hashlib.sha256()
        with p.open('rb') as f:
            for chunk in iter(lambda: f.read(65536), b''):
                sha.update(chunk)
        return 'verified-bytes' if sha.hexdigest() == receipt['sha256'] else 'hash-mismatch'
    except (OSError, KeyError, ValueError):
        return 'unavailable'


def display_notes(path):
    if path is None:
        return {}, ''
    p = Path(path)
    if p.stat().st_size > 1024 * 1024:
        raise ValueError('Display notes exceed size limit')
    raw = p.read_bytes()
    doc = json.loads(raw)
    if doc.get('schema') != 1 or not isinstance(doc.get('actions'), dict):
        raise ValueError('Unsupported display notes schema')
    for key, value in doc['actions'].items():
        if not isinstance(value, dict) or not ({'text', 'points'} & value.keys()):
            raise ValueError('Invalid display note')
        if 'text' in value and (not isinstance(value['text'], str) or not 0 < len(value['text']) <= 8000):
            raise ValueError('Invalid display note text')
        if 'points' in value and (not isinstance(value['points'], list) or not 1 <= len(value['points']) <= 12
                or any(not isinstance(p, str) or not p.strip() for p in value['points'])
                or sum(len(p) for p in value['points']) > 8000):
            raise ValueError('Invalid display note points')
    return doc['actions'], hashlib.sha256(raw).hexdigest()


def description_points(value):
    """Render declared lines/points; never infer divisions from sentence punctuation."""
    declared = value if isinstance(value, list) else str(value or '').replace('\r\n', '\n').replace('\r', '\n').split('\n')
    return [re.sub(r'^\s*(?:[-+*•]\s+|\d+[.)]\s+)', '', text(p)).strip()
            for p in declared if isinstance(p, str) and p.strip()]


def community_view(state, bindings=False):
    # The ordinary viewer never initializes/migrates a runtime or invents consent.
    if not state.get('community'):
        return {'status': 'unavailable', 'selected_platforms': [], 'platforms': [], 'access': {}}
    import research_community as community
    community.ensure_state(state)
    view = community.view(state)
    result = {key: view[key] for key in ('schema', 'run_id', 'question_sha256', 'prompt_id', 'status',
              'offered_platforms', 'selected_platforms', 'created_at', 'answered_at', 'answer_source',
              'ordinary_research_allowed', 'scope', 'prompt', 'platforms',
              'groups', 'group_choices', 'legacy_scope')}
    for key in ('scope_version', 'selection_mode', 'group_choice'):
        if key in view:
            result[key] = view[key]
    if state.get('community', {}).get('coverage'):
        result['coverage'] = state['community']['coverage']
    result['access'] = {key: {field: value.get(field) for field in ('status', 'observed_at', 'user_handoff_required', 'authentication_verified')}
                        for key, value in view['access'].items()}
    if not bindings:
        for key in ('run_id', 'question_sha256', 'prompt_id'):
            result.pop(key, None)
    return result


def bounded_read(path, limit):
    with path.open('rb') as handle:
        raw = handle.read(limit + 1)
    if len(raw) > limit:
        raise ValueError('Registered file exceeds size limit')
    return raw


def article_view(state, manuscript_dir=None):
    """Read only result.json and its one hash/size-bound, confined Markdown file."""
    if manuscript_dir is None:
        return {'available': False, 'state': 'not_configured'}
    try:
        root = Path(manuscript_dir).resolve(strict=True)
        if not root.is_dir():
            raise ValueError('Manuscript root must be a directory')
        manifest_path = (root / 'result.json').resolve(strict=True)
        if not manifest_path.is_relative_to(root):
            raise ValueError('Manifest outside manuscript directory')
        manifest_raw = bounded_read(manifest_path, 128 * 1024)
        doc = json.loads(manifest_raw)
        if not isinstance(doc, dict) or doc.get('schema') != 'research-manuscript-result-v1' or doc.get('status') not in ('assembled_full', 'assembled_partial'):
            raise ValueError('No registered assembled manuscript')
        if doc.get('question_sha256') != hashlib.sha256(state['question'].encode('utf-8')).hexdigest():
            return {'available': False, 'state': 'stale_question', 'message': '文稿与当前研究问题不匹配，需重新组装。'}
        rel = doc.get('artifact_relative_path')
        if not isinstance(rel, str) or not rel or Path(rel).is_absolute():
            raise ValueError('Need a registered relative manuscript path')
        target = (root / rel).resolve(strict=True)
        if not target.is_relative_to(root) or not target.is_file() or target.suffix.lower() != '.md':
            raise ValueError('Registered Markdown outside manuscript directory')
        if doc.get('artifact_path') and Path(doc['artifact_path']).resolve(strict=True) != target:
            raise ValueError('Conflicting registered manuscript paths')
        expected_bytes = doc.get('artifact_bytes')
        expected_hash = doc.get('sha256')
        if type(expected_bytes) is not int or not 0 < expected_bytes <= 2 * 1024 * 1024 or not isinstance(expected_hash, str) or not re.fullmatch('[a-f0-9]{64}', expected_hash):
            raise ValueError('Need bounded manuscript bytes and SHA256')
        raw = bounded_read(target, 2 * 1024 * 1024)
        if len(raw) != expected_bytes or hashlib.sha256(raw).hexdigest() != expected_hash:
            return {'available': False, 'state': 'stale_artifact', 'message': '文稿字节或 SHA256 已变化，当前版本待重新登记。'}
        stale = False
        if doc.get('plan_content_sha256'):
            plan_path = (root / 'plan.json').resolve(strict=True)
            if not plan_path.is_relative_to(root):
                raise ValueError('Plan outside manuscript directory')
            plan = json.loads(bounded_read(plan_path, 512 * 1024))
            from research_manuscript import plan_content_sha256
            stale = plan_content_sha256(plan) != doc['plan_content_sha256']
        proofreading = {'state': 'not_recorded'}
        proof_path = (root / 'proofreading' / f"v{int(doc.get('version', 0)):04d}.json").resolve()
        if proof_path.is_relative_to(root) and proof_path.is_file():
            proof = json.loads(bounded_read(proof_path, 256 * 1024))
            proofreading = {'state': ('recorded' if proof.get('manuscript_sha256') == expected_hash
                                      else 'stale'),
                            'reviewer_type': text(proof.get('reviewer_type')),
                            'reviewer': text(proof.get('reviewer')),
                            'sha256': hashlib.sha256(proof_path.read_bytes()).hexdigest()}
        return {'available': True, 'state': doc['status'], 'stale': stale, 'title': text(doc.get('title')),
                'markdown': raw.decode('utf-8-sig'), 'sha256': expected_hash, 'bytes': len(raw),
                'manifest_sha256': hashlib.sha256(manifest_raw).hexdigest(),
                'ledger_sha256': text(doc.get('ledger_sha256')), 'plan_sha256': text(doc.get('plan_sha256')),
                'question_sha256': doc['question_sha256'], 'quality_status': text(doc.get('quality_status')),
                'partial_reason': text(doc.get('partial_reason')), 'length': doc.get('length', {}),
                'counts': doc.get('counts', {}), 'proofreading': proofreading,
                'source_status': '字节与当前问题绑定已核对；语义质量以单独审查为准'}
    except FileNotFoundError:
        return {'available': False, 'state': 'not_assembled', 'message': '尚无已登记的组装文稿。'}
    except (OSError, ValueError, TypeError, UnicodeError, KeyError):
        return {'available': False, 'state': 'unavailable', 'message': '已登记文稿不可读取或绑定无效，需核对本地结果清单。'}


def project(db_path, display_notes_path=None, manuscript_dir=None, community_bindings=False):
    db_path = Path(db_path).resolve(strict=True)
    # A separate read-only connection: do not call Runtime.status (which can migrate state).
    with closing(sqlite3.connect(db_path.as_uri() + '?mode=ro', uri=True, timeout=3)) as db:
        db.execute('PRAGMA query_only=ON')
        raw = db.execute('SELECT value FROM state WHERE id=1').fetchone()[0]
    s = json.loads(raw)
    if s.get('schema') != 2:
        raise ValueError('Unsupported runtime schema')
    edits, presentation_sha256 = display_notes(display_notes_path)
    events = s.get('events', [])
    notes = list(s.get('notes', {}).values())
    action_rows = []
    prior = {}
    prior_search = {}
    encoding_issues = 0
    for a in sorted(s['actions'].values(), key=lambda a: a['order']):
        r = a.get('receipt') or {}
        summary = text(r.get('summary'))
        encoding_issues += summary.count('\ufffd')
        gap = a['gap']
        row = {k: text(a.get(k)) for k in ('id', 'gap', 'kind', 'capability', 'strategy', 'phase', 'status')}
        row.update(order=a['order'], operations=operations(a.get('payload', {})),
                   previous_same_gap=prior.get(gap), depends_on=a.get('depends_on', []),
                   started_at=a.get('started_at'),
                   interruption_reason=next((text(e.get('reason')) for e in reversed(events)
                                             if e.get('action') == a['id'] and e.get('kind') == 'interrupted'), ''),
                   outcome=r.get('outcome'), summary=summary,
                   artifact={'sha256': r.get('sha256'), 'bytes': r.get('bytes'),
                             'health': receipt_health(r, db_path)},
                   notes=[{k: text(n.get(k)) for k in ('id', 'relation', 'text', 'family')}
                          for n in notes if n.get('action') == a['id']])
        edit = edits.get(a['id'])
        row['display_summary'] = summary
        row['display_points'] = description_points(summary)
        row['display_edit_status'] = 'original'
        if edit:
            matches = (a['status'] in ('completed', 'failed') and
                       row['artifact']['health'] == 'verified-bytes' and
                       edit.get('receipt_sha256') == r.get('sha256') and
                       edit.get('source_summary_sha256') == hashlib.sha256(str(r.get('summary', '')).encode('utf-8')).hexdigest())
            row['display_edit_status'] = 'matched' if matches else 'stale'
            if matches:
                value = edit['points'] if 'points' in edit else edit['text']
                row['display_points'] = description_points(value)
                row['display_summary'] = '\n'.join(row['display_points'])
        queries = [op['q'] for op in row['operations'] if op['type'] == 'search_query' and 'q' in op]
        if queries:
            terms = set(re.findall(r'[\w.-]+', ' '.join(queries).lower()))
            old = prior_search.get(gap)
            row['query_change'] = {'previous_search_action': old[0] if old else None,
                                   'added_terms': sorted(terms - old[1]) if old else [],
                                   'removed_terms': sorted(old[1] - terms) if old else []}
            prior_search[gap] = (a['id'], terms)
        action_rows.append(row)
        prior[gap] = a['id']
    relevant = [e.get('at', 0) for e in events if isinstance(e.get('at'), (int, float))]
    delivery = s.get('delivery')
    delivery_view = {'record_present': bool(delivery)}
    if delivery:
        delivery_view.update({
            'reviewer_type': delivery.get('reviewer_type', 'legacy_unspecified'),
            'reviewer': text(delivery.get('reviewer')),
            'review_is': text(delivery.get('review_is')),
            'known_limitations': [text(item) for item in delivery.get('known_limitations', [])],
            'evidence_sha256': delivery.get('evidence_sha256'),
            'manuscript_sha256': delivery.get('sha256'),
        })
    writing = s.get('writing') or {}
    resume_hint = None
    pending_actions = [a for a in action_rows if a['status'] in ('running', 'uncertain')]
    if pending_actions:
        resume_hint = ('Previous turn stopped after dispatch: ' +
                       ', '.join(a['id'] for a in pending_actions) +
                       '. Reconcile the original result or mark the original action uncertain.')
    return {'schema': 'research-dashboard-v1', 'revision': s['revision'],
            'presentation_sha256': presentation_sha256,
            'generated_at': time.time(), 'last_record_at': max(relevant, default=0),
            'question': text(s['question']), 'runtime_budget': s['budget'],
            'writer': {'provider': writing.get('provider'),
                       'preflight': writing.get('preflight'),
                       'fallback': writing.get('fallback')},
            'status_counts': dict(Counter(a['status'] for a in action_rows)),
            'actions': action_rows,
            'gaps': [{k: bool(g.get(k)) if k in ('critical', 'review_required') else text(g.get(k))
                      for k in ('id', 'text', 'status', 'reason', 'critical', 'review_required',
                                'evidence_strength', 'community_coverage')}
                     for g in s['gaps'].values()],
            'context': {'compressed_gap_count': len(s.get('memories', {})),
                        'pending_action_ids': [a['id'] for a in pending_actions],
                        'pending_target_keys': [a.get('target_key') for a in pending_actions],
                        'quarantined_action_ids': [a['id'] for a in action_rows if a['status'] == 'quarantined'],
                        'stall_override_count': sum(len(g.get('stall_overrides', {}))
                                                    for g in s['gaps'].values()),
                        'resume_hint': resume_hint},
            'delivery': delivery_view,
            'article': article_view(s, manuscript_dir),
            'community': community_view(s, community_bindings),
            'encoding_replacement_count': encoding_issues,
            'boundary': '这里展示已保存的操作、工具观察与证据短注。步骤按记录顺序排列，主张支持情况见证据审查；执行状态以实际回执为准。页面定时读取本地记录。'}


def render(data, live=False):
    template = (_SKILL_ROOT / 'assets' / 'research-dashboard.html').read_text(encoding='utf-8')
    # Never embed raw markup; escape script termination and all HTML significant characters.
    encoded = json.dumps(data, ensure_ascii=False).replace('&', '\\u0026').replace('<', '\\u003c').replace('>', '\\u003e')
    return template.replace('__DATA__', encoded).replace('__LIVE__', 'true' if live else 'false')


def export(db_path, output, title=None, display_notes_path=None, manuscript_dir=None):
    data = project(db_path, display_notes_path, manuscript_dir)
    data['title'] = text(title)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_name(output.name + '.tmp')
    temp.write_text(render(data), encoding='utf-8')
    os.replace(temp, output)
    return {'output': str(output.resolve()), 'revision': data['revision'], 'actions': len(data['actions'])}


def make_server(db_path, port=0, title=None, display_notes_path=None, manuscript_dir=None, community_controls=False):
    # No writable Runtime connection is created unless controls were explicitly enabled.
    runtime = None
    if community_controls:
        from research_runtime import Runtime
        runtime = Runtime(db_path)
        runtime.community_status()
    initial = project(db_path, display_notes_path, manuscript_dir)
    gate_lock = threading.Lock()
    control_nonce = secrets.token_urlsafe(32)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def origin_ok(self, required=False):
            expected = f'127.0.0.1:{self.server.server_port}'
            hosts, origins = self.headers.get_all('Host', []), self.headers.get_all('Origin', [])
            return hosts == [expected] and (origins == ['http://' + expected] if required else origins in ([], ['http://' + expected]))

        def response(self, status, body, json_body=True):
            self.send_response(status)
            self.send_header('Content-Type', 'application/json; charset=utf-8' if json_body else 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
            self.end_headers()
            self.wfile.write(body)

        def snapshot(self):
            data = project(db_path, display_notes_path, manuscript_dir, community_controls)
            data['title'] = text(title)
            if community_controls:
                data['controls'] = {'enabled': True, 'nonce': control_nonce}
            return data

        def do_GET(self):
            if not self.origin_ok():
                self.send_error(403)
                return
            if self.path not in ('/', '/snapshot'):
                self.send_error(404)
                return
            try:
                with gate_lock:
                    data = self.snapshot()
                body = (json.dumps(data, ensure_ascii=False) if self.path == '/snapshot' else render(data, True)).encode('utf-8')
                status = 200
            except Exception:
                body = b'{"error":"snapshot-unavailable; last displayed state is stale"}'
                status = 503
            self.response(status, body, self.path == '/snapshot')

        def do_POST(self):
            nonlocal control_nonce
            if not community_controls:
                self.send_error(405)
                return
            if not self.origin_ok(required=True):
                self.send_error(403)
                return
            routes = {'/community/answer', '/community/reprompt', '/community/access'}
            if self.path not in routes:
                self.send_error(404)
                return
            if self.headers.get_all('Content-Type', []) != ['application/json'] or self.headers.get('Transfer-Encoding'):
                self.send_error(415)
                return
            lengths = self.headers.get_all('Content-Length', [])
            if len(lengths) != 1 or not re.fullmatch(r'[0-9]{1,5}', lengths[0]) or not 0 < int(lengths[0]) <= 8192:
                self.send_error(413)
                return
            try:
                self.connection.settimeout(3)
                def unique_object(pairs):
                    obj = {}
                    for key, value in pairs:
                        if key in obj:
                            raise ValueError('Duplicate JSON key')
                        obj[key] = value
                    return obj
                doc = json.loads(self.rfile.read(int(lengths[0])).decode('utf-8'), object_pairs_hook=unique_object)
                common = {'run_id', 'question_sha256'}
                required = common | ({'prompt_id', 'choice'} if self.path.endswith('/answer') else {'prompt_id', 'platform', 'status'} if self.path.endswith('/access') else set())
                allowed = required | ({'platforms'} if self.path.endswith('/answer') else set())
                if not isinstance(doc, dict) or not required <= set(doc) <= allowed:
                    raise ValueError('Only scoped community fields are accepted')
                if any(not isinstance(doc[key], str) or not 0 < len(doc[key]) <= 160 for key in required):
                    raise ValueError('Invalid bounded field')
                if 'platforms' in doc and (not isinstance(doc['platforms'], list) or not 1 <= len(doc['platforms']) <= 12 or any(not isinstance(p, str) or len(p) > 24 for p in doc['platforms'])):
                    raise ValueError('Invalid platform selection')
                import research_community as community
                platform_ids = set(community.PLATFORM_IDS)
                if 'platforms' in doc and (any(p not in platform_ids for p in doc['platforms']) or len(set(doc['platforms'])) != len(doc['platforms'])):
                    raise ValueError('Choose only unique offered platform IDs')
                if self.path.endswith('/answer') and doc['choice'] not in community.ANSWER_CHOICES:
                    raise ValueError('Unknown choice')
                if self.path.endswith('/access') and (doc['platform'] not in platform_ids or doc['status'] not in ('login_required', 'captcha', 'unavailable', 'user_ready', 'not_needed')):
                    raise ValueError('Unknown access state')
            except (ValueError, UnicodeError):
                self.response(400, b'{"error":"invalid scoped JSON request"}')
                return
            except (TimeoutError, OSError):
                self.response(408, b'{"error":"request body incomplete"}')
                return
            with gate_lock:
                if self.headers.get_all('X-Research-Control', []) != [control_nonce]:
                    self.response(409, b'{"error":"stale or missing control nonce; refresh this local page"}')
                    return
                try:
                    if self.path.endswith('/answer'):
                        runtime.community_answer(**doc, answer_source='local_dashboard')
                    elif self.path.endswith('/reprompt'):
                        runtime.community_reprompt(**doc)
                    else:
                        runtime.community_access(**doc)
                    control_nonce = secrets.token_urlsafe(32)
                    body = json.dumps(self.snapshot(), ensure_ascii=False).encode('utf-8')
                    self.response(200, body)
                except (ValueError, TypeError):
                    self.response(409, b'{"error":"stale or invalid community response; refresh this local page"}')
                except Exception:
                    self.response(503, b'{"error":"community state unavailable; refresh before retrying"}')

    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    server.initial_revision = initial['revision']
    return server


def serve(db_path, port=0, title=None, display_notes_path=None, manuscript_dir=None, community_controls=False):
    server = make_server(db_path, port, title, display_notes_path, manuscript_dir, community_controls)
    script_path = Path(__file__).resolve()
    template_path = script_path.parent.parent / 'assets' / 'research-dashboard.html'
    print(json.dumps({'url': f'http://127.0.0.1:{server.server_port}', 'pid': os.getpid(),
                      'revision': server.initial_revision, 'read_only': not community_controls,
                      'backend_version': 'research-dashboard-v2',
                      'script_sha256': hashlib.sha256(script_path.read_bytes()).hexdigest(),
                      'template_sha256': hashlib.sha256(template_path.read_bytes()).hexdigest()}), flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db', required=True)
    modes = p.add_mutually_exclusive_group(required=True)
    modes.add_argument('--output')
    modes.add_argument('--serve', action='store_true')
    p.add_argument('--port', type=int, default=0)
    p.add_argument('--title', help='Optional reader-facing title; never modifies the research question')
    p.add_argument('--display-notes', help='Optional receipt-bound editorial descriptions; original summaries retained')
    p.add_argument('--manuscript-dir', help='Explicit local manuscript directory; reads only registered bounded Markdown')
    p.add_argument('--community-controls', action='store_true', help='Enable only same-origin per-run community choice/access controls')
    args = p.parse_args()
    if args.community_controls and not args.serve:
        p.error('--community-controls requires --serve; static exports never contain controls')
    if args.serve:
        serve(args.db, args.port, args.title, args.display_notes, args.manuscript_dir, args.community_controls)
    else:
        print(json.dumps(export(args.db, args.output, args.title, args.display_notes, args.manuscript_dir), ensure_ascii=False))


if __name__ == '__main__':
    main()
