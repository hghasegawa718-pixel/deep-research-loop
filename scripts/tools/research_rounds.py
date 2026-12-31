"""Controller-owned evidence rounds. Local samples are not public fetches."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from collections import defaultdict
from functools import lru_cache
from datetime import datetime, timezone
from hashlib import sha256
import base64
import binascii
import hmac
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import urlsplit
from uuid import uuid4

import research_gate as gate
import research_gateway as gateway
import research_public_sources as public
from research_bundle import validate_bundle

SCRIPTS = Path(__file__).resolve().parents[1]
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
from engine import research_ach as ach
from engine import research_grounding_audit as grounding
from engine import research_info_gain as gain
from engine import research_calc_sandbox as calc

MODES = ('forensic', 'academic-tech', 'due-diligence', 'opinion-quant', 'detective')
MAX_BATCH = 8
PLANNER = SCRIPTS.parent / 'capabilities/plan.py'
COVERAGE_SCHEMA = 'drl-artifact-coverage-v2'
OBSERVER = SCRIPTS.parent / 'agent_wholly_reach/artifact_evidence.py'
MAX_ARTIFACT_BYTES = 2 * 1024 * 1024
MAX_RECEIPT_BYTES = 64 * 1024
MAX_CASE_ARTIFACT_BYTES = 32 * 1024 * 1024
ARTIFACT_NEEDS = ('comments', 'roots', 'replies', 'subtitles', 'frames', 'audio')


class Blocked(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Blocked(reason)


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(data):
    return sha256(data).hexdigest()


def encode(obj):
    return json.dumps(obj, allow_nan=False, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()


def atomic(path, obj):
    path.parent.mkdir(exist_ok=True, parents=True)
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(encode(obj))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def text(value, error, minimum=1, maximum=2000):
    require(isinstance(value, str), error)
    value = ' '.join(value.split())
    require(minimum <= len(value) <= maximum, error)
    return value


def store(task_id):
    require(isinstance(task_id, str) and re.fullmatch('[a-f0-9]{32}', task_id), 'INVALID_TASK_ID')
    return gateway._home() / 'workbench-rounds' / (task_id + '.json')


@contextmanager
def locked(task_id):
    """One writer per case across MCP servers and short-lived CLI clients."""
    path = store(task_id).with_suffix('.lock')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a+b') as lock:
        lock.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise Blocked('TASK_BUSY_RETRY') from None
        yield  # closing the file also releases the kernel lock on exception/exit


def save(flow):
    signature = gateway._lease_sign(encode(flow))
    atomic(store(flow['task_id']), {'payload': flow, 'signature': signature})


def load(task, task_id):
    path = store(task_id)
    require(path.is_file(), 'ROUND_STATE_MISSING_REOPEN_CASE')
    envelope = json.loads(path.read_bytes())
    flow = envelope['payload']
    require(hmac.compare_digest(envelope['signature'], gateway._lease_sign(encode(flow)))
            and flow['task_id'] == task_id and flow['root'] == str(task), 'ROUND_STATE_INVALID')
    require(flow.get('schema') == 'drl-rounds-v1', 'ROUND_SCHEMA_INVALID')
    require(digest((task / 'research-state.json').read_bytes()) == flow['ledger_sha256'], 'RESEARCH_LEDGER_CHANGED')
    return flow


def ledger(task, flow, doc):
    path = task / 'research-state.json'
    atomic(path, doc)
    flow['ledger_sha256'] = digest(path.read_bytes())


def archive(task, raw):
    path = task / 'receipts/workbench' / (uuid4().hex + '.bin')
    require(path.resolve() == path, 'REDIRECTED_EVIDENCE')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(raw)
    return {'file': path.name, 'sha256': digest(raw), 'bytes': len(raw)}


def checked(task, ref):
    path = task / 'receipts/workbench' / ref['file']
    require(path.resolve() == path and path.is_file() and not path.is_symlink(), 'EVIDENCE_MISSING')
    require(path.stat().st_size == ref['bytes'], 'EVIDENCE_CHANGED')
    with path.open('rb') as stream:
        raw = stream.read(ref['bytes'] + 1)
    require(digest(raw) == ref['sha256'] and len(raw) == ref['bytes'], 'EVIDENCE_CHANGED')
    return raw


def reread(task, flow):
    receipt = gate.make_reread_receipt(round_id='R' + str(flow['round']))
    require(receipt.get('roles') and receipt.get('full_read'), 'RULES_MISSING')
    ref = archive(task, encode(receipt))
    flow['rules'] = ref
    flow['rereads'].append(ref)
    verify_rules(task, flow)


def verify_rules(task, flow):
    ref = flow['rules']
    r = json.loads(checked(task, ref))
    report = gate.check_reread_receipt(task / 'receipts/workbench' / ref['file'])
    require(report['ok'] and r['round'] == 'R' + str(flow['round'])
            and r['roles']['sha256'] == gate.sha256_file(gate.DEFAULT_ROLES), 'RULES_CHANGED_RESTART_ROUND')


def create(task, task_id, mode, revision):
    flow = {'author_sessions': sorted(lead_sessions()), 'schema': 'drl-rounds-v1', 'task_id': task_id, 'root': str(task), 'mode': mode,
            'phase': 'collect', 'round': 0, 'revision': revision, 'sources': {}, 'batches': [],
            'history': [], 'pending': [], 'sessions': [], 'rereads': [], 'ticket': None,
            'ledger_sha256': digest((task / 'research-state.json').read_bytes())}
    reread(task, flow)
    save(flow)
    return summary(flow)


POLICY = 'drl-evidence-v2'
MODE_ROLES = {
    'forensic': ('origin', 'crosscheck'),
    'academic-tech': ('foundation', 'comparison', 'corrections'),
    'due-diligence': ('filing', 'risk'),
    'opinion-quant': ('sample', 'bias'),
    'detective': ('provenance', 'alternative'),
}
HARD_STOPS = frozenset(('ACCESS_GATE', 'EMPTY_OR_ACCESS_GATE', 'HTTP_401', 'HTTP_403',
                        'HTTP_429', 'HTTP_402', 'NON_PUBLIC_ADDRESS', 'TLS_CERTIFICATE_INVALID'))


def lead_sessions():
    return {os.environ[k] for k in ('DRL_LEAD_SESSION_ID','CODEX_THREAD_ID','DSH_SESSION_ID') if os.environ.get(k)}


def mode_contract(mode):
    return {'policy': POLICY, 'mode': mode, 'roles': list(MODE_ROLES[mode]),
            'binding': 'packet.mode_evidence: role -> claim ID (C1, C2, ... in claims order)',
            'extra': {'academic-tech': 'track: papers|software|history; papers: core, backward, forward; software: release, commit, issue; history: exclusion',
                      'due-diligence': 'calculation + sensitivity: variable, low, high (quoted endpoints)',
                      'opinion-quant': 'calculation + comment_artifact, median_id, sample_size',
                      'detective': 'trace: exact anchor from provenance quote',
                      'forensic': 'origin and crosscheck from different hosts; primary/platform required'}[mode]}


def stop_urls(flow):
    stops = set(flow.get('refetch_stops', []))
    for batch in flow['batches']:
        stops.update(a['url'] for a in batch['attempts'] if a.get('reason') in HARD_STOPS)
    return sorted(stops)


def _selection(flow):
    # Old signed rows did not declare purpose. Never reinterpret them as optional.
    promoted = {sid for event in flow.get('promotions', []) for sid in event['source_ids']}
    required, local, latest, candidates = {}, {}, {}, {}
    for batch in flow['batches']:
        for item in batch['attempts']:
            url = item['url']
            purpose = item.get('purpose', 'required')
            require(purpose in ('required', 'exploratory'), 'SOURCE_PURPOSE_INVALID')
            if purpose == 'exploratory' and item.get('id') not in promoted:
                require(url not in required, 'REQUIRED_SOURCE_CANNOT_DOWNGRADE')
                candidates[url] = (batch, item)
                continue
            candidates.pop(url, None)
            required.setdefault(url, {'body'}).update(item.get('expanded_needs', []))
            local.setdefault(url, set()).update(item.get('local_needs', []))
            latest[url] = (batch, item)
    return required, local, latest, candidates


def blocking_stops(flow):
    required = _selection(flow)[0]
    return sorted(set(stop_urls(flow)).intersection(required) | set(flow.get('refetch_stops', [])))


def _exploration(flow, candidates):
    # Only immutable attempt metadata goes into the coverage hash. Candidate bytes
    # are checked when read or promoted, never counted as reviewed evidence.
    rows, failures, stops = [], [], []
    for url, (batch, item) in candidates.items():
        record = {'url': url, 'batch': batch['id'], 'round': batch['round'], 'channel': item['channel'],
                  'needs': item.get('expanded_needs', ['body']), 'local_needs': item.get('local_needs', [])}
        if item.get('id'):
            rows.append({**record, 'source_id': item['id'], 'sha256': item['sha256']})
        else:
            detail = item.get('reason','UNKNOWN_FETCH_FAILURE')
            failures.append({**record, 'detail': detail})
            if detail in HARD_STOPS:
                stops.append(url)
    return {'candidates': rows, 'failures': failures, 'stop_urls': sorted(stops),
            'promotions': flow.get('promotions', []), 'not_citable': True}


def summary(flow):
    return {'mode_contract': mode_contract(flow['mode']), 'stop_urls': blocking_stops(flow),
            'network_stop_urls': stop_urls(flow),
            'phase': flow['phase'], 'research_round': flow['round'], 'mode': flow['mode'],
            'mode_selection': 'explicit_input', 'user_intent_attested': False,
            'pending_findings': flow['pending'], 'round_receipt_sha256': flow['rules']['sha256'],
            'batches': len(flow['batches']), 'review_count': len(flow['history']),
            'latest_batch': flow['batches'][-1] if flow['batches'] else None,
            'registered_sources': list(flow['sources']), 'active_ticket': flow.get('ticket'),
            'review_ready': flow['phase'] == 'grounded', 'analysis': flow.get('analysis'),
            'last_review': ({k: flow['history'][-1][k] for k in ('ticket_id', 'revision', 'verdict', 'audit_sha256')}
                            if flow['history'] else None), 'refetch_errors': flow.get('refetch_errors', [])}


def invalidate(flow):
    for key in ('packet', 'packet_sha256', 'analysis', 'fresh', 'bundle', 'audit_sha256', 'session', 'grounding', 'refetch_errors', 'ticket_hash', 'post_review_rules'):
        flow.pop(key, None)
    flow.update(ticket=None, phase='reinvestigate' if flow['pending'] else 'collect')


def restart(task, flow):
    if flow.get('session') and flow['session'] not in flow['sessions']:
        flow['sessions'].append(flow['session'])
    invalidate(flow)
    flow['round'] += 1
    reread(task, flow)
    save(flow)
    return {'ok': True, **summary(flow)}


def _fetch(source):
    result = {**source, 'started_at': now()}
    with public.fetch_trace() as trace:
        try:
            raw = public.fetch_public(source['url'])
            visible = ' '.join(public.extract_text(raw).split())
            require(len(visible) >= 20, 'SOURCE_EMPTY')
            return {**result, 'retrieved_at': now(), 'text_sha256': digest(visible.encode()),
                    'transport': trace}, raw, visible
        except (OSError, ValueError) as exc:
            return {**result, 'retrieved_at': now(), 'error': type(exc).__name__,
                    'reason': public.failure_code(exc), 'transport': trace}, None, ''


def fetch_recovery(report):
    failed = [g for g in report['gaps'] if g['reason'] == 'FETCH_FAILED']
    if not failed:
        return {}
    codes = sorted({g.get('detail', 'UNKNOWN_FETCH_FAILURE') for g in failed})
    stopped = [g['url'] for g in failed if g.get('detail') in HARD_STOPS]
    return {'next': 'investigate', 'review_ready': False, 'delivery_blocked': True,
            'stop_urls': stopped,
            'notify_user_now': True, 'failed_count': len(failed), 'failure_codes': codes,
            'recovery': 'Report failed sources and codes now. Stop requests for stop_urls. '
                        'For transient failures retry only the missing URLs plus the required complementary channel. '
                        'Do not deliver a draft without explicit consent.',
            'dns_hint': ('For public hostnames only: DRL_TUN_DNS=alidns or google in the '
                         'workbench and reviewer processes, or restore real DNS in the VPN.'
                         if 'DNS_FAKE_IP' in codes or 'DNS_HTTPS_FAILED' in codes else None)}


def _fetch_windows(rows):
    # Bound in-flight response bytes independently of the number of citations.
    # Windows are not logical batches: the last one can contain a single source.
    for start in range(0, len(rows), MAX_BATCH):
        yield from _parallel(rows[start:start + MAX_BATCH])


def _parallel(rows):
    with ThreadPoolExecutor(max_workers=min(4, len(rows))) as pool:
        return list(pool.map(_fetch, rows))


def _fingerprint(path):
    return digest(path.read_bytes().replace(b'\r\n', b'\n'))


def _declare(rows):
    # Old portable clients ship without capabilities/. Their only contract is body.
    if not any('needs' in row for row in rows):
        return
    require(PLANNER.is_file() and PLANNER.resolve() == PLANNER, 'COVERAGE_PLANNER_UNAVAILABLE')
    version = _fingerprint(PLANNER)
    spec = importlib.util.spec_from_file_location('drl_coverage_plan', PLANNER)
    planner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(planner)
    for row in rows:
        if 'needs' not in row:
            continue
        needs = row['needs']
        require(isinstance(needs, list) and 1 <= len(needs) <= 32 and all(
            isinstance(n, str) and re.fullmatch('[a-z][a-z0-9_-]{0,63}', n) for n in needs)
            and len(set(needs)) == len(needs), 'SOURCE_NEEDS_INVALID')
        row.update(expanded_needs=planner.expand(needs), planner_sha256=version)
    require(_fingerprint(PLANNER) == version, 'COVERAGE_PLANNER_CHANGED')


def _observe(raw, need, url, expected_version=None):
    # Only the deployment can select code. Load exact source, never a caller path or .pyc.
    require(OBSERVER.is_file() and OBSERVER.resolve() == OBSERVER, 'ARTIFACT_OBSERVER_UNAVAILABLE')
    code = OBSERVER.read_bytes()
    version = digest(code.replace(b'\r\n', b'\n'))
    require(expected_version is None or version == expected_version, 'ARTIFACT_OBSERVER_CHANGED')
    namespace = {'__name__': 'drl_artifact_observer', '__file__': str(OBSERVER)}
    exec(compile(code, str(OBSERVER), 'exec'), namespace)
    try:
        result = namespace['observe'](raw, need, url)
    except ValueError as exc:
        raise Blocked('ARTIFACT_INVALID') from exc
    require(isinstance(result, dict) and result.get('scope') == 'local-artifact-only'
            and result.get('remote_origin_verified') is False, 'ARTIFACT_OBSERVER_CONTRACT')
    return {'schema': 'awr-artifact-v1', 'object_url': url, 'need': need,
            'input_sha256': digest(raw), 'observation': result}, version


def _promote(task, flow, plan):
    # Reference an exact in-round successful attempt, never new URL/channel metadata.
    require(set(plan) == {'objective', 'promote'}, 'PROMOTION_FIELDS_INVALID')
    objective = text(plan['objective'], 'INVESTIGATION_OBJECTIVE_REQUIRED', 4)
    ids = plan['promote']
    require(isinstance(ids, list) and ids and all(isinstance(i, str) for i in ids)
            and len(ids) == len(set(ids)), 'PROMOTION_IDS_INVALID')
    candidates = {item['id']: (batch, item) for batch,item in _selection(flow)[3].values() if item.get('id')}
    stops = set(stop_urls(flow))
    for sid in ids:
        require(sid in candidates, 'PROMOTION_NOT_CURRENT_CANDIDATE')
        batch, item = candidates[sid]
        require(batch['round'] == flow['round'] and item['round'] == flow['round'], 'PROMOTION_STALE_ROUND')
        require(item['url'] not in stops, 'SOURCE_ACCESS_STOP')
        require(sid in batch['source_ids'] and item == flow['sources'].get(sid), 'PROMOTION_SOURCE_MISMATCH')
        visible = ' '.join(public.extract_text(checked(task, item)).split())
        require(len(visible) >= 20 and digest(visible.encode()) == item['text_sha256'], 'EVIDENCE_TEXT_CHANGED')
    event = {'source_ids': list(ids), 'objective': objective, 'round': flow['round'], 'at': now(),
             'source_hashes': {sid: candidates[sid][1]['sha256'] for sid in ids}}
    trial = {**flow, 'promotions': [*flow.get('promotions', []), event]}
    report = coverage(task, trial)
    require(set(ids) <= {e['source_id'] for e in report['evidence'] if e['need']=='body'}, 'PROMOTION_INVALID_BODY')
    invalidate(trial)
    save(trial)
    flow.clear()
    flow.update(trial)
    return {'ok': True, 'phase': flow['phase'], 'promoted': list(ids), 'attempted': False,
            'coverage': report, 'review_ready': False, 'next': 'status', **fetch_recovery(report)}


def _artifact_view(task, record):
    raw = checked(task, record['original'])
    receipt = checked(task, record['receipt'])
    observed, _ = _observe(raw, record['need'], record['url'], record['observer_sha256'])
    require(encode(observed) == receipt, 'ARTIFACT_RECEIPT_MISMATCH')
    return {'artifact_id': record['id'], 'scope': 'local', 'url': record['url'], 'need': record['need'],
            'bytes': len(raw), 'sha256': digest(raw), 'receipt_sha256': digest(receipt),
            'observer_sha256': record['observer_sha256'], 'batch': record['batch'], 'round': record['round'],
            'observation': observed['observation'], 'origin_verified': False}


def submit_artifact(task, flow, batch_id, object_url, need, raw_b64, receipt):
    require(flow['phase'] in ('collect', 'draft', 'grounded', 'reinvestigate'), 'ROUND_NOT_COLLECTING')
    verify_rules(task, flow)
    required, local, latest, candidates = _selection(flow)
    require(not isinstance(object_url, str) or object_url not in candidates, 'PROMOTE_BEFORE_ARTIFACT')
    require(isinstance(object_url, str) and object_url in latest, 'ARTIFACT_URL_UNDECLARED')
    batch, _ = latest[object_url]
    require(batch['id'] == batch_id and batch['round'] == flow['round'], 'ARTIFACT_STALE_BATCH')
    require(isinstance(need, str) and need != 'body' and need in required[object_url] | local[object_url],
            'ARTIFACT_NEED_UNDECLARED')
    records = flow.setdefault('artifacts', [])
    require(not any((r['batch'], r['url'], r['need']) == (batch_id, object_url, need) for r in records),
            'ARTIFACT_ALREADY_EXISTS')
    require(isinstance(raw_b64, str) and 0 < len(raw_b64) <= 4 * ((MAX_ARTIFACT_BYTES + 2) // 3),
            'ARTIFACT_SIZE_INVALID')
    try:
        raw = base64.b64decode(raw_b64, validate=True)
    except (ValueError, binascii.Error):
        raise Blocked('ARTIFACT_INVALID_BASE64') from None
    require(0 < len(raw) <= MAX_ARTIFACT_BYTES, 'ARTIFACT_SIZE_INVALID')
    require(len(records) < 256 and sum(r['original']['bytes'] for r in records) + len(raw) <= MAX_CASE_ARTIFACT_BYTES,
            'CASE_ARTIFACT_LIMIT')
    require(isinstance(receipt, dict), 'ARTIFACT_RECEIPT_MISMATCH')
    serialized = encode(receipt)
    require(len(serialized) <= MAX_RECEIPT_BYTES, 'ARTIFACT_RECEIPT_TOO_LARGE')
    observed, version = _observe(raw, need, object_url)
    require(serialized == encode(observed), 'ARTIFACT_RECEIPT_MISMATCH')
    record = {'id': f'A{len(records)+1:03d}', 'url': object_url, 'need': need, 'round': flow['round'],
              'batch': batch_id, 'observer_sha256': version, 'original': archive(task, raw),
              'receipt': archive(task, serialized)}
    records.append(record)
    invalidate(flow)
    report = coverage(task, flow)
    view = next((a for a in report['artifacts'] if a['artifact_id'] == record['id']), None)
    require(view is not None, 'ARTIFACT_RECHECK_FAILED')
    save(flow)
    return {'ok': True, 'artifact': view, 'coverage': report, 'review_ready': False}


def coverage(task, flow):
    """Replay signed attempts, never the caller's packet or a cached success flag."""
    required, local, latest, candidates = _selection(flow)
    promoted = {sid for event in flow.get('promotions', []) for sid in event['source_ids']}
    planner_hash = None
    for batch in flow['batches']:
        for item in batch['attempts']:
            if item.get('purpose') == 'exploratory' and item.get('id') not in promoted:
                continue
            if 'needs' in item:
                if planner_hash is None:
                    require(PLANNER.is_file() and PLANNER.resolve() == PLANNER, 'COVERAGE_PLANNER_UNAVAILABLE')
                    planner_hash = _fingerprint(PLANNER)
                require(item['planner_sha256'] == planner_hash, 'COVERAGE_PLANNER_CHANGED')
    records = {(r['batch'], r['url'], r['need']): r for r in flow.get('artifacts', [])}
    gaps, evidence, artifacts = [], [], []
    for url, needs in required.items():
        batch, item = latest[url]
        key = {'url': url, 'batch': batch['id'], 'round': batch['round']}
        matches = []
        for need in sorted((needs | local[url]) - {'body'}):
            record = records.get((batch['id'], url, need)) if batch['round'] == flow['round'] else None
            view, reason = None, 'ARTIFACT_REQUIRED'
            if record:
                try:
                    view = _artifact_view(task, record)
                    artifacts.append(view)
                except (ValueError, OSError) as exc:
                    reason = str(exc) if isinstance(exc, Blocked) else 'ARTIFACT_INVALID'
            if need in local[url]:
                if view:
                    evidence.append(view)
                else:
                    gaps.append({**key, 'scope': 'local', 'need': need, 'reason': reason})
            if need in needs:
                # A network binding refers only to these exact bytes at this URL and fetch time.
                # The body proof below also reopens and checks the independent controller archive.
                if view and item.get('id') and view['sha256'] == item['sha256']:
                    matches.append({**view, 'scope': 'public-response-match', 'source_id': item['id'],
                                     'retrieved_at': item['retrieved_at'], 'origin_verified': True})
                else:
                    gaps.append({**key, 'scope': 'public', 'need': need,
                                 'reason': 'PUBLIC_RESPONSE_MISMATCH' if view else reason})
        sid = item.get('id')
        if not sid:
            gaps.append({**key, 'need': 'body', 'reason': 'FETCH_FAILED',
                         'detail': item.get('reason', 'UNKNOWN_FETCH_FAILURE')})
            continue
        require(sid in batch['source_ids'] and item == flow['sources'].get(sid)
                and item['round'] == batch['round'], 'COVERAGE_SOURCE_MISMATCH')
        try:
            visible = ' '.join(public.extract_text(checked(task, item)).split())
            require(len(visible) >= 20 and digest(visible.encode()) == item['text_sha256'], 'EVIDENCE_TEXT_CHANGED')
        except (OSError, ValueError) as exc:
            gaps.append({**key, 'need': 'body', 'source_id': sid,
                         'reason': str(exc) if isinstance(exc, Blocked) else 'EVIDENCE_INVALID'})
            continue
        evidence.extend(matches)
        evidence.append({**key, 'scope': 'public', 'need': 'body', 'source_id': sid, 'characters': len(visible),
                         **{k: item[k] for k in ('sha256', 'bytes', 'text_sha256', 'retrieved_at')}})
    report = {'schema': COVERAGE_SCHEMA, 'executor': 'public.fetch_public', 'planner_sha256': planner_hash,
              'round': flow['round'], 'revision': flow['revision'], 'complete': bool(required) and not gaps,
              'requirements': [{'url': url, 'needs': sorted(ns), 'local_needs': sorted(local[url])} for url, ns in required.items()],
              'gaps': gaps, 'evidence': evidence, 'artifacts': artifacts}
    if candidates or flow.get('promotions') or any(
            a.get('purpose') == 'exploratory' for b in flow['batches'] for a in b['attempts']):
        report['exploration'] = _exploration(flow, candidates)
        # A citation pair must be possible from the same current batch, not
        # assembled from two unrelated channels fetched in different rounds.
        bodies = {e['source_id'] for e in evidence if e['need'] == 'body'}
        pairs = [b for b in flow['batches'] if b['round'] == flow['round']]
        channels = [{flow['sources'][i]['channel'] for i in b['source_ids'] if i in bodies} for b in pairs]
        selection_ready = (any('web' in pair and len(pair) >= 2 for pair in channels)
                           and len({flow['sources'][i]['origin_family'] for i in bodies}) >= 2
                           and len({flow['sources'][i]['text_sha256'] for i in bodies}) >= 2)
        report['selection_ready'] = selection_ready
        report['complete'] = report['complete'] and selection_ready
    return {**report, 'sha256': digest(encode(report))}


class CoverageGap(Blocked):
    def __init__(self, report):
        super().__init__('EVIDENCE_COVERAGE_INCOMPLETE')
        self.report = report


def _verified_coverage(task, flow):
    report = coverage(task, flow)
    if not report['complete']:
        raise CoverageGap(report)
    return report


def collect(task, flow, plan, *, automatic=False):
    require(flow['phase'] in ('collect', 'draft', 'grounded', 'reinvestigate'), 'ROUND_NOT_COLLECTING')
    verify_rules(task, flow)
    if isinstance(plan, dict) and 'promote' in plan and not automatic:
        return _promote(task, flow, plan)
    require(isinstance(plan, dict) and set(plan) <= {'sources', 'objective'}, 'PLAN_FIELDS_INVALID')
    entries = plan.get('sources')
    require(isinstance(entries, list) and len(entries) >= 2 and (automatic or len(entries) <= MAX_BATCH), 'SOURCE_BATCH_SIZE')
    from research_discovery import index
    from research_monitor import event
    leads = index(flow)
    by_url = defaultdict(list)
    for cid, lead in leads.items():
        if cid not in flow.get('excluded', {}):
            by_url[lead['url']].append(cid)
    rows, issues = [], []
    required, _, _, candidates = _selection(flow)
    for index, item in enumerate(entries, 1):
        require(isinstance(item, dict) and set(item) - {'needs', 'local_needs', 'purpose', 'candidate_id'} == {'url', 'title', 'channel'}, 'SOURCE_FIELDS_INVALID')
        channel = item['channel']
        require(channel in ('web', 'primary', 'platform'), 'SOURCE_CHANNEL_INVALID')
        try:
            url = public.validate_url(item['url'])
        except ValueError as exc:
            code = 'HTTPS_REQUIRED' if str(exc) == 'HTTPS required' else 'INVALID_PUBLIC_URL'
            issues.append({'source_number': index, 'code': code})
            continue
        rows.append({'title': text(item['title'], 'SOURCE_TITLE_INVALID', maximum=250),
                     'url': url, 'channel': channel})
        if 'candidate_id' in item:
            cid = item['candidate_id']
            require(isinstance(cid, str) and cid in by_url[url], 'CANDIDATE_URL_MISMATCH')
            rows[-1].update(candidate_ids=[cid], link_type='explicit')
        elif by_url.get(url):
            rows[-1].update(candidate_ids=by_url[url], link_type='url_match')
        purpose = item.get('purpose', 'required')
        require(purpose in ('required', 'exploratory'), 'SOURCE_PURPOSE_INVALID')
        require(not automatic or purpose == 'required', 'AUTOMATIC_SOURCE_MUST_BE_REQUIRED')
        require(purpose != 'exploratory' or url not in required, 'REQUIRED_SOURCE_CANNOT_DOWNGRADE')
        if 'purpose' in item:
            rows[-1]['purpose'] = purpose
        if url in candidates:
            # Repeating a lead or making a fresh required attempt must not silently drop the candidate's declared needs.
            previous = candidates[url][1]
            for key in ('needs', 'local_needs'):
                if key in previous and key not in item:
                    rows[-1][key] = previous[key]
                elif key in previous:
                    require(isinstance(item[key], list) and all(n in item[key] for n in previous[key]),
                            'PROMOTION_NEEDS_MISSING')
        if 'needs' in item:
            rows[-1]['needs'] = item['needs']
        if 'local_needs' in item:
            local = item['local_needs']
            require(isinstance(local, list) and 1 <= len(local) <= len(ARTIFACT_NEEDS)
                    and all(n in ARTIFACT_NEEDS for n in local) and len(set(local)) == len(local), 'LOCAL_NEEDS_INVALID')
            rows[-1]['local_needs'] = local
    channels = {item['channel'] for item in entries}
    if 'web' not in channels or not channels.intersection({'primary', 'platform'}):
        issues.append({'code': 'PARALLEL_CHANNELS_REQUIRED'})
    if issues:
        return {'ok': False, 'errors': list(dict.fromkeys(issue['code'] for issue in issues)),
                'issues': issues, 'stage': 'preflight', 'next': 'investigate', 'attempted': False,
                'recovery': 'Use verified HTTPS URLs and genuine web plus primary/platform sources. '
                            'Correct the plan before retrying. No source was fetched.'}
    _declare(rows)
    require(len({r['url'] for r in rows}) == len(rows), 'DUPLICATE_SOURCE_URL')
    objective = text(plan.get('objective'), 'INVESTIGATION_OBJECTIVE_REQUIRED', 4)
    stopped = set(stop_urls(flow))
    blocked = sorted(row['url'] for row in rows if row['url'] in stopped and row.get('purpose') != 'exploratory')
    if blocked:
        return {'ok': False, 'errors': ['SOURCE_ACCESS_STOP'], 'stop_urls': blocked,
                'attempted': False, 'notify_user_now': True, 'delivery_blocked': True,
                'next': 'resolve_access_boundary'}
    skipped = [row['url'] for row in rows if row['url'] in stopped]
    fetchable = [row for row in rows if row['url'] not in stopped]
    if not fetchable:
        return {'ok': False, 'errors': ['EXPLORATION_ACCESS_STOP'], 'attempted': False,
                'skipped_exploratory': skipped, 'coverage': coverage(task, flow), 'next': 'status'}
    event(flow['task_id'], 'fetch.start', f'{len(fetchable)} 个原件 · {objective}')
    outputs = _fetch_windows(fetchable)
    invalidate(flow)
    batch = {'id': 'B' + str(len(flow['batches']) + 1), 'round': flow['round'], 'objective': objective,
             'automatic': automatic, 'attempts': [], 'source_ids': []}
    if skipped:
        batch['skipped_exploratory'] = skipped
    previews = []
    for item, raw, visible in outputs:
        if raw is not None:
            sid = f"S{len(flow['sources']) + 1:03d}"
            item.update(archive(task, raw), id=sid, round=flow['round'], access='opened', content='valid',
                        origin_family=urlsplit(item['url']).hostname, fact_key=item['text_sha256'])
            flow['sources'][sid] = item
            batch['source_ids'].append(sid)
            if not automatic:
                previews.append({'id': sid, 'url': item['url'], 'text': visible[:4000], 'characters': len(visible),
                                 'purpose': item.get('purpose', 'required')})
        event(flow['task_id'], 'fetch', (item.get('id') or item.get('reason', 'FAILED')) + ' · ' + item['url'])
        batch['attempts'].append(item)
    flow['batches'].append(batch)
    report = coverage(task, flow)
    save(flow)
    optional_failures = [a for a in batch['attempts'] if a.get('purpose') == 'exploratory' and not a.get('id')]
    required_failed = any(not a.get('id') and a.get('purpose') != 'exploratory' for a in batch['attempts'])
    ok = bool(batch['source_ids']) and not required_failed
    errors = ['FETCH_INCOMPLETE'] if required_failed else ([] if ok else ['EXPLORATION_EMPTY'])
    return {'ok': ok, 'batch_complete': len(batch['source_ids']) == len(rows),
            'exploratory_failures': len(optional_failures), 'skipped_exploratory': skipped,
            'errors': errors, 'batch': batch, 'previews': previews, 'coverage': report,
            'phase': flow['phase'], 'pending_findings': flow['pending'], **fetch_recovery(report)}


def page(task, flow, source_id, offset):
    verify_rules(task, flow)
    require(source_id in flow['sources'] and re.fullmatch(r'\d{1,7}', offset), 'SOURCE_PAGE_INVALID')
    body = ' '.join(public.extract_text(checked(task, flow['sources'][source_id])).split())
    i = int(offset)
    _, _, required, candidates = _selection(flow)
    active = {item.get('id') for _, item in required.values()}
    current = {item.get('id') for _, item in candidates.values()}
    return {'ok': True, 'source_id': source_id, 'url': flow['sources'][source_id]['url'],
            'purpose': 'required' if source_id in active else 'exploratory' if source_id in current else 'superseded',
            'eligible_for_citation': source_id in active,
            'text': body[i:i+8000], 'characters': len(body),
            'next_offset': str(i+8000) if i+8000 < len(body) else None}


def _has_number(quote, value):
    # Do not turn dates, decimal fragments, negative signs or list separators into inputs.
    import decimal
    normalized = quote.replace('−', '-')
    tokens = re.findall(r'(?<![\d.+-])[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?!\d|\.\d)', normalized)
    return any(decimal.Decimal(n.replace(',', '')) == decimal.Decimal(str(value)) for n in tokens)


def _calculation(packet, claims, mode):
    spec = packet.get('calculation')
    if spec is None:
        require(mode not in ('due-diligence', 'opinion-quant'), 'CALCULATION_REQUIRED')
        return None
    require(isinstance(spec, dict) and isinstance(spec.get('inputs'), dict) and 1 <= len(spec['inputs']) <= 20,
            'CALCULATION_INPUTS_INVALID')
    values = {}
    for name, item in spec['inputs'].items():
        require(re.fullmatch('[a-zA-Z][a-zA-Z0-9_]{0,31}', name) and isinstance(item, dict), 'CALCULATION_INPUT_INVALID')
        value = item.get('value')
        require(type(value) in (int, float) and math.isfinite(value), 'CALCULATION_VALUE_INVALID')
        require(any(c['source_id'] == item.get('source_id') and _has_number(c['quote'], value)
                    for c in claims),
            'CALCULATION_INPUT_NOT_IN_QUOTE')
        values[name] = float(value)
    expr = text(spec.get('expression'), 'CALCULATION_EXPRESSION_REQUIRED', maximum=250)
    require(all(re.search(r'\b' + name + r'\b', expr) for name in values), 'UNUSED_CALCULATION_INPUT')
    require('**' not in expr and len(expr) <= 128, 'CALCULATION_EXPRESSION_INVALID')
    import ast
    try:
        tree = ast.parse(expr, mode='eval')
        require({n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id in values} == set(values),
                'UNUSED_CALCULATION_INPUT')
        result = calc.safe_eval_expr(expr, values)
    except (ArithmeticError, SyntaxError, TypeError, ValueError) as exc:
        if isinstance(exc, Blocked):
            raise
        raise Blocked('CALCULATION_EXPRESSION_INVALID') from exc
    require(math.isfinite(result), 'CALCULATION_RESULT_INVALID')
    return {'expression': expr, 'inputs': spec['inputs'], 'result': result}


def mode_receipt(task, flow, packet, records, sources, report, body, calculation):
    mode = flow['mode']
    supplied = packet.get('mode_evidence')
    require(isinstance(supplied, dict), 'MODE_EVIDENCE_REQUIRED:' + mode)
    allowed = set(MODE_ROLES[mode])
    claims = {c['id']: c for c in records}
    by_source = {s['id']: s for s in sources}
    def claim(key):
        cid = supplied.get(key)
        require(isinstance(cid, str) and cid in claims, 'MODE_CLAIM_REQUIRED:' + key)
        return claims[cid]
    def source(c):
        return by_source[c['source_id']]
    def primary(c):
        require(source(c)['channel'] in ('primary', 'platform'), 'MODE_PRIMARY_REQUIRED')
    def disclosed(key):
        value = text(supplied.get(key), 'MODE_DISCLOSURE_REQUIRED:' + key, 12, 700)
        require(value in ' '.join(body.split()), 'MODE_DISCLOSURE_NOT_IN_ARTICLE:' + key)
    bound = [claim(k) for k in MODE_ROLES[mode]]
    require(len({c['id'] for c in bound}) == len(bound), 'MODE_DISTINCT_CLAIMS_REQUIRED')
    require(source(bound[0])['origin_family'] != source(bound[1])['origin_family'], 'MODE_DISTINCT_ORIGINS_REQUIRED')
    primary(bound[0])
    derived = {}
    if mode == 'academic-tech':
        track = supplied.get('track')
        require(track in ('papers', 'software', 'history'), 'ACADEMIC_TRACK_REQUIRED')
        allowed.add('track')
        if track == 'papers':
            allowed.update(('core', 'backward', 'forward'))
            core = supplied.get('core')
            require(isinstance(core, list) and 2 <= len(core) <= 5 and all(isinstance(k, str) and k in claims for k in core),
                    'ACADEMIC_CORE_REQUIRED')
            require(len({claims[c]['source_id'] for c in core}) == len(core), 'ACADEMIC_CORE_NOT_DISTINCT')
            for k in core:
                primary(claims[k])
            for key in ('backward', 'forward', 'corrections'):
                claim(key)
            require(len({supplied[k] for k in ('backward','forward','corrections')}) == 3, 'ACADEMIC_TRACE_INCOMPLETE')
        elif track == 'software':
            allowed.update(('release', 'commit', 'issue'))
            entries = [claim(k) for k in ('release', 'commit', 'issue')]
            for c in entries:
                primary(c)
            require(len({c['source_id'] for c in entries}) == 3, 'SOFTWARE_RECORDS_NOT_DISTINCT')
        else:
            allowed.add('exclusion')
            disclosed('exclusion')
    elif mode == 'detective':
        allowed.add('trace')
        marker = text(supplied.get('trace'), 'PROVENANCE_ANCHOR_REQUIRED', 4, 180)
        require(marker in bound[0]['quote'] and marker in body, 'PROVENANCE_ANCHOR_NOT_BOUND')
    elif mode == 'due-diligence':
        allowed.add('sensitivity')
        spec = supplied.get('sensitivity')
        require(isinstance(spec, dict) and set(spec) == {'variable','low','high'}, 'SENSITIVITY_REQUIRED')
        name = spec['variable']
        inputs = calculation['inputs']
        require(isinstance(name, str) and name in inputs, 'SENSITIVITY_VARIABLE_INVALID')
        values = {k: v['value'] for k, v in inputs.items()}
        require(all(type(spec[k]) in (int,float) and math.isfinite(spec[k]) for k in ('low','high'))
                and spec['low'] < values[name] < spec['high'], 'SENSITIVITY_RANGE_INVALID')
        scenarios = {'base': calculation['result']}
        for key in ('low','high'):
            require(any(c['source_id'] == inputs[name]['source_id'] and _has_number(c['quote'],spec[key])
                        for c in records), 'SENSITIVITY_VALUE_NOT_QUOTED')
            try:
                result = calc.safe_eval_expr(calculation['expression'], {**values, name: spec[key]})
                require(type(result) in (int,float) and math.isfinite(result), 'SENSITIVITY_INVALID')
            except (ArithmeticError, TypeError, ValueError) as exc:
                raise Blocked('SENSITIVITY_INVALID') from exc
            scenarios[key] = result
        require(len(set(scenarios.values())) > 1, 'SENSITIVITY_NO_EFFECT')
        derived['scenarios'] = scenarios
    elif mode == 'opinion-quant':
        allowed.update(('comment_artifact', 'sample_size', 'median_id'))
        views = [a for a in report['artifacts'] if a['artifact_id'] == supplied.get('comment_artifact')
                 and a['need'] == 'comments' and a['url'] == source(bound[0])['url']]
        require(len(views) == 1, 'COMMENT_ARTIFACT_REQUIRED')
        ref = next(a for a in flow['artifacts'] if a['id'] == views[0]['artifact_id'])
        rows = json.loads(checked(task, ref['original']))['rows']
        require(type(supplied.get('sample_size')) is int and supplied['sample_size'] == len(rows)
                and len(rows) >= 3 and len({str(row['id']) for row in rows}) == len(rows), 'COMMENT_SAMPLE_INVALID')
        require(all(type(row.get('likes')) is int and 0 <= row['likes'] <= 10**12 for row in rows), 'COMMENT_LIKES_REQUIRED')
        ordered = sorted(rows, key=lambda row: (row['likes'], str(row['id'])))
        median = ordered[(len(rows)-1)//2]
        require(supplied.get('median_id') == str(median['id']) and median['text'].strip() in body,
                'MEDIAN_COMMENT_NOT_IN_ARTICLE')
        derived.update(scope='sample-only', count=len(rows), median_likes=median['likes'],
                       likes_sum=sum(row['likes'] for row in rows), unique_texts=len({row['text'].strip() for row in rows}))
    require(set(supplied) == allowed, 'MODE_EVIDENCE_FIELDS_INVALID')
    return {'policy': POLICY, 'mode': mode, 'bindings': supplied, 'derived': derived,
            'source_hashes': {s['id']:s['sha256'] for s in sources}, 'scope': 'evidence-binding-not-tool-execution'}


def review_claims(packet):
    return [{'claim_id':c['id'], 'source_id':c['source_id'], 'text':c['text'], 'quote':c['quote']}
            for c in packet['claims']]


def check_opinion(packet, audit):
    rows = audit.get('claim_checks')
    expected = {c['id']: c for c in packet['claims']}
    require(isinstance(rows, list) and len(rows) == len(expected), 'REVIEW_CLAIMS_INCOMPLETE')
    reasons = set()
    for row in rows:
        require(isinstance(row, dict) and set(row) == {'claim_id','source_id','quote','assessment'}, 'REVIEW_CLAIM_INVALID')
        cid = row['claim_id']
        require(isinstance(cid,str) and cid in expected, 'REVIEW_CLAIM_DUPLICATE_OR_UNKNOWN')
        claim = expected.pop(cid)
        require(row['source_id'] == claim['source_id'] and row['quote'] == claim['quote'], 'REVIEW_QUOTE_MISMATCH')
        reason = text(row['assessment'], 'REVIEW_ASSESSMENT_REQUIRED', 8, 1000).casefold()
        require(reason not in reasons and reason not in (claim['text'].casefold(), claim['quote'].casefold()),
                'REVIEW_ASSESSMENT_REPEATED')
        reasons.add(reason)
    return digest(encode(rows))


def _validate_references(article, body, sources):
    # The editorial exporter preserves explicit S-keys. Do not let a bibliography point
    # to a different document than the one archived and independently rechecked.
    refs = {}
    for line in article[len(body):].splitlines():
        match = re.match(r'^\s*(?:[-*+]\s+)?\[(S\d+)\]\s+(.+)$', line)
        if not match:
            require(not re.search(r'\[S\d+\]|https?://', line), 'REFERENCE_FORMAT_INVALID')
            continue
        sid, entry = match.groups()
        links = re.findall(r'https?://[^\s<>]+', entry)
        require(sid not in refs and len(links) == 1, 'REFERENCE_FORMAT_INVALID:' + sid)
        refs[sid] = links[0]
    expected = {s['id']: s['url'] for s in sources}
    require(refs == expected, 'REFERENCE_BINDING_MISMATCH')


def evaluate(task, flow, article, packet):
    """Require actual archived support, not a successful process or an empty audit."""
    verify_rules(task, flow)
    report = _verified_coverage(task, flow)
    doc = json.loads((task / 'research-state.json').read_bytes())
    body = grounding.strip_reference_section(article)
    sents = grounding.split_sentences(body)
    sentences_by_id = defaultdict(list)
    for sent in sents:
        normalized = ' '.join(sent.split())
        for sid in grounding.extract_citations(sent):
            sentences_by_id[sid].append(normalized)
    cited = set(sentences_by_id)
    require(len(cited) >= 2, 'AT_LEAST_TWO_CITED_SOURCES_REQUIRED')
    ids = sorted(cited)
    require(cited <= flow['sources'].keys(), 'UNREGISTERED_CITATION')
    exploratory = {entry['source_id'] for entry in report.get('exploration', {}).get('candidates', [])}
    require(not cited.intersection(exploratory), 'CITATION_REQUIRES_PROMOTION')
    sources = [flow['sources'][sid] for sid in ids]
    require(len({s['origin_family'] for s in sources}) >= 2 and len({s['text_sha256'] for s in sources}) == len(ids),
            'DISTINCT_ORIGINS_AND_CONTENT_REQUIRED')
    require('web' in {s['channel'] for s in sources} and any(s['channel'] != 'web' for s in sources), 'CITED_CHANNELS_MISSING')
    require(any(b['round'] == flow['round'] and len({flow['sources'][i]['channel']
                for i in b['source_ids'] if i in ids}) >= 2 and any(
                i in cited and flow['sources'][i]['channel'] == 'web' for i in b['source_ids'])
                for b in flow['batches']),
            'CURRENT_ROUND_EVIDENCE_MISSING')
    active = {a.get('source_id') for a in report['evidence'] if a.get('need') == 'body'}
    require(cited <= active, 'SUPERSEDED_CITATION_REGROUND')
    @lru_cache(maxsize=MAX_BATCH)
    def source_text(sid):
        return ' '.join(public.extract_text(checked(task, flow['sources'][sid])).split())

    _validate_references(article, body, sources)
    limitations = text(packet.get('limitations'), 'LIMITATIONS_REQUIRED', 6)
    require(limitations in ' '.join(body.split()), 'LIMITATIONS_NOT_IN_ARTICLE')
    hypotheses = packet.get('hypotheses')
    require(isinstance(hypotheses, list) and 3 <= len(hypotheses) <= 5, 'HYPOTHESES_REQUIRED')
    matrix = {'schema': 'research-ach-v1', 'question': doc['task']['question'], 'hypotheses': [],
              'matrix': {}, 'calibrations': {}, 'evidence': []}
    for i, hyp in enumerate(hypotheses, 1):
        hid = f'H{i}'
        require(isinstance(hyp, dict), 'HYPOTHESIS_INVALID')
        matrix['hypotheses'].append({'id': hid, 'text': text(hyp.get('text'), 'HYPOTHESIS_INVALID', 3)})
        matrix['calibrations'][hid] = {'falsification': text(hyp.get('falsification'), 'FALSIFICATION_REQUIRED', 4)}
    require(len({h['text'].casefold() for h in matrix['hypotheses']}) == len(hypotheses), 'DUPLICATE_HYPOTHESIS')
    claims = packet.get('claims')
    require(isinstance(claims, list) and len(claims) >= 2, 'CLAIMS_REQUIRED')
    statements_by_id = defaultdict(list)
    records = []
    for i, claim in enumerate(claims, 1):
        require(isinstance(claim, dict), 'CLAIM_INVALID')
        sid = claim.get('source_id')
        require(sid in cited, 'UNCITED_EVIDENCE')
        quote = text(claim.get('quote'), 'QUOTE_REQUIRED', 6, 1000)
        statement = text(claim.get('text'), 'CLAIM_TEXT_REQUIRED', 4)
        require(quote in source_text(sid), 'QUOTE_NOT_IN_SOURCE:' + sid)
        statements_by_id[sid].append(statement)
        require(any(statement in sent for sent in sentences_by_id[sid]),
                'CLAIM_NOT_AT_CITATION:' + sid)
        ratings = claim.get('ratings')
        require(isinstance(ratings, list) and len(ratings) == len(hypotheses) and all(r in ach.RATINGS for r in ratings),
                'ACH_RATINGS_INVALID')
        eid = f'E{i}'
        matrix['evidence'].append({'id': eid, 'text': quote, 'source_id': sid})
        matrix['matrix'][eid] = {f'H{n}': {'rating': r} for n, r in enumerate(ratings, 1)}
        records.append({'id': f'C{i}', 'text': statement, 'source_id': sid, 'quote': quote,
                        'evidence': [{'source_id': sid, 'quote': quote, 'reviewed': True}]})
    require({r['source_id'] for r in records} == set(ids), 'CITATION_WITHOUT_VERIFIED_QUOTE')
    source_text.cache_clear()
    for sid, sentences in sentences_by_id.items():
        for sentence in sentences:
            require(any(statement in sentence for statement in statements_by_id[sid]),
                    'UNMAPPED_CITED_SENTENCE:' + sid)
    require(len({r['quote'].casefold() for r in records}) >= 2, 'DUPLICATE_QUOTES')
    result = ach.evaluate_ach(matrix)
    require(result['summary']['diagnostic_evidence_count'] and any(
        c['rating'] in ('inconsistent', 'strongly_inconsistent') for row in matrix['matrix'].values() for c in row.values()),
        'ACH_COUNTEREVIDENCE_MISSING')
    calc_result = _calculation(packet, records, flow['mode'])
    resolutions = packet.get('resolutions', [])
    require(isinstance(resolutions, list) and len(resolutions) == len(flow['pending']), 'RESOLUTIONS_REQUIRED')
    known = {q for r in flow['history'] for q in r['quotes']}
    old_sources = {v for r in flow['history'] for v in r['content_hashes']}
    used_edges = set()
    for f in flow['pending']:
        matches = [x for x in resolutions if isinstance(x, dict) and x.get('id') == f['id']]
        require(len(matches) == 1, 'RESOLUTION_MISSING:' + f['id'])
        row = matches[0]
        sid = row.get('source_id')
        require(sid in cited and flow['sources'][sid]['round'] == flow['round'], 'NEW_SOURCE_REQUIRED:' + f['id'])
        require(flow['sources'][sid]['text_sha256'] not in old_sources and any(
            c['source_id'] == sid and c['quote'].casefold() not in known for c in records), 'NO_NEW_EVIDENCE:' + f['id'])
        require(row.get('action') in ('corrected', 'withdrawn', 'refuted'), 'RESOLUTION_ACTION_INVALID')
        text(row.get('rationale'), 'RESOLUTION_RATIONALE_REQUIRED', 8)
        locator = text(row.get('locator'), 'RESOLUTION_LOCATOR_REQUIRED', 4)
        candidates = [c for c in records if c['source_id'] == sid and c['quote'].casefold() not in known
                      and any(locator in sent and c['text'] in sent for sent in sentences_by_id[sid])]
        require(candidates, 'RESOLUTION_NOT_IN_ARTICLE')
        edge = (sid, candidates[0]['quote'].casefold())
        require(edge not in used_edges, 'REPEATED_RESOLUTION_EVIDENCE')
        used_edges.add(edge)
    require(not flow['pending'] or digest(article.encode()) not in {r['article_sha256'] for r in flow['history']},
            'REVISED_MANUSCRIPT_REQUIRED')
    mode_check = mode_receipt(task, flow, packet, records, sources, report, body, calc_result)
    # Exploratory hits cannot reset the information gain counter or enter the ledger.
    formal = {i for i, row in flow['sources'].items() if row.get('purpose') != 'exploratory'}
    formal.update(i for event in flow.get('promotions', []) for i in event['source_ids'])
    actions = []
    for b in flow['batches']:
        evidence_ids = [i for i in b['source_ids'] if i in formal]
        if evidence_ids:
            actions.append({'id': b['id'], 'kind': 'fetch', 'status': 'completed', 'result_source_ids': evidence_ids})
    # The shared gain engine accepts search/read actions. Its unit here is the controller's
    # verified body read, not an upstream query. Never count discovery hits as new facts.
    reads = [{**a, 'kind': 'read'} for a in actions]
    metrics = gain.compute_info_gain({'sources': [row for i, row in flow['sources'].items() if i in formal],
                                      'claims': records, 'actions': reads})
    doc['discovery'] = [{'id': q['id'], 'origin': q['origin'], 'sha256': q['sha256']} for q in flow.get('searches', [])]
    doc['excluded_candidates'] = flow.get('excluded', {})
    require(not metrics['stagnant'], 'PIVOT_REQUIRED_NO_INFORMATION_GAIN')
    doc.update(claims=records, sources=[{**s, 'purpose': 'required', 'local_path': str(task / 'receipts/workbench' / s['file'])} for s in sources],
               actions=actions, open_gaps=flow['pending'])
    ledger(task, flow, doc)
    frozen = {'mode_check': mode_check, 'revision': flow['revision'], 'round': flow['round'], 'article_sha256': digest(article.encode()),
              'ledger_sha256': flow['ledger_sha256'], 'rules_sha256': flow['rules']['sha256'], 'matrix': matrix,
              'coverage': report, 'claims': records, 'sources': sources, 'resolutions': resolutions, 'gain': metrics, 'ach': result,
              'calculation': calc_result, 'limitations': limitations, 'generated_at': now()}
    flow['packet'] = archive(task, encode(frozen))
    flow['packet_sha256'] = flow['packet']['sha256']
    flow['analysis'] = {'mode_check_sha256': digest(encode(mode_check)), 'derived': mode_check['derived'],
                        'coverage_sha256': report['sha256'], 'top_hypotheses': result['top_hypotheses'], 'diagnostic_evidence': result['summary']['diagnostic_evidence_count'],
                        'information_gain': metrics['totals'], 'cited_sources': len(ids), 'calculation': calc_result}
    save(flow)
    return frozen



def verify_history(task, flow):
    for row in flow['history']:
        audit = task / 'receipts' / ('red-team-audit-r' + row['audit_round'][1:] + '.json')
        require(audit.is_file() and digest(audit.read_bytes()) == row['audit_sha256'], 'AUDIT_HISTORY_CHANGED')
        original = gateway._home() / 'workbench-audits' / (flow['task_id'] + '-' + row['audit_round'] + '-' + row['ticket_id'] + '.json')
        require(original.is_file() and digest(original.read_bytes()) == row['audit_sha256'], 'AUDIT_HISTORY_CHANGED')
        old_packet = json.loads(checked(task, row['packet']))
        for artifact in old_packet.get('coverage', {}).get('artifacts', []):
            record = next((r for r in flow.get('artifacts', []) if r['id'] == artifact['artifact_id']), None)
            require(record is not None, 'ARTIFACT_HISTORY_MISSING')
            checked(task, record['original'])
            checked(task, record['receipt'])
        for old in old_packet['sources']:
            checked(task, old)
        for old in row['fresh']['sources']:
            checked(task, old)
    for ref in flow['rereads']:
        checked(task, ref)


def frozen_packet(task, flow):
    verify_rules(task, flow)
    verify_history(task, flow)
    require(flow.get('packet') and flow.get('grounding'), 'GROUNDING_AND_EVIDENCE_REQUIRED')
    packet = json.loads(checked(task, flow['packet']))
    require(flow['packet_sha256'] == flow['packet']['sha256'] and packet['round'] == flow['round']
            and packet['revision'] == flow['revision'] and packet['rules_sha256'] == flow['rules']['sha256']
            and packet['ledger_sha256'] == flow['ledger_sha256'], 'PACKET_BINDING_CHANGED')
    report = _verified_coverage(task, flow)
    require(packet.get('coverage') == report and flow['analysis'].get('coverage_sha256') == report['sha256'],
            'COVERAGE_CHANGED_REGROUND')
    rev = flow['revision']
    article = task / 'manuscript/drafts' / rev / 'article.md'
    require(article.resolve() == article and digest(article.read_bytes()) == packet['article_sha256'], 'ARTICLE_CHANGED')
    receipt = task / 'receipts' / f'grounding-{rev}.json'
    require(receipt.is_file() and digest(receipt.read_bytes()) == flow['grounding'], 'GROUNDING_CHANGED')
    for source in packet['sources']:
        checked(task, source)
    check = packet.get('mode_check')
    require(isinstance(check,dict) and check.get('policy') == POLICY and check.get('mode') == flow['mode']
            and digest(encode(check)) == flow['analysis'].get('mode_check_sha256'), 'MODE_POLICY_CHANGED_REGROUND')
    return packet


def ensure_ticket(task, flow, ticket):
    require(flow['phase'] == 'review' and flow.get('ticket') == ticket['ticket_id'] and
            flow.get('ticket_hash') == digest(encode(ticket)) and flow['revision'] == ticket['revision']
            and ticket['packet_sha256'] == flow['packet_sha256'], 'TICKET_SUPERSEDED_OR_CHANGED')
    prompt = task / 'receipts' / f"workbench-prompt-{ticket['round']}-{ticket['ticket_id']}.md"
    require(prompt.is_file() and prompt.resolve() == prompt and digest(prompt.read_bytes()) == ticket['prompt_sha256']
            == digest((ticket['prompt'] + chr(10)).encode()), 'REVIEW_PROMPT_CHANGED')
    return frozen_packet(task, flow)


def fresh_read(task, flow, ticket):
    packet = ensure_ticket(task, flow, ticket)
    sid = ticket['reviewer_session_id']
    require(flow.get('session') == sid, 'SESSION_ID_MISMATCH')
    claims_by_id = defaultdict(list)
    for claim in packet['claims']:
        claims_by_id[claim['source_id']].append(claim)
    if 'fresh' not in flow:
        require(not set(stop_urls(flow)).intersection(s['url'] for s in packet['sources']), 'SOURCE_ACCESS_STOP')
        rows, failures, details = [], [], []
        destinations = {s['id']: s.get('transport', {}).get('final_url', s['url']) for s in packet['sources']}
        matches = defaultdict(set)
        for evidence in packet['coverage']['evidence']:
            if evidence.get('scope') == 'public-response-match':
                matches[evidence['url']].add(evidence['sha256'])
        from research_monitor import event
        for meta, raw, visible in _fetch_windows([{k: s[k] for k in ('id', 'url')} for s in packet['sources']]):
            event(flow['task_id'], 'refetch', meta['id'] + ' · ' + meta.get('reason', 'HTTP 200'))
            if raw is None:
                if meta.get('reason') in HARD_STOPS:
                    flow.setdefault('refetch_stops', []).append(meta['url'])
                details.append(meta)
                failures.append('REFETCH_FAILED:' + meta['id'])
                continue
            if meta.get('transport', {}).get('final_url', meta['url']) != destinations[meta['id']]:
                failures.append('REFETCH_DESTINATION_CHANGED:' + meta['id'])
            if meta['url'] in matches and matches[meta['url']] != {digest(raw)}:
                failures.append('REFETCH_ARTIFACT_CHANGED:' + meta['id'])
            quotes = [c['quote'] for c in claims_by_id[meta['id']]]
            if not all(q in visible for q in quotes):
                failures.append('REFETCH_QUOTE_CHANGED:' + meta['id'])
            rows.append({**meta, **archive(task, raw), 'http_status': 200})
        if len({row['text_sha256'] for row in rows}) != len(rows):
            failures.append('REFETCH_DUPLICATE_CONTENT')
        flow['refetch_errors'] = failures
        attempt = {'ticket_id': ticket['ticket_id'], 'session': sid, 'revision': flow['revision'],
                   'sources': rows, 'errors': failures, 'failed_attempts': details, 'completed_at': now()}
        flow.setdefault('refetch_attempts', []).append(archive(task, encode(attempt)))
        if not failures:
            flow['fresh'] = attempt
        save(flow)
        if failures:
            raise Blocked(failures[0])
    fresh = verify_fresh(task, flow)
    evidence = []
    for ref in fresh['sources']:
        body = ' '.join(public.extract_text(checked(task, ref)).split())
        excerpts = []
        for c in claims_by_id[ref['id']]:
            at = body.index(c['quote'])
            excerpts.append({'quote': c['quote'], 'context': body[max(0, at-250):at+len(c['quote'])+250]})
        evidence.append({k: ref[k] for k in ('id', 'url', 'retrieved_at', 'sha256', 'bytes')} | {'excerpts': excerpts})
    return evidence


def verify_fresh(task, flow):
    fresh = flow.get('fresh')
    require(fresh and fresh['session'] == flow['session'] and fresh['ticket_id'] == flow['ticket']
            and fresh['revision'] == flow['revision'] and not fresh['errors'], 'REVIEW_READ_AND_REFETCH_REQUIRED')
    require(checked(task, flow['refetch_attempts'][-1]) == encode(fresh), 'FRESH_RECEIPT_CHANGED')
    for row in fresh['sources']:
        checked(task, row)
    return fresh


def blind_checks(packet):
    # Do not expose earlier findings, their authors or lead rationales to a fresh reviewer.
    return [{'id': f'Q{i}', 'source_id': row['source_id'], 'locator': row['locator']}
            for i, row in enumerate(packet['resolutions'], 1)]


def confirmed(packet, audit, pending):
    expected = [c['id'] for c in blind_checks(packet)]
    ids = audit.get('verified_checks', [])
    require(isinstance(ids, list) and all(isinstance(i, str) for i in ids)
            and len(set(ids)) == len(ids) and set(ids) <= set(expected), 'INVALID_REVIEW_CHECKS')
    if not pending and audit.get('verdict') == 'pass':
        require(set(expected) == set(ids), 'REVIEW_CHECKS_INCOMPLETE')
    return [packet['resolutions'][i]['id'] for i, key in enumerate(expected) if key in ids]


def findings_for_next(findings, verdict, summary_text):
    pending = []
    for n, item in enumerate(findings, 1):
        if item['severity'] == 'VERIFIED':
            continue
        fid = item.get('id', f'F{n}')
        require(isinstance(fid, str) and re.fullmatch(r'[A-Za-z0-9_.:-]{1,64}', fid), 'FINDING_ID_INVALID')
        require(not any(row['id'] == fid for row in pending), 'DUPLICATE_FINDING_ID')
        claim = item.get('claim') or item.get('description') or item.get('finding')
        pending.append({'id': fid, 'severity': item['severity'], 'claim': text(claim, 'FINDING_TEXT_INVALID'),
                        'required_fix': text(item.get('required_fix') or claim, 'FINDING_FIX_INVALID')})
    if not pending and verdict != 'pass':
        pending.append({'id': 'REVIEW', 'severity': 'MODERATE', 'claim': summary_text, 'required_fix': summary_text})
    return pending


def after_review(task, flow, ticket, pending):
    packet = json.loads(checked(task, flow['packet']))
    flow['history'].append({'ticket_id': flow['ticket'], 'revision': flow['revision'], 'audit_round': ticket['round'],
                            'session': flow['session'], 'audit_sha256': ticket['audit_sha256'], 'verdict': ticket['verdict'],
                            'article_sha256': packet['article_sha256'], 'packet': flow['packet'], 'fresh': flow['fresh'],
                            'quotes': [c['quote'].casefold() for c in packet['claims']],
                            'content_hashes': [s['text_sha256'] for s in packet['sources']], 'findings': pending})
    flow['sessions'].append(flow['session'])
    if pending:
        # Preserve old unresolved items when a subsequent review also fails.
        open_ids = {f['id'] for f in flow['pending']}
        for item in pending:
            while item['id'] in open_ids:
                item['id'] = ticket['round'] + ':' + item['id']
            open_ids.add(item['id'])
        pending = flow['pending'] + pending
    flow['pending'] = pending
    if not pending and ticket['verdict'] == 'pass':
        # Keep the frozen evidence binding; post-audit reread is a separate receipt.
        receipt = gate.make_reread_receipt(round_id='R' + str(flow['round'] + 1))
        require(receipt['roles'] and receipt['skill_sha256'] == gate.sha256_file(gate.DEFAULT_SKILL), 'RULES_CHANGED')
        flow['post_review_rules'] = archive(task, encode(receipt))
        flow['rereads'].append(flow['post_review_rules'])
        flow.update(phase='approved', audit_sha256=ticket['audit_sha256'])
        save(flow)
        return
    invalidate(flow)
    flow['round'] += 1
    reread(task, flow)
    save(flow)
    # A first actual investigation, not merely a reminder. Unchanged results are not a resolution.
    sources = [{k: v[k] for k in ('title', 'url', 'channel')} for v in packet['sources']]
    if gateway._policy_allow('workbench_investigate')[0]:
        # A single logical batch preserves channel validation across bounded fetch windows.
        outcome = collect(task, flow, {'sources': sources, 'objective': 'Recheck sources for ' + ', '.join(
            f['id'] for f in pending)[:1600]}, automatic=True)
        for issue in pending:
            if not outcome.get('batch'):
                issue['investigation_status'] = 'investigation_blocked'
                continue
            issue.update(investigation_batch=outcome['batch']['id'],
                         inspected_source_ids=outcome['batch']['source_ids'],
                         investigation_status='needs_new_evidence' if outcome['ok'] else 'refetch_incomplete')
    else:
        for issue in pending:
            issue['investigation_status'] = 'investigation_policy_denied'
    save(flow)


def check_delivery(task, flow, seal):
    require(not flow['pending'] and flow['phase'] in ('approved', 'delivered'), 'CURRENT_REVIEW_NOT_APPROVED')
    require(flow['ticket'] == seal['ticket_id'] and flow['audit_sha256'] == seal['audit_sha256']
            and flow['packet_sha256'] == seal.get('packet_sha256') and flow['session'] == seal['reviewer_session_id']
            and flow['grounding'] == seal.get('grounding_receipt_sha256'), 'SEAL_ROUND_MISMATCH')
    packet = frozen_packet(task, flow)
    history = flow['history']
    require(history and history[-1]['ticket_id'] == flow['ticket'] and history[-1]['verdict'] == 'pass'
            and len({row['session'] for row in history}) == len(history), 'REVIEW_HISTORY_INVALID')
    latest = history[-1]
    audit = json.loads((task / 'receipts' / ('red-team-audit-r' + latest['audit_round'][1:] + '.json')).read_bytes())
    prompt = task / 'receipts' / f"workbench-prompt-{latest['audit_round']}-{flow['ticket']}.md"
    require(prompt.is_file() and prompt.resolve() == prompt and digest(prompt.read_bytes()) == audit['review_context']['prompt_sha256'],
            'REVIEW_PROMPT_CHANGED')
    require(audit['review_context']['subagent_session_id'] == flow['session'] and audit['verdict'] == 'pass'
            and check_opinion(packet, audit) == seal.get('claim_checks_sha256')
            and seal.get('mode_check_sha256') == digest(encode(packet['mode_check'])), 'REVIEW_EVIDENCE_MISMATCH')
    fresh = verify_fresh(task, flow)
    require(digest(encode(fresh)) == seal['fresh_sha256'], 'REFETCH_BINDING_INVALID')
    if flow['phase'] == 'delivered':
        require(flow['bundle'].get('revision') == flow['revision'], 'BUNDLE_REVISION_CHANGED')
        require(validate_bundle(task, flow['ticket'], seal['article_sha256'], flow['bundle']), 'DELIVERY_BUNDLE_CHANGED')
