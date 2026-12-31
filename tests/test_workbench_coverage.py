"""Offline acceptance through the same dispatch as CLI/MCP. Only public transport is replaced."""
from hashlib import sha256
import json
import sys

import pytest
import round_support as cases

sys.path.insert(0, str(cases.ROOT / 'scripts/tools'))
import research_drl_workbench as wb


@pytest.fixture
def case(tmp_path, monkeypatch):
    monkeypatch.setenv('DRL_WORKBENCH_ROOT', str(tmp_path / 'tasks'))
    monkeypatch.setenv('DRL_GATEWAY_HOME', str(tmp_path / 'gateway'))
    monkeypatch.setattr(wb, 'ROLE', 'main')
    monkeypatch.setattr(wb, 'TOOLS', wb.MAIN_TOOLS)
    monkeypatch.setattr(wb, 'OPS', wb.MAIN_OPS)
    monkeypatch.setattr(wb.rounds.public, 'fetch_public', lambda url: cases.BODIES[url].encode())
    opened = wb._invoke('task_open', {'question': 'Study the archive.', 'mode': 'forensic'})
    return opened['task_id']


def call(tid, op, **args):
    return wb._invoke(op, {'task_id': tid, **args})


def draft(tid):
    assert call(tid, 'article_write', base_revision='v0001', content=cases.paper())['ok']


@pytest.mark.parametrize('explicit', [True, False])
def test_public_body_bound_to_current_packet(case, explicit):
    plan = cases.plan()
    if explicit:
        plan['sources'][0]['needs'] = ['body']
    collected = call(case, 'investigate', plan=plan)['coverage']
    assert collected['complete'] and not collected['gaps']
    assert collected['executor'] == 'public.fetch_public'
    assert bool(collected['planner_sha256']) is explicit
    for row in collected['evidence']:
        assert row['need'] == 'body'
        assert row['sha256'] == sha256(cases.BODIES[row['url']].encode()).hexdigest()
    draft(case)
    result = call(case, 'ground', packet=cases.packet())
    assert result['review_ready'], result
    report = result['coverage']
    assert result['analysis']['coverage_sha256'] == report['sha256'] != collected['sha256']
    assert report['revision'] == 'v0002' and len(report['evidence']) == 2
    assert call(case, 'status')['research']['coverage'] == report
    assert not call(case, 'review_request', revision='v0001')['ok']
    request = call(case, 'review_request')
    assert request['ticket_id'] and request['coverage'] == report


def test_recipe_and_unmet_need_survive_later_batches_and_restart(case):
    plan = cases.plan()
    plan['sources'][0]['needs'] = ['thread']
    url = plan['sources'][0]['url']
    report = call(case, 'investigate', plan=plan)['coverage']
    assert not report['complete']
    assert {(r['url'], r['need']) for r in report['gaps']} == {(url, 'roots'), (url, 'replies')}
    assert call(case, 'investigate', plan=cases.plan(True))['ok']
    assert call(case, 'investigate', plan=cases.plan())['ok']
    draft(case)
    packet = {**cases.packet(), 'coverage': {'complete': True, 'gaps': []}, 'replies': ['self-report']}
    result = call(case, 'ground', packet=packet)
    assert not result['review_ready'] and not result['ok']
    assert result['errors'] == ['EVIDENCE_COVERAGE_INCOMPLETE']
    assert not call(case, 'ground')['coverage']['complete']
    assert call(case, 'restart_round')['ok']
    state = call(case, 'status')['research']
    assert {r['need'] for r in state['coverage']['gaps']} == {'roots', 'replies'}
    denied = call(case, 'review_request')
    assert not denied['ok'] and 'ticket_id' not in denied
    assert denied['coverage'] == state['coverage']


@pytest.mark.parametrize('invalid', [{'needs': []}, {'needs': None}, {'needs': 'body'}, {'needs': ['body', 0]},
                                     {'needs': ['body', 'body']}, {'coverage': True}, {'text_sha256': 'fake'}])
def test_invalid_source_declaration_is_not_an_attempt(case, invalid):
    plan = cases.plan()
    plan['sources'][0].update(invalid)
    assert not call(case, 'investigate', plan=plan)['ok']
    assert not call(case, 'status')['research']['batches']


def test_failed_body_requires_same_url_retry(case, monkeypatch):
    url = cases.plan(True)['sources'][1]['url']
    with monkeypatch.context() as patch:
        patch.setattr(wb.rounds.public, 'fetch_public', lambda u: b'' if u == url else cases.BODIES[u].encode())
        assert not call(case, 'investigate', plan=cases.plan(True))['ok']
    assert call(case, 'investigate', plan=cases.plan())['coverage']['gaps'][0]['url'] == url
    assert call(case, 'investigate', plan=cases.plan(True))['coverage']['complete']


@pytest.mark.parametrize('stage', ['ground', 'review_request'])
def test_uncited_planned_original_is_rechecked(case, stage):
    assert call(case, 'investigate', plan=cases.plan())['ok']
    assert call(case, 'investigate', plan=cases.plan(True))['ok']
    draft(case)
    if stage == 'review_request':
        assert call(case, 'ground', packet=cases.packet())['review_ready']
    task, _ = wb._resolve(case)
    flow = wb.rounds.load(task, case)
    path = task / 'receipts/workbench' / flow['sources']['S004']['file']
    path.write_bytes(path.read_bytes() + b' ')
    result = call(case, stage, **({'packet': cases.packet()} if stage == 'ground' else {}))
    assert not result['ok'] and 'ticket_id' not in result
    gap, = result['coverage']['gaps']
    assert gap['source_id'] == 'S004' and gap['reason'] == 'EVIDENCE_CHANGED'
    assert not call(case, 'status')['research']['review_ready']


def test_planner_or_validator_version_change_requires_new_validation(case, monkeypatch, tmp_path):
    plan = cases.plan()
    plan['sources'][0]['needs'] = ['body']
    assert call(case, 'investigate', plan=plan)['ok']
    draft(case)
    assert call(case, 'ground', packet=cases.packet())['review_ready']
    with monkeypatch.context() as patch:
        changed = tmp_path / 'different.py'
        changed.write_bytes(b'# version change')
        patch.setattr(wb.rounds, 'PLANNER', changed.resolve())
        assert call(case, 'review_request')['errors'] == ['COVERAGE_PLANNER_CHANGED']
    monkeypatch.setattr(wb.rounds, 'COVERAGE_SCHEMA', 'future')
    assert call(case, 'review_request')['errors'] == ['COVERAGE_CHANGED_REGROUND']
    assert not call(case, 'status')['research']['review_ready']


def test_edited_signed_requirements_are_not_loaded(case):
    plan = cases.plan()
    plan['sources'][0]['needs'] = ['replies']
    assert call(case, 'investigate', plan=plan)['coverage']['gaps']
    draft(case)
    path = wb.rounds.store(case)
    envelope = json.loads(path.read_bytes())
    envelope['payload']['batches'][0]['attempts'][0]['expanded_needs'] = ['body']
    path.write_bytes(wb.rounds.encode(envelope))
    assert call(case, 'ground', packet=cases.packet())['errors'] == ['ROUND_STATE_INVALID']
    assert not call(case, 'review_request')['ok']
