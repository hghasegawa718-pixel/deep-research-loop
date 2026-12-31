"""AWR originals through the controlled workbench. Only public HTTPS is simulated."""
import base64
from hashlib import sha256
import io
import json
import struct
import sys
import wave

import pytest
import round_support as cases

sys.path.insert(0, str(cases.ROOT / 'scripts/tools'))
import research_drl_workbench as wb
from agent_wholly_reach.artifact_evidence import SUPPORTED_NEEDS, observe

URL = cases.plan()['sources'][0]['url']
PASS = {'claim_checks':cases.checks(), 'verdict': 'pass', 'summary': 'Cited claims are supported.', 'findings': []}


@pytest.fixture
def tid(tmp_path, monkeypatch):
    monkeypatch.setenv('DRL_WORKBENCH_ROOT', str(tmp_path / 'tasks'))
    monkeypatch.setenv('DRL_GATEWAY_HOME', str(tmp_path / 'gateway'))
    monkeypatch.setattr(wb, 'ROLE', 'main')
    monkeypatch.setattr(wb, 'TOOLS', wb.MAIN_TOOLS)
    monkeypatch.setattr(wb, 'OPS', wb.MAIN_OPS)
    monkeypatch.setattr(wb.rounds.public, 'fetch_public', lambda url: cases.BODIES[url].encode())
    result = wb._invoke('task_open', {'question': 'Study the archive.', 'mode': 'forensic'})
    assert set(result['local_need_options']) == set(SUPPORTED_NEEDS)
    return result['task_id']


def collect(tid, local=('comments',), public=('body',)):
    plan = cases.plan()
    if local:
        plan['sources'][0]['local_needs'] = list(local)
    plan['sources'][0]['needs'] = list(public)
    result = wb._invoke('investigate', {'task_id': tid, 'plan': plan})
    assert result['ok'], result
    return result['coverage']


def data(need):
    if need == 'audio':
        out = io.BytesIO()
        with wave.open(out, 'wb') as f:
            f.setparams((1, 2, 8000, 0, 'NONE', 'not compressed'))
            f.writeframes(b'\x12\x34' * 80)
        return {'at_ms': 0, 'data_b64': base64.b64encode(out.getvalue()).decode()}
    if need == 'frames':
        bmp = b'BM' + struct.pack('<IIIIiiHHII', 58, 0, 54, 40, 1, 1, 1, 24, 0, 4) + bytes(20)
        return {'at_ms': 25, 'data_b64': base64.b64encode(bmp).decode()}
    if need == 'subtitles':
        return {'start_ms': 1000, 'end_ms': 2000, 'text': 'An unverified cue'}
    row = {'text': cases.BODIES[URL], 'id': 'r1'}
    if need == 'roots':
        row.update(kind='root_comment')
    elif need == 'replies':
        row.update(kind='reply', parent_id='r0')
    return row


def args(tid, need='comments', batch='B1'):
    raw = json.dumps({'schema': 'awr-evidence-v1', 'object_url': URL, 'need': need,
                      'rows': [{'object_url': URL, **data(need)}]}).encode()
    receipt = {'schema': 'awr-artifact-v1', 'need': need, 'object_url': URL,
               'input_sha256': sha256(raw).hexdigest(), 'observation': observe(raw, need, URL)}
    return dict(task_id=tid, batch_id=batch, need=need, object_url=URL,
                raw_b64=base64.b64encode(raw).decode(), receipt=receipt)


def submit(tid, need='comments', batch='B1'):
    outcome = wb._invoke('artifact_submit', args(tid, need, batch))
    assert outcome['ok'], outcome
    assert not outcome['artifact']['origin_verified']
    return outcome['coverage']


def draft(tid):
    assert wb.op_article_write(tid, 'v0001', cases.paper())['ok']


def reviewer(tid, monkeypatch):
    request = wb.op_review_request(tid)
    ticket = request['ticket_id']
    assert request['coverage']['artifacts']
    assert wb.op_review_bind(ticket, 'review-session')['ok']
    monkeypatch.setattr(wb, 'ROLE', 'reviewer')
    monkeypatch.setenv('DRL_REVIEWER_SESSION_ID', 'review-session')
    return ticket


def test_all_six_local_samples_reach_frozen_review_separately(tid, monkeypatch):
    assert len(collect(tid, SUPPORTED_NEEDS)['gaps']) == 6
    draft(tid)
    assert not wb.op_ground(tid, packet=cases.packet())['ok']
    for i, need in enumerate(SUPPORTED_NEEDS, 1):
        report = submit(tid, need)
        assert len(report['gaps']) == 6 - i
    assert report['complete'] and len(report['artifacts']) == 6
    result = wb.op_ground(tid, packet=cases.packet())
    assert result['review_ready'], result
    ticket = reviewer(tid, monkeypatch)
    assert not wb.op_artifact_submit(**args(tid))['ok']
    view = wb.op_review_read(ticket)
    assert view['artifacts'] == report['artifacts']
    assert not view['public_artifact_matches'] and len(view['fresh_sources']) == 2
    assert all(a['scope'] == 'local' and not a['observation']['complete'] for a in view['artifacts'])
    assert wb.op_review_submit(ticket, PASS)['sealed']
    monkeypatch.setattr(wb, 'ROLE', 'main')
    task, _ = wb._resolve(tid)
    record = wb.rounds.load(task, tid)['artifacts'][0]
    (task / 'receipts/workbench' / record['original']['file']).unlink()
    assert not wb.op_publish(tid)['ok']


def test_local_samples_cannot_satisfy_public_or_planner_alias(tid):
    collect(tid, ('roots','subtitles'), ('thread','captions'))
    submit(tid, 'roots')
    report = submit(tid, 'subtitles')
    assert {(g['scope'], g['need']) for g in report['gaps']} == {
        ('public', 'roots'), ('public', 'replies'), ('public', 'captions')}
    assert any(g['reason'] == 'PUBLIC_RESPONSE_MISMATCH' for g in report['gaps'])
    draft(tid)
    assert not wb.op_ground(tid, packet=cases.packet())['ok']
    assert not wb.op_review_request(tid)['ok']


def test_exact_controlled_public_bytes_and_changed_refetch(tid, monkeypatch):
    raw = base64.b64decode(args(tid)['raw_b64'])
    monkeypatch.setattr(wb.rounds.public, 'fetch_public', lambda url: raw if url == URL else cases.BODIES[url].encode())
    collect(tid, (), ('comments',))
    report = submit(tid)
    public, = [r for r in report['evidence'] if r.get('scope') == 'public-response-match']
    assert report['complete'] and public['source_id'] == 'S001'
    draft(tid)
    assert wb.op_ground(tid, packet=cases.packet())['review_ready']
    ticket = reviewer(tid, monkeypatch)
    with monkeypatch.context() as patch:
        patch.setattr(wb.rounds.public, 'fetch_public', lambda url: cases.BODIES[url].encode())
        assert not wb.op_review_read(ticket)['ok']
    assert wb.op_review_read(ticket)['public_artifact_matches'] == [public]


@pytest.mark.parametrize('bad', ['object_url','batch_id','need','raw_b64','bytes','size','receipt_size',
                                 'observation','digest','type','extra','path'])
def test_invalid_input_does_not_reserve_slot(tid, bad):
    collect(tid)
    payload = args(tid)
    receipt = payload['receipt']
    if bad in ('object_url','batch_id','need','raw_b64','path'):
        payload[bad] = '!!!'
    if bad == 'bytes':
        payload['raw_b64'] = base64.b64encode(b'{}').decode()
    if bad == 'size':
        payload['raw_b64'] = 'A' * (3 * 1024 * 1024)
    if bad == 'receipt_size':
        receipt['extra'] = 'x' * 65536
    if bad == 'observation':
        receipt['observation']['samples'][0]['text'] = 'fabricated'
    if bad == 'digest':
        receipt['input_sha256'] = '0' * 64
    if bad == 'type':
        receipt['observation']['count'] = True  # True == 1 in Python, but not canonical JSON.
    if bad == 'extra':
        receipt['origin_verified'] = True
    assert not wb._invoke('artifact_submit', payload)['ok']
    assert submit(tid)['complete']
    assert wb._invoke('artifact_submit', args(tid))['errors'] == ['ARTIFACT_ALREADY_EXISTS']


@pytest.mark.parametrize('stage', ['ground','review_request','review_read','review_submit'])
@pytest.mark.parametrize('part', ['receipt','original'])
def test_archive_tamper_blocks_every_transition(tid, stage, part, monkeypatch):
    collect(tid)
    submit(tid)
    draft(tid)
    task, _ = wb._resolve(tid)
    record = wb.rounds.load(task, tid)['artifacts'][0]
    if stage != 'ground':
        assert wb.op_ground(tid, packet=cases.packet())['review_ready']
    if stage.startswith('review_') and stage != 'review_request':
        ticket = reviewer(tid, monkeypatch)
        if stage == 'review_submit':
            assert wb.op_review_read(ticket)['ok']
    path = task / 'receipts/workbench' / record[part]['file']
    path.write_bytes(b'!' + path.read_bytes()[1:])
    if stage == 'ground':
        assert not wb.op_ground(tid, packet=cases.packet())['ok']
    elif stage == 'review_request':
        assert not wb.op_review_request(tid)['ok']
    elif stage == 'review_read':
        assert not wb.op_review_read(ticket)['ok']
    else:
        assert not wb.op_review_submit(ticket, PASS)['ok']


def test_renewal_and_observer_version(tid, monkeypatch, tmp_path):
    collect(tid)
    submit(tid)
    draft(tid)
    assert wb.op_ground(tid, packet=cases.packet())['review_ready']
    with monkeypatch.context() as patch:
        changed = tmp_path / 'changed.py'
        changed.write_bytes(b'# different version')
        patch.setattr(wb.rounds, 'OBSERVER', changed.resolve())
        assert not wb.op_review_request(tid)['ok']
        gap, = wb.op_status(tid)['research']['coverage']['gaps']
        assert gap['reason'] == 'ARTIFACT_OBSERVER_CHANGED'
    assert not collect(tid, ())['complete']
    assert not wb.op_review_request(tid)['ok']
    assert not wb._invoke('artifact_submit', args(tid))['ok']
    assert submit(tid, batch='B2')['complete']
    assert wb.op_restart_round(tid)['ok']
    assert not wb.op_status(tid)['research']['coverage']['complete']
    assert not wb._invoke('artifact_submit', args(tid, batch='B2'))['ok']


@pytest.mark.parametrize('invalid', [['body'], [], ['captions'], ['comments','comments'], 'audio', [False]])
def test_invalid_local_need_rejected_before_batch(tid, invalid):
    plan = cases.plan()
    plan['sources'][0]['local_needs'] = invalid
    assert not wb.op_investigate(tid, plan)['ok']
    assert not wb.op_status(tid)['research']['batches']
