"""Work through the real CLI without inheriting a host, workspace or ticket store."""
import round_support as cases
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]


def clean_env(tmp_path):
    clean = {k:v for k,v in os.environ.items() if not k.upper().startswith(
        ('DRL_', 'CLAUDE', 'CODEX_', 'PYTHONPATH', 'DEEP_RESEARCH_LOOP_'))}
    clean.update(HOME=str(tmp_path), USERPROFILE=str(tmp_path), DRL_STATE_HOME=str(tmp_path/'state'),
                 PYTHONUTF8='1', DRL_NO_EGRESS_RETRY='1', AWR_BYPASS='0', PYTHONDONTWRITEBYTECODE='1')
    return clean


def execute(tmp_path, env, *args, payload=None, success=True):
    result = subprocess.run([sys.executable, str(ROOT/'scripts'/'drl.py'), *args],
                            input=json.dumps(payload, ensure_ascii=False) if payload is not None else '',
                            capture_output=True, encoding='utf-8', cwd=tmp_path, env=env, timeout=30)
    assert (result.returncode == 0) == success, (args, result.stdout, result.stderr)
    obj = json.loads(result.stdout)
    assert obj.get('ok', True) is success, obj
    return obj


@pytest.mark.parametrize('marker,profile', [(None, 'generic-cli'), ('CLAUDECODE', 'claude-code'),
                                            ('CODEX_THREAD_ID', 'codex')])
def test_portable_round_trip(tmp_path, marker, profile, monkeypatch):
    monkeypatch.setattr(sys.modules[__name__], 'ROOT', cases.isolated_skill(tmp_path))
    env = clean_env(tmp_path)
    if marker:
        env[marker] = 'offline-fixture'
    assert execute(tmp_path, env, 'harness')['name'] == profile
    info = execute(tmp_path, env, 'cworkbench', '--self-test')
    assert Path(info['gateway_home']) == tmp_path/'state'/'gateway'
    assert Path(info['root']) == tmp_path/'state'/'workbench'/'tasks'

    def call(op, *, reviewer=False, success=True, **data):
        child = dict(env, DRL_WORKBENCH_ROLE='reviewer') if reviewer else env
        return execute(tmp_path, child, 'cworkbench', '--call', op, '--payload', '-', payload=data, success=success)

    opened = call('task_open', question='跨进程工作台测试', mode='forensic')
    task = opened['task_id']
    assert call('investigate', task_id=task, plan=cases.plan())['ok']
    article = cases.paper('可移植测试')
    wr = call('article_write', task_id=task, base_revision=opened['current_revision'], content=article)
    assert call('ground', task_id=task, packet=cases.packet())['hard_pass'] is True
    req = call('review_request', task_id=task)
    assert 'cworkbench --call review_bind' in req['next'] and 'session ID' in req['next']
    assert req['transport'] == 'cli' and req['harness'] == profile
    assert 'cworkbench --call review_submit' in req['prompt'] and 'mcp__' not in req['prompt']
    ticket = req['ticket_id']
    audit = dict(claim_checks=cases.checks(), verdict='pass',summary='protocol test only',findings=[])
    assert 'REVIEWER_NOT_BOUND' in call('review_submit', reviewer=True, ticket_id=ticket, audit=audit, success=False)['errors']
    call('review_submit', ticket_id=ticket, audit=audit, success=False)
    call('publish', reviewer=True, task_id=task, success=False)
    sid = 'session:reviewer-704'
    bind = ('cworkbench','--bind',ticket,sid,'--binding-source','test-runner','--reviewer-name','review-reader')
    execute(tmp_path,dict(env, DRL_WORKBENCH_ROLE='reviewer'),*bind,success=False)
    assert execute(tmp_path,env,*bind)['binding_source'] == 'test-runner'
    assert execute(tmp_path,env,*bind)['already_bound'] is True
    execute(tmp_path,env,'cworkbench','--bind',ticket,'different-id',success=False)
    env['DRL_REVIEWER_SESSION_ID'] = sid
    assert call('review_read', reviewer=True, ticket_id=ticket)['snapshot'] == article
    result = call('review_submit', reviewer=True, ticket_id=ticket, audit=audit)
    assert result['sealed'] is True, result
    call('review_submit', reviewer=True, ticket_id=ticket, audit=audit, success=False)
    published = call('publish', task_id=task)
    assert published['artifact_text'] == article and published['article_sha256'] == wr['article_sha256']
    assert published['accepted'] and published['enforcement_level'] == 'advisory'
    assert published['acceptance_scope'] == 'workbench-seal'
    assert published['e2e_evidence'] == 'none'
    ap = tmp_path/'state'/'gateway'/'workbench-audits'/f'{task}-R1-{ticket}.json'
    doc = json.loads(ap.read_text(encoding='utf-8'))
    assert doc['review_context']['subagent_session_id'] == sid and doc['binding_source']=='test-runner'
    assert 'cworkbench --call review_submit' in doc['submitted_via']
    assert hashlib.sha256(ap.read_bytes()).hexdigest() == result['audit_sha256']
    assert execute(tmp_path,env,'gateway','verify_receipts')['ok']
    ap.write_text('{}', encoding='utf-8')
    assert 'WORKBENCH_AUDIT_CHANGED' in call('publish',task_id=task,success=False)['errors']
    assert {p.name for p in tmp_path.iterdir() if p.is_dir() and p.name.startswith('.')} == set()
