"""Controller-owned evidence rounds. No worker-provided files, timestamps or fetch receipts."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import hmac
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
MAX_CITED = 12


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
    raw = path.read_bytes()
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
    flow = {'schema': 'drl-rounds-v1', 'task_id': task_id, 'root': str(task), 'mode': mode,
            'phase': 'collect', 'round': 0, 'revision': revision, 'sources': {}, 'batches': [],
            'history': [], 'pending': [], 'sessions': [], 'rereads': [], 'ticket': None,
            'ledger_sha256': digest((task / 'research-state.json').read_bytes())}
    reread(task, flow)
    save(flow)
    return summary(flow)


def summary(flow):
    return {'phase': flow['phase'], 'research_round': flow['round'], 'mode': flow['mode'],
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
    try:
        raw = public.fetch_public(source['url'])
        visible = ' '.join(public.extract_text(raw).split())
        require(len(visible) >= 20, 'SOURCE_EMPTY')
        return {**result, 'retrieved_at': now(), 'text_sha256': digest(visible.encode())}, raw, visible
    except (OSError, ValueError, UnicodeError, TimeoutError) as exc:
        return {**result, 'retrieved_at': now(), 'error': type(exc).__name__}, None, ''


def _parallel(rows):
    with ThreadPoolExecutor(max_workers=min(4, len(rows))) as pool:
        return list(pool.map(_fetch, rows))


def collect(task, flow, plan, *, automatic=False):
    require(flow['phase'] in ('collect', 'draft', 'grounded', 'reinvestigate'), 'ROUND_NOT_COLLECTING')
    verify_rules(task, flow)
    entries = plan.get('sources')
    require(isinstance(entries, list) and 2 <= len(entries) <= (MAX_CITED if automatic else MAX_BATCH), 'SOURCE_BATCH_SIZE')
    rows = []
    for item in entries:
        require(isinstance(item, dict) and set(item) == {'url', 'title', 'channel'}, 'SOURCE_FIELDS_INVALID')
        channel = item['channel']
        require(channel in ('web', 'primary', 'platform'), 'SOURCE_CHANNEL_INVALID')
        rows.append({'title': text(item['title'], 'SOURCE_TITLE_INVALID', maximum=250),
                     'url': public.validate_url(item['url']), 'channel': channel})
    require(len({r['url'] for r in rows}) == len(rows), 'DUPLICATE_SOURCE_URL')
    require('web' in {r['channel'] for r in rows} and any(r['channel'] != 'web' for r in rows), 'PARALLEL_CHANNELS_REQUIRED')
    objective = text(plan.get('objective'), 'INVESTIGATION_OBJECTIVE_REQUIRED', 4)
    require(len(flow['sources']) + len(rows) <= 500, 'CASE_SOURCE_LIMIT')
    outputs = _parallel(rows)
    invalidate(flow)
    batch = {'id': 'B' + str(len(flow['batches']) + 1), 'round': flow['round'], 'objective': objective,
             'automatic': automatic, 'attempts': [], 'source_ids': []}
    previews = []
    for item, raw, visible in outputs:
        if raw is not None:
            sid = f"S{len(flow['sources']) + 1:03d}"
            item.update(archive(task, raw), id=sid, round=flow['round'], access='opened', content='valid',
                        origin_family=urlsplit(item['url']).hostname, fact_key=item['text_sha256'])
            flow['sources'][sid] = item
            batch['source_ids'].append(sid)
            previews.append({'id': sid, 'url': item['url'], 'text': visible[:4000], 'characters': len(visible)})
        batch['attempts'].append(item)
    flow['batches'].append(batch)
    save(flow)
    ok = len(previews) == len(rows)
    return {'ok': ok, 'errors': [] if ok else ['FETCH_INCOMPLETE'], 'batch': batch, 'previews': previews,
            'phase': flow['phase'], 'pending_findings': flow['pending']}


def page(task, flow, source_id, offset):
    verify_rules(task, flow)
    require(source_id in flow['sources'] and re.fullmatch(r'\d{1,7}', offset), 'SOURCE_PAGE_INVALID')
    body = ' '.join(public.extract_text(checked(task, flow['sources'][source_id])).split())
    i = int(offset)
    return {'ok': True, 'source_id': source_id, 'url': flow['sources'][source_id]['url'],
            'text': body[i:i+8000], 'characters': len(body),
            'next_offset': str(i+8000) if i+8000 < len(body) else None}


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
        require(any(c['source_id'] == item.get('source_id') and re.search(
            r'(?<![\d.])' + re.escape(str(value)) + r'(?![\d.])', c['quote'].replace(',', '')) for c in claims),
            'CALCULATION_INPUT_NOT_IN_QUOTE')
        values[name] = float(value)
    expr = text(spec.get('expression'), 'CALCULATION_EXPRESSION_REQUIRED', maximum=250)
    require(all(re.search(r'\b' + name + r'\b', expr) for name in values), 'UNUSED_CALCULATION_INPUT')
    require('**' not in expr and len(expr) <= 128, 'CALCULATION_EXPRESSION_INVALID')
    result = calc.safe_eval_expr(expr, values)
    require(math.isfinite(result), 'CALCULATION_RESULT_INVALID')
    return {'expression': expr, 'inputs': spec['inputs'], 'result': result}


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
    doc = json.loads((task / 'research-state.json').read_bytes())
    body = grounding.strip_reference_section(article)
    sents = grounding.split_sentences(body)
    ids = sorted({sid for sent in sents for sid in grounding.extract_citations(sent)})
    require(2 <= len(ids) <= MAX_CITED, 'TWO_TO_TWELVE_CITED_SOURCES_REQUIRED')
    require(set(ids) <= flow['sources'].keys(), 'UNREGISTERED_CITATION')
    sources = [flow['sources'][sid] for sid in ids]
    require(len({s['origin_family'] for s in sources}) >= 2 and len({s['text_sha256'] for s in sources}) == len(ids),
            'DISTINCT_ORIGINS_AND_CONTENT_REQUIRED')
    require('web' in {s['channel'] for s in sources} and any(s['channel'] != 'web' for s in sources), 'CITED_CHANNELS_MISSING')
    require(any(b['round'] == flow['round'] and len({flow['sources'][i]['channel']
                for i in b['source_ids'] if i in ids}) >= 2 and any(
                i in ids and flow['sources'][i]['channel'] == 'web' for i in b['source_ids'])
                for b in flow['batches']),
            'CURRENT_ROUND_EVIDENCE_MISSING')
    visible = {s['id']: ' '.join(public.extract_text(checked(task, s)).split()) for s in sources}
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
    require(isinstance(claims, list) and 2 <= len(claims) <= 100, 'CLAIMS_REQUIRED')
    records = []
    for i, claim in enumerate(claims, 1):
        require(isinstance(claim, dict), 'CLAIM_INVALID')
        sid = claim.get('source_id')
        require(sid in ids, 'UNCITED_EVIDENCE')
        quote = text(claim.get('quote'), 'QUOTE_REQUIRED', 6, 1000)
        statement = text(claim.get('text'), 'CLAIM_TEXT_REQUIRED', 4)
        require(quote in visible[sid], 'QUOTE_NOT_IN_SOURCE:' + sid)
        require(any(sid in grounding.extract_citations(sent) and statement in ' '.join(sent.split()) for sent in sents),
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
    for sentence in sents:
        for sid in grounding.extract_citations(sentence):
            require(any(c['source_id'] == sid and c['text'] in ' '.join(sentence.split()) for c in records),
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
        require(sid in ids and flow['sources'][sid]['round'] == flow['round'], 'NEW_SOURCE_REQUIRED:' + f['id'])
        require(flow['sources'][sid]['text_sha256'] not in old_sources and any(
            c['source_id'] == sid and c['quote'].casefold() not in known for c in records), 'NO_NEW_EVIDENCE:' + f['id'])
        require(row.get('action') in ('corrected', 'withdrawn', 'refuted'), 'RESOLUTION_ACTION_INVALID')
        text(row.get('rationale'), 'RESOLUTION_RATIONALE_REQUIRED', 8)
        locator = text(row.get('locator'), 'RESOLUTION_LOCATOR_REQUIRED', 4)
        candidates = [c for c in records if c['source_id'] == sid and c['quote'].casefold() not in known
                      and any(locator in ' '.join(sent.split()) and sid in grounding.extract_citations(sent)
                              and c['text'] in ' '.join(sent.split()) for sent in sents)]
        require(candidates, 'RESOLUTION_NOT_IN_ARTICLE')
        edge = (sid, candidates[0]['quote'].casefold())
        require(edge not in used_edges, 'REPEATED_RESOLUTION_EVIDENCE')
        used_edges.add(edge)
    require(not flow['pending'] or digest(article.encode()) not in {r['article_sha256'] for r in flow['history']},
            'REVISED_MANUSCRIPT_REQUIRED')
    actions = [{'id': b['id'], 'kind': 'search', 'status': 'completed', 'result_source_ids': b['source_ids']}
               for b in flow['batches'] if b['source_ids']]
    metrics = gain.compute_info_gain({'sources': list(flow['sources'].values()), 'claims': records, 'actions': actions})
    require(not metrics['stagnant'], 'PIVOT_REQUIRED_NO_INFORMATION_GAIN')
    doc.update(claims=records, sources=[{**s, 'local_path': str(task / 'receipts/workbench' / s['file'])} for s in sources],
               actions=actions, open_gaps=flow['pending'])
    ledger(task, flow, doc)
    frozen = {'revision': flow['revision'], 'round': flow['round'], 'article_sha256': digest(article.encode()),
              'ledger_sha256': flow['ledger_sha256'], 'rules_sha256': flow['rules']['sha256'], 'matrix': matrix,
              'claims': records, 'sources': sources, 'resolutions': resolutions, 'gain': metrics, 'ach': result,
              'calculation': calc_result, 'limitations': limitations, 'generated_at': now()}
    flow['packet'] = archive(task, encode(frozen))
    flow['packet_sha256'] = flow['packet']['sha256']
    flow['analysis'] = {'top_hypotheses': result['top_hypotheses'], 'diagnostic_evidence': result['summary']['diagnostic_evidence_count'],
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
    rev = flow['revision']
    article = task / 'manuscript/drafts' / rev / 'article.md'
    require(article.resolve() == article and digest(article.read_bytes()) == packet['article_sha256'], 'ARTICLE_CHANGED')
    receipt = task / 'receipts' / f'grounding-{rev}.json'
    require(receipt.is_file() and digest(receipt.read_bytes()) == flow['grounding'], 'GROUNDING_CHANGED')
    for source in packet['sources']:
        checked(task, source)
    return packet


def ensure_ticket(task, flow, ticket):
    require(flow['phase'] == 'review' and flow.get('ticket') == ticket['ticket_id'] and
            flow.get('ticket_hash') == digest(encode(ticket)) and flow['revision'] == ticket['revision']
            and ticket['packet_sha256'] == flow['packet_sha256'], 'TICKET_SUPERSEDED_OR_CHANGED')
    return frozen_packet(task, flow)


def fresh_read(task, flow, ticket):
    packet = ensure_ticket(task, flow, ticket)
    sid = ticket['reviewer_session_id']
    require(flow.get('session') == sid, 'SESSION_ID_MISMATCH')
    if 'fresh' not in flow:
        rows, failures = [], []
        for meta, raw, visible in _parallel([{k: s[k] for k in ('id', 'url')} for s in packet['sources']]):
            if raw is None:
                failures.append('REFETCH_FAILED:' + meta['id'])
                continue
            quotes = [c['quote'] for c in packet['claims'] if c['source_id'] == meta['id']]
            if not all(q in visible for q in quotes):
                failures.append('REFETCH_QUOTE_CHANGED:' + meta['id'])
            rows.append({**meta, **archive(task, raw), 'http_status': 200})
        if len({row['text_sha256'] for row in rows}) != len(rows):
            failures.append('REFETCH_DUPLICATE_CONTENT')
        flow['refetch_errors'] = failures
        attempt = {'ticket_id': ticket['ticket_id'], 'session': sid, 'revision': flow['revision'],
                   'sources': rows, 'errors': failures, 'completed_at': now()}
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
        for c in packet['claims']:
            if c['source_id'] != ref['id']:
                continue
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
    if len(flow['sources']) + len(sources) > 500:
        for issue in pending:
            issue['investigation_status'] = 'case_source_limit'
    elif gateway._policy_allow('workbench_investigate')[0]:
        # One parallel batch can serve multiple issues without repeating the same HTTP requests.
        outcome = collect(task, flow, {'sources': sources, 'objective': 'Recheck sources for ' + ', '.join(
            f['id'] for f in pending)[:1600]}, automatic=True)
        for issue in pending:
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
    frozen_packet(task, flow)
    fresh = verify_fresh(task, flow)
    require(digest(encode(fresh)) == seal['fresh_sha256'], 'REFETCH_BINDING_INVALID')
    if flow['phase'] == 'delivered':
        require(validate_bundle(task, flow['ticket'], seal['article_sha256'], flow['bundle']), 'DELIVERY_BUNDLE_CHANGED')
