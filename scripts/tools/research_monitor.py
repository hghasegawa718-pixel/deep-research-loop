"""Read-only projection and diagnostic events. These never confer authorization."""
from collections import defaultdict, deque
from contextlib import contextmanager
import hmac
import json
import threading
import time

import research_rounds as rounds

_lock = threading.Lock()


def event(tid, kind, detail):
    # Single writer per task, including concurrent search workers within that writer.
    try:
        path = rounds.store(tid)
        if not path.is_file():
            return
        with _lock:
            item = dict(task_id=tid, at=rounds.now(), kind=kind, detail=str(detail)[:500])
            item['sig'] = rounds.gateway._lease_sign(rounds.encode(item))
            with path.with_suffix('.events').open('ab') as stream:
                stream.write(rounds.encode(item) + b'\n')
    except (OSError, ValueError):
        pass  # A dropped progress event must not invalidate a successful substantive operation.


@contextmanager
def operation(tid, name):
    result = {}
    if name == 'status':
        yield result
        return
    start = time.monotonic()
    name = 'review_bind' if name == '_bind' else name.removeprefix('op_')
    event(tid, name + '.start', '开始')
    try:
        yield result
    finally:
        data = result.get('value', {})
        ok = data.get('ok')
        details = [str(data[k]) for k in ('source_id','revision','verdict','phase') if data.get(k)]
        if data.get('promoted'):
            details.append('转正 ' + '、'.join(data['promoted']))
        if not ok:
            details.append(str((data.get('errors') or ['未完成'])[0]).split(':')[0])
        details.append(f'{time.monotonic()-start:.2f}s')
        event(tid, name + ('.end' if ok else '.failed'), ' · '.join(details))


def events(tid):
    path = rounds.store(tid).with_suffix('.events')
    if not path.is_file():
        return []
    out = []
    with path.open('rb') as stream:
        for line in deque(stream, maxlen=500):
            try:
                row = json.loads(line)
                sig = row.pop('sig')
                if row.pop('task_id') == tid and hmac.compare_digest(sig, rounds.gateway._lease_sign(
                        rounds.encode(dict(row, task_id=tid)))):
                    out.append(row)
            except (ValueError, TypeError, KeyError, AttributeError):
                continue
    return out


def _project_searches(flow, selected, failed):
    searches = []
    for search in flow.get('searches', []):
        candidates = []
        for candidate in search['candidates']:
            cid = candidate['id']
            decision, reason = 'pending', ''
            if cid in flow.get('excluded', {}):
                decision, reason = 'excluded', flow['excluded'][cid]
            elif selected[cid]:
                decision, reason = 'selected', selected[cid][0][1]
            elif cid in failed:
                decision, reason = 'failed', failed[cid]
            candidates.append({**candidate, 'decision': decision, 'reason': reason,
                               'source_ids': [s[0] for s in selected[cid]]})
        attempts = [{k:v for k,v in a.items() if k not in ('results','endpoint')} for a in search['attempts']]
        searches.append({**search, 'candidates': candidates, 'attempts': attempts})
    return searches


def _reviews(task, flow):
    reviews = []
    for audit in flow['history']:
        previous = json.loads(rounds.checked(task, audit['packet']))
        resolutions = [{k:r[k] for k in ('id','action','source_id','rationale')} for r in previous['resolutions']]
        reviews.append(dict(round=audit['audit_round'], revision=audit['revision'], verdict=audit['verdict'],
                            bound=bool(audit.get('session')), refetched=len(audit['fresh']['sources']),
                            findings=audit['findings'], resolutions=resolutions))
    if flow['phase'] == 'review':
        reviews.append(dict(round='R'+str(flow['round']), revision=flow['revision'], verdict='pending',
                            bound=bool(flow.get('session')), refetched=len(flow.get('fresh', {}).get('sources', [])),
                            findings=[], resolutions=[]))
    return reviews


def project(task, flow, sealed):
    # No ticket, arbitrary file, session id, key material, private prompt or manuscript endpoint.
    report = rounds.coverage(task, flow)
    packet = json.loads(rounds.checked(task, flow['packet'])) if flow.get('packet') else {}
    active = {e['source_id'] for e in report['evidence'] if e['need'] == 'body'}
    leads = {e['source_id'] for e in report.get('exploration', {}).get('candidates', [])}
    fresh = {e['id'] for e in flow.get('fresh', {}).get('sources', [])}
    claims = defaultdict(list)
    for row in packet.get('claims', []):
        claims[row['source_id']].append({k:row[k] for k in ('id','text','quote')})
    selected, failed = defaultdict(list), {}
    sources, failures = [], []
    for batch in flow['batches']:
        for a in batch['attempts']:
            ids = a.get('candidate_ids', [])
            if not a.get('id'):
                failures.append(dict(url=a['url'], reason=a.get('reason','UNKNOWN'), purpose=a.get('purpose','required')))
                for cid in ids:
                    failed[cid] = a.get('reason','UNKNOWN')
                continue
            sid = a['id']
            for cid in ids:
                selected[cid].append((sid, batch['objective']))
            sources.append(dict(id=sid, title=a['title'], url=a['url'], channel=a['channel'],
                                purpose='required' if sid in active else 'exploratory' if sid in leads else 'superseded',
                                final_url=a.get('transport',{}).get('final_url', a['url']), sha256=a['sha256'],
                                retrieved_at=a['retrieved_at'], batch=batch['id'], round=batch['round'],
                                search_ids=sorted({c.split('.')[0] for c in ids}), claims=claims[sid], reread=sid in fresh))
    question = json.loads((task / 'research-state.json').read_bytes())['task']['question']
    return {**{k:flow[k] for k in ('task_id','mode','phase','round','revision','pending')},
            'question':question, 'searches':_project_searches(flow, selected, failed), 'events':events(flow['task_id']),
            'sources':sources, 'gaps':report['gaps'], 'failures':failures, 'stops':rounds.stop_urls(flow),
            'reviews':_reviews(task, flow), 'analysis':flow.get('analysis', {}), 'sealed':sealed,
            'refetch_errors':flow.get('refetch_errors', []), 'search_stops':flow.get('search_stops', [])}
