"""Workflow invariants. Only transport is faked; receipts, engines and DOCX are real."""
import json
from pathlib import Path
import sys
import threading

import pytest
import round_support as cases

sys.path.insert(0, str(cases.ROOT / 'scripts/tools'))
import research_drl_workbench as wb

PASS = {'claim_checks': cases.checks(), 'verdict': 'pass', 'summary': 'The cited material supports the text.', 'findings': []}
REVISE = {'verdict': 'revise_required', 'summary': 'Two issues need investigation.', 'findings': [
    {'id': 'F1', 'severity': 'BLOCKER', 'claim': 'Verify the author.'},
    {'id': 'F2', 'severity': 'EDITORIAL', 'claim': 'Check the publication series.'}]}


@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.setenv('DRL_WORKBENCH_ROOT', str(tmp_path / 'tasks'))
    monkeypatch.setenv('DRL_GATEWAY_HOME', str(tmp_path / 'gateway'))
    monkeypatch.setattr(wb, 'ROLE', 'main')
    monkeypatch.delenv('DRL_REVIEWER_SESSION_ID', raising=False)
    monkeypatch.setattr(wb.rounds.public, 'fetch_public', lambda url: cases.BODIES[url].encode())
    return monkeypatch


def draft(mode='forensic', data=None):
    tid = wb.op_task_open('Study the archive.', mode=mode)['task_id']
    assert wb.op_investigate(tid, cases.plan())['ok']
    assert wb.op_article_write(tid, 'v0001', data or cases.paper())['ok']
    return tid


def ready():
    tid = draft()
    assert wb.op_ground(tid, packet=cases.packet())['review_ready']
    return tid


def reviewer(tid, patch, sid='session:review-one'):
    t = wb.op_review_request(tid)['ticket_id']
    assert wb.op_review_bind(t, sid)['ok']
    patch.setattr(wb, 'ROLE', 'reviewer')
    patch.setenv('DRL_REVIEWER_SESSION_ID', sid)
    return t


def approve(patch):
    tid = ready()
    t = reviewer(tid, patch)
    assert wb.op_review_read(t)['ok']
    assert wb.op_review_submit(t, PASS)['sealed']
    patch.setattr(wb, 'ROLE', 'main')
    return tid


def test_select_before_creation(setup, tmp_path):
    assert wb.op_task_open('q')['errors'] == ['MODE_SELECTION_REQUIRED']
    assert not wb.op_task_open('q', mode='something')['ok']
    assert not (tmp_path / 'tasks').exists()
    assert 'mode' in wb.MAIN_TOOLS[0]['inputSchema']['required']


def test_concurrent_fetch_and_text_pages(setup):
    barrier = threading.Barrier(2, timeout=4)
    def fetch(url):
        barrier.wait()
        return cases.BODIES[url].encode()
    setup.setattr(wb.rounds.public, 'fetch_public', fetch)
    tid = draft()
    assert 'handwritten' in wb.op_source_read(tid, 'S001')['text']
    assert not wb.op_source_read(tid, '../article.md')['ok']
    assert not wb.op_source_read(tid, 'S001', '-1')['ok']
    with wb.rounds.locked(tid):
        assert wb.op_review_request(tid)['errors'] == ['TASK_BUSY_RETRY']


@pytest.mark.parametrize('case', ['one_channel', 'duplicate_url', 'duplicate_text', 'missing_quote',
                                  'no_ach', 'bad_rating', 'no_counter', 'unverified', 'wrong_claim'])
def test_sufficiency(setup, case):
    if case == 'duplicate_text':
        setup.setattr(wb.rounds.public, 'fetch_public', lambda _: b'Identical content copied by many publishers.')
    if case in ('duplicate_url', 'one_channel'):
        tid = wb.op_task_open('Archive', mode='forensic')['task_id']
        plan = cases.plan()
        key = 'url' if case == 'duplicate_url' else 'channel'
        plan['sources'][1][key] = plan['sources'][0][key]
        assert not wb.op_investigate(tid, plan)['ok']
    else:
        tid = draft()
        packet = cases.packet()
        if case == 'missing_quote': packet['claims'][0]['quote'] = 'not in original'
        if case == 'no_ach': packet['hypotheses'].pop()
        if case == 'bad_rating': packet['claims'][0]['ratings'].pop()
        if case == 'no_counter': packet['claims'][1]['ratings'][0] = 'neutral'
        if case == 'unverified': packet['claims'].pop()
        if case == 'wrong_claim': packet['claims'][0]['text'] = packet['claims'][1]['text']
        assert not wb.op_ground(tid, packet=packet)['ok']
    assert not wb.op_review_request(tid)['ok']
    assert not wb.op_publish(tid)['ok']


def test_failed_ground_invalidates_prior_pass(setup):
    tid = ready()
    assert not wb.op_ground(tid)['review_ready']
    assert wb.op_status(tid)['grounding'] is None
    assert not wb.op_review_request(tid)['ok']
    assert wb.op_ground(tid, packet=cases.packet())['review_ready']
    assert not wb.op_review_request(tid, revision='v0001')['ok']
    assert not wb.op_review_request(tid, round_id='R9')['ok']
    t = wb.op_review_request(tid)['ticket_id']
    assert not wb.op_review_request(tid)['ok']
    assert not wb.op_article_write(tid, 'v0002', 'replacement')['ok']
    assert wb.op_restart_round(tid)['ok']
    assert not wb.op_review_bind(t, 'session:other')['ok']


def test_quantitative_receipt_and_number_origin(setup):
    setup.setattr(wb.rounds.public, 'fetch_public', lambda u: (cases.BODIES[u]+' Inventory: 24 entries.').encode())
    tid = wb.op_task_open('Study the archive.', mode='opinion-quant')['task_id']
    plan = cases.plan()
    plan['sources'][1]['local_needs'] = ['comments']
    assert wb.op_investigate(tid, plan)['ok']
    import base64
    url = plan['sources'][1]['url']
    raw = json.dumps({'schema':'awr-evidence-v1','object_url':url,'need':'comments','rows':[
        {'id':str(i),'text':t,'object_url':url,'likes':i} for i,t in enumerate(('Low', 'The index describes a publication', 'High'))]}).encode()
    receipt,_ = wb.rounds._observe(raw, 'comments', url)
    assert wb.op_artifact_submit(tid,'B1',url,'comments',base64.b64encode(raw).decode(),receipt)['ok']
    assert wb.op_article_write(tid,'v0001',cases.paper())['ok']
    p = cases.packet()
    assert wb.op_ground(tid, packet=p)['errors'] == ['CALCULATION_REQUIRED']
    p['calculation'] = {'expression': 'count / 2', 'inputs': {'count': {'source_id':'S001', 'value':24}}}
    assert wb.op_ground(tid, packet=p)['errors'] == ['CALCULATION_INPUT_NOT_IN_QUOTE']
    p['claims'][0]['quote'] = 'Inventory: 24 entries'
    p['mode_evidence']={'sample':'C2','bias':'C1','comment_artifact':'A001','sample_size':3,'median_id':'1'}
    assert not wb.op_ground(tid,packet={**p,'mode_evidence':{**p['mode_evidence'],'sample_size':4}})['ok']
    g = wb.op_ground(tid, packet=p)
    assert g['review_ready'] and g['analysis']['calculation']['result'] == 12
    assert g['analysis']['information_gain']['unique_fact_signatures'] == 2


@pytest.mark.parametrize('change', ['rules','source','ledger','grounding','rounds'])
def test_modified_checkpoint_blocks_ticket(setup, change):
    tid = ready()
    task, _ = wb._resolve(tid)
    flow = wb.rounds.load(task, tid)
    path = {'rules': task/'receipts/workbench'/flow['rules']['file'],
            'source': task/'receipts/workbench'/flow['sources']['S001']['file'],
            'ledger': task/'research-state.json', 'grounding':task/'receipts/grounding-v0002.json',
            'rounds':wb.rounds.store(tid)}[change]
    path.write_bytes(b'{}' if change == 'rounds' else path.read_bytes()+b' ')
    assert not wb.op_review_request(tid)['ok']
    assert not wb.op_publish(tid)['ok']


def test_review_fetch_failure_and_retry(setup):
    tid = ready()
    t = reviewer(tid, setup)
    setup.delenv('DRL_REVIEWER_SESSION_ID')
    assert wb.op_review_read(t)['errors'] == ['REVIEWER_SESSION_REQUIRED']
    setup.setenv('DRL_REVIEWER_SESSION_ID','session:review-one')
    assert not wb.op_review_submit(t, PASS)['ok']
    def offline(url):
        raise OSError('offline')
    with setup.context() as patch:
        patch.setattr(wb.rounds.public, 'fetch_public', offline)
        assert not wb.op_review_read(t)['ok']
        assert not wb.op_review_submit(t, PASS)['ok']
        patch.setattr(wb.rounds.public, 'fetch_public', lambda url: b'News changed; no trace of earlier material.')
        assert not wb.op_review_read(t)['ok']
        assert not wb.op_review_submit(t, PASS)['ok']
    result = wb.op_review_read(t)
    assert len(result['fresh_sources']) == 2 and result['checks'] == []
    assert wb.op_review_submit(t, PASS)['sealed']
    assert not wb.op_review_submit(t, PASS)['ok']


def test_two_findings_live_recheck_revisions_and_fresh_confirmations(setup):
    tid = ready()
    t = reviewer(tid, setup)
    assert wb.op_review_read(t)['ok']
    sub = wb.op_review_submit(t, REVISE)
    assert sub['ok'] and not sub['sealed'] and sub['phase'] == 'reinvestigate', sub
    setup.setattr(wb,'ROLE','main')
    state = wb.op_status(tid)['research']
    assert state['research_round'] == 1 and state['latest_batch']['automatic']
    assert [f['id'] for f in state['pending_findings']] == ['F1','F2']
    assert all(f['inspected_source_ids'] == ['S003','S004'] for f in state['pending_findings'])
    assert not wb.op_review_request(tid)['ok']
    assert not wb.op_ground(tid, packet=cases.packet())['ok']
    assert wb.op_article_write(tid,'v0002',cases.paper('Reworded').replace('S001','S003').replace('S002','S004'))['ok']
    p = cases.packet()
    for i,c in enumerate(p['claims'],3): c['source_id'] = f'S{i:03d}'
    p['resolutions'] = [{'id': f'F{i}', 'action':'corrected','source_id':c['source_id'],
                         'locator':c['text'], 'rationale':'Addressed using the cited document.'}
                        for i,c in enumerate(p['claims'],1)]
    assert 'NO_NEW_EVIDENCE:F1' in wb.op_ground(tid,packet=p)['errors']
    assert not wb.op_publish(tid)['ok']
    assert wb.op_investigate(tid, cases.plan(True))['ok']
    body = ('# Rechecked\n\n## Findings\n\nThe archive identifies the correspondent [S005].\n\n'
            'The collection dates the series [S006].\n\nScope limitation: coverage is restricted to the cited records.\n\n## References\n\n'
            '- [S005] Correction. https://example.net/correction\n- [S006] Dates. https://example.edu/dates\n')
    assert wb.op_article_write(tid, 'v0003',body)['ok']
    for i,(statement,quote) in enumerate([('The archive identifies the correspondent','the original correspondent'),
                                          ('The collection dates the series','a later series of letters')]):
        sid = 'S005' if i == 0 else 'S006'
        p['claims'][i].update(text=statement,quote=quote,source_id=sid)
        p['resolutions'][i].update(locator=statement,source_id=sid)
    assert not wb.op_ground(tid,packet={**p,'resolutions':p['resolutions'][:1]})['ok']
    g = wb.op_ground(tid,packet=p)
    assert g.get('review_ready'), g
    req = wb.op_review_request(tid)
    assert req['round'] == 'R2'
    t2 = req['ticket_id']
    assert wb.op_review_bind(t2,'session:review-one')['errors'] == ['FRESH_REVIEWER_REQUIRED']
    assert wb.op_review_bind(t2,'session:review-two')['ok']
    setup.setattr(wb,'ROLE','reviewer')
    setup.setenv('DRL_REVIEWER_SESSION_ID','session:review-two')
    view = wb.op_review_read(t2)
    assert 'Verify the author.' not in json.dumps(view) and len(view['checks']) == 2
    assert wb.op_review_submit(t2,PASS)['errors'] == ['REVIEW_CHECKS_INCOMPLETE']
    assert not wb.op_review_submit(t2,{**PASS,'verified_checks':['Q1']})['ok']
    sub = wb.op_review_submit(t2,{**PASS, 'claim_checks':cases.checks(True), 'verified_checks':['Q1','Q2']})
    assert sub['sealed'],sub
    setup.setattr(wb,'ROLE','main')
    assert not wb.op_status(tid)['research']['pending_findings']
    assert wb.op_publish(tid)['artifact_text'] == body
    task,_ = wb._resolve(tid)
    (task/'receipts/red-team-audit-r1.json').write_bytes(b'{}')
    assert not wb.op_publish(tid)['ok']


def test_export_failure_preserves_approval_and_repeat_checks_bundle(setup):
    tid = approve(setup)
    task,_ = wb._resolve(tid)
    with setup.context() as patch:
        patch.setattr(wb.bundle,'EXPORTER', task/'missing.py')
        failed = wb.op_publish(tid)
        assert not failed['ok'] and not failed['completed'] and 'artifact_text' not in failed
        assert not list((task/'deliverables').glob('*/report.*'))
    pre = wb.op_status(tid)
    assert not pre['completed'] and pre['next']=='publish'
    pub = wb.op_publish(tid)
    assert pub['completed'] and not pub['e2e_accepted']
    assert wb.op_publish(tid)['bundle'] == pub['bundle']
    files = pub['bundle']['files']
    assert Path(files['md']['path']).read_bytes() == cases.paper().encode()
    assert not pub['bundle']['pagination_verified']
    Path(files['docx']['path']).write_bytes(b'not a document')
    assert not wb.op_publish(tid)['ok'] and not wb.op_status(tid)['completed']



@pytest.mark.parametrize('body,reason', [
    (cases.paper().replace('https://example.org/archive','https://example.org/other'), 'REFERENCE_BINDING_MISMATCH'),
    (cases.paper().replace('## References','An unrelated claim [S001].\n\n## References'), 'UNMAPPED_CITED_SENTENCE:S001'),
    (cases.paper().replace('Scope limitation: coverage is restricted to the cited records.', ''), 'LIMITATIONS_NOT_IN_ARTICLE'),
    (cases.paper().replace('## References',''), 'REFERENCE_BINDING_MISMATCH'),
])
def test_manuscript_scope_and_citation_coverage(setup, body, reason):
    tid = draft(data=body)
    assert reason in wb.op_ground(tid,packet=cases.packet())['errors']
    assert not wb.op_review_request(tid)['ok']


def test_active_rules_change_and_recovery(setup):
    tid = ready()
    with setup.context() as patch:
        patch.setattr(wb.rounds.gate, 'check_reread_receipt', lambda *_: {'ok': False})
        assert not wb.op_review_request(tid)['ok']
        assert not wb.op_status(tid)['research']['review_ready']
        assert not wb.op_source_read(tid, 'S001')['ok']
    assert wb.op_restart_round(tid)['research_round'] == 1
    assert not wb.op_ground(tid, packet=cases.packet())['ok']


def test_stale_ticket_expiry_and_reviewer_reuse(setup):
    tid = ready()
    t = wb.op_review_request(tid)['ticket_id']
    with setup.context() as patch:
        patch.setattr(wb,'TICKET_TTL_SECONDS',-1)
        assert wb.op_review_bind(t,'fresh-session')['errors'] == ['TICKET_EXPIRED']
    assert wb.op_review_bind(t,'fresh-session')['ok']
    setup.setattr(wb,'ROLE','reviewer')
    setup.setenv('DRL_REVIEWER_SESSION_ID','fresh-session')
    with setup.context() as patch:
        patch.setattr(wb,'TICKET_TTL_SECONDS',-1)
        assert wb.op_review_read(t)['errors'] == ['TICKET_EXPIRED']
        assert wb.op_review_submit(t, PASS)['errors'] == ['TICKET_EXPIRED']
    assert wb.op_review_read(t)['ok']
    sub = wb.op_review_submit(t, {**PASS, 'findings':[{'id':'F1','severity':'EDITORIAL','claim':'Clarify scope'}]})
    assert not sub['sealed'] and sub['phase'] == 'reinvestigate'
    setup.setattr(wb,'ROLE','main')
    assert wb.op_restart_round(tid)['pending_findings'][0]['id']=='F1'
    assert not wb.op_publish(tid)['ok']


def test_two_round_cli_manifest(tmp_path):
    """A real subprocess per call, with only the public HTTP and inference endpoints simulated."""
    from hashlib import sha256
    from http.server import BaseHTTPRequestHandler, HTTPServer
    import os
    import subprocess
    from docx import Document

    hub = cases.isolated_skill(tmp_path) / 'scripts/drl.py'
    env = dict(os.environ, DRL_STATE_HOME=str(tmp_path), DRL_WORKBENCH_ROOT=str(tmp_path/'tasks'),
               DRL_GATEWAY_HOME=str(tmp_path/'gateway'), DRL_WORKBENCH_ROLE='main', DRL_HARNESS='generic-cli')
    env.pop('DRL_REVIEWER_SESSION_ID', None)

    def run(*args, data=None, success=True, child=None):
        local = dict(env)
        if child:
            local.update(DRL_WORKBENCH_ROLE='reviewer', DRL_REVIEWER_SESSION_ID=child)
        proc = subprocess.run([sys.executable, '-B', str(hub), *args], cwd=tmp_path, env=local,
                              input=json.dumps(data).encode(), capture_output=True, timeout=60)
        assert (proc.returncode == 0) == success, (args, proc.stderr[:500], proc.stdout[:500])
        return json.loads(proc.stdout)

    def call(op, *, child=None, success=True, **data):
        return run('cworkbench', '--call', op, '--payload', '-', data=data, success=success, child=child)

    assert 'MODE_SELECTION_REQUIRED' in call('task_open', question='Archive', success=False)['errors']
    tid = call('task_open', question='Archive', mode='forensic')['task_id']
    call('investigate', task_id=tid, plan=cases.plan())
    call('article_write', task_id=tid, content=cases.paper(), base_revision='v0001')
    assert call('ground', task_id=tid, packet=cases.packet())['review_ready']
    ticket = call('review_request', task_id=tid)['ticket_id']
    sid = 'session:first-check'
    call('review_bind', ticket_id=ticket, reviewer_session_id=sid)
    assert len(call('review_read', ticket_id=ticket, child=sid)['fresh_sources']) == 2
    assert not call('review_submit', ticket_id=ticket, audit=REVISE, child=sid)['sealed']
    state = call('status', task_id=tid)['research']
    assert len(state['pending_findings']) == 2 and state['latest_batch']['automatic']
    assert not call('review_request', task_id=tid, success=False)['ok']
    assert not call('publish', task_id=tid, success=False)['ok']
    ids = call('investigate', task_id=tid, plan=cases.plan(True))['batch']['source_ids']
    assert ids == ['S005', 'S006']
    packet = cases.packet()
    packet['resolutions'] = []
    report = ('# Archive update\n\n## Findings\n\nThe archive identifies the correspondent [S005].\n\n'
              'The collection dates the series [S006].\n\n' + packet['limitations'] + '\n\n## References\n\n'
              '- [S005] Correction. https://example.net/correction\n- [S006] Dates. https://example.edu/dates\n')
    for i, (claim, quote) in enumerate([('The archive identifies the correspondent', 'the original correspondent'),
                                        ('The collection dates the series', 'a later series of letters')]):
        packet['claims'][i].update(source_id=ids[i], text=claim, quote=quote)
        packet['resolutions'].append({'id': f'F{i+1}', 'source_id': ids[i], 'action': 'corrected',
                                      'locator': claim, 'rationale': 'A new archival record establishes the distinction.'})
    call('article_write', task_id=tid, content=report, base_revision='v0002')
    assert call('ground', task_id=tid, packet=packet)['review_ready']
    messages = []

    class Endpoint(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            msg = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            messages.append(msg['messages'][-1]['content'])
            opinion = {**PASS, 'claim_checks':cases.checks(True), 'verified_checks': ['Q1', 'Q2']}
            choice = {'finish_reason': 'stop', 'message': {'role': 'assistant', 'content': json.dumps(opinion)}}
            data = json.dumps({'choices': [choice]}).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    with HTTPServer(('127.0.0.1', 0), Endpoint) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            manifest = run('controlled-review', tid, '--adapter', 'cli', '--model', 'fixture', '--base-url',
                           f'http://127.0.0.1:{server.server_port}/v1', '--bundle')
        finally:
            server.shutdown()
            thread.join(timeout=5)
    assert len(messages) == 1 and all(k in messages[0] for k in ('Q1','Q2','fresh_sources','the original correspondent'))
    assert all(f['claim'] not in messages[0] for f in REVISE['findings'])
    assert manifest['completed'] and not manifest['e2e_accepted'] and manifest['revision'] == 'v0003'
    files = manifest['bundle']['files']
    assert set(files) == {'md', 'docx', 'verification'}
    assert all(sha256(Path(f['path']).read_bytes()).hexdigest() == f['sha256'] for f in files.values())
    assert Path(files['md']['path']).read_bytes() == report.encode()
    doc = Document(files['docx']['path'])
    assert any('The archive identifies the correspondent' in p.text for p in doc.paragraphs)
    final = call('status', task_id=tid)
    assert final['completed'] and not final['research']['pending_findings'] and final['research']['review_count'] == 2
    assert run('gateway','verify_receipts')['ok']
