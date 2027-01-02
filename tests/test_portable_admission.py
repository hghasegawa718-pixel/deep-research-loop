"""Offline cross-runtime acceptance tests. Keys and identities here exist only in tmp_path."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import pytest

from scripts.tools import research_e2e_admission as admission
from scripts.tools import research_gate as gate
from scripts.tools import research_gateway as gateway
from scripts.tools import research_host_evidence as evidence
from scripts.tools import research_lifecycle as lifecycle
from scripts.tools import research_rfc0005 as handoff

ROOT = Path(__file__).resolve().parents[1]
MAIN = 'main:thread-1'
CHILD = 'child:review-1'


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')
    return path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    for name in list(os.environ):
        if name.startswith(('CLAUDE', 'CODEX_', 'DRL_')):
            monkeypatch.delenv(name)
    monkeypatch.setenv('DRL_HARNESS', 'generic-cli')
    monkeypatch.setenv('DRL_STATE_HOME', str(tmp_path / 'state'))
    monkeypatch.setenv('DRL_GATEWAY_HOME', str(tmp_path / 'gateway'))
    monkeypatch.setenv('DRL_NO_EGRESS_RETRY', '1')
    monkeypatch.setattr(evidence, 'TRUST_DIR', tmp_path / 'authority')
    unrelated = tmp_path / 'client'
    unrelated.mkdir()
    monkeypatch.chdir(unrelated)


def case(tmp_path):
    task = tmp_path / 'case'
    opened = gateway.task_open(task, 'Protocol integration fixture', 'Sample')
    assert opened['ok'], opened
    article = Path(opened['article'])
    state_path = task / 'research-state.json'
    state = json.loads(state_path.read_bytes())
    state.update(sources=[{'id': 'S001'}], claims=[{'id': 'C1'}], actions=[{'id': 'A1'}])
    state['delivery']['status'] = 'settled'
    state['task']['phase'] = 'reviewed'
    put(state_path, state)
    result = put(task / 'manuscript/result.json', {'artifact_path': str(article), 'sha256': digest(article)})
    prompt = task / 'redteam-prompt-r1.txt'
    audit = task / 'red-team-audit-r1.json'
    prompt.write_text(gate.build_redteam_prompt('Example?', article, task / 'receipts',
                      ROOT / 'docs/adapter-audit/redteam-audit-v2.schema.json', audit, 'R1'), encoding='utf-8')
    assert gateway.prompt_issue(task, 'R1', article, 'reviewer', prompt)['ok']
    ledger = put(task / 'findings-ledger.json', {'schema': gate.SCHEMA_FINDINGS, 'rounds': ['R1'], 'findings': []})
    ground = put(task / 'receipts/grounding-r1.json', {'manuscript_sha256': digest(article), 'summary': {'hard_pass': True}})
    proof = put(task / 'receipts/proofreading.json', {'checked': True})
    pack = put(task / 'evidence-pack.json', {'files': []})
    frozen = task / 'receipts/review-pack.json'
    frozen.write_bytes(pack.read_bytes())
    hashes = [digest(p) for p in (article, state_path, pack, ledger)]
    manuscript = dict(zip(('manuscript_sha256', 'ledger_sha256', 'evidence_pack_sha256', 'findings_ledger_sha256'), hashes))
    manuscript.update(path=str(article), composite_sha256=hashlib.sha256('|'.join(hashes).encode()).hexdigest())
    ctx = dict(subagent_session_id=CHILD, reviewer_id='reviewer', independent=True, blind=True,
               prior_audit_access=False, reviewer_continuation_of=None, prompt_sha256=digest(prompt),
               roles_sha256='a' * 64, fresh_refetch={'performed': False, 'scope': 'none'})
    put(audit, {'schema': 'redteam-audit-v2', 'round': 'R1', 'verdict': 'pass', 'findings': [],
                'review_context': ctx, 'audited_manuscript': manuscript})
    assert gate.validate_host_prompt(prompt, audit)['ok']
    assert handoff.validate_audit_strict(audit)['ok']
    assert handoff.append_handoff(task, audit, 'reviewer', CHILD)['ok']
    assert gateway.reviewer_event(task, 'R1', audit, CHILD)['ok']
    for n in (0, 2):
        receipt = put(task / f'receipts/reread-r{n}.json', gate.make_reread_receipt(gate.DEFAULT_SKILL, None, f'R{n}'))
    assert gateway.reread(task, 'R2', receipt)['ok']
    closure = task / 'closure-attestation.json'
    gate.attest_closure(task, audit, closure)
    gate.write_closure_status(task, task / 'status.json', grounding_path=ground, attestation_path=closure)
    members = (audit, closure, ledger, result, ground, proof, task / 'manuscript/plan.json', frozen)
    put(pack, {'files': [{'path': str(p.relative_to(task)), 'sha256': digest(p), 'bytes': p.stat().st_size} for p in members]})
    rows = [dict(schema='drl-host-events-v1', seq=n, event=kind, round='R1',
                 reviewer_session_id=MAIN if n == 1 else CHILD)
            for n, kind in enumerate(('prompt_published','reviewer_spawned','reviewer_prompt_consumed',
                                      'reviewer_file_written','reviewer_turn_ended'), 1)]
    rows[0]['path'] = rows[2]['path'] = prompt.name
    rows[3].update(path=audit.name, delivery_sha256=digest(audit))
    return task, opened['task_id'], rows


def sign(task, task_id, rows, channel='host-presend', **override):
    """Emulate an external verifier's protocol; not an assertion about a real installation."""
    auth = evidence.TRUST_DIR
    auth.mkdir(exist_ok=True)
    keyfile = auth / 'host-journal.key'
    if not keyfile.exists():
        keyfile.write_bytes(os.urandom(32))
    home = gateway._home()
    caps = dict(can_observe_subagent_spawn=True, can_observe_tool_calls=True, isolated_reviewer=True,
                protected_storage=True, can_block_present=True, can_block_final=True,
                exclusive_gateway=True, can_force_final_tool=True)
    caps.update(override.pop('caps', {}))
    policy = put(auth / 'host-policy.json', dict(schema='drl-host-policy-v1', gateway_home=str(home),
                                                 harness='generic-cli', capabilities=caps))
    journal = task / 'receipts/host-journal.jsonl'
    journal.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')
    manifest = task / 'deliverables/lifecycle-manifest.json'
    body = dict(schema='drl-host-receipt-v1', channel=channel, phase='delivery' if manifest.is_file() else 'review',
                gateway_task_id=task_id, task_dir=str(task), policy_sha256=digest(policy), journal_sha256=digest(journal),
                events_sha256=digest(task / 'receipts/lifecycle-events.jsonl'), main_session_id=MAIN,
                manifest_sha256=digest(manifest) if manifest.is_file() else None, decision='allow', expires_at=int(time.time()) + 300)
    body.update(override)
    encoded = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()
    body['hmac_sha256'] = hmac.new(keyfile.read_bytes(), encoded, hashlib.sha256).hexdigest()
    return put(home / 'host-attestations' / (task_id + '.json'), body)


def denied(result):
    assert result['accepted'] is False and result['enforcement_level'] == 'advisory', result
    assert result['delivery_status'] == 'unattested_draft' and result['e2e_evidence'] == 'none'


@pytest.mark.parametrize('channel,level', [('host-presend', 'host-enforced'), ('gateway-export', 'gateway-enforced')])
def test_separate_review_and_delivery_receipts(tmp_path, channel, level):
    task, key, rows = case(tmp_path)
    sign(task, key, rows, channel)
    before = lifecycle.verify(task)
    assert before['next'] == 'seal' and not before['accepted'], before
    result = gateway.seal(task)
    assert result['ok'], result
    path = Path(result['artifact'])
    denied(admission.admission(task))  # cannot reuse pre-seal proof
    rows.append(dict(schema='drl-host-events-v1', event='present_requested', seq=6,
                     reviewer_session_id=MAIN, round='R1', files=[{'path': str(path)}]))
    sig = sign(task, key, rows, channel)
    accepted = gateway.admit(task)
    assert accepted['accepted'] and accepted['enforcement_level'] == level, accepted
    assert gateway.present_verify(task, path)['accepted']
    assert gateway.dispatch('submit_final', {'task_dir': str(task), 'text': f'[paper](<{path}>)'})['accepted']
    assert gateway.verify_receipts()['ok']
    sig.write_text('{}', encoding='utf-8')
    denied(gateway.admit(task))
    denied(gateway.present_verify(task, path))
    sign(task, key, rows, channel)
    (task / 'receipts/reread-r2.json').write_text('{}', encoding='utf-8')
    denied(admission.admission(task))


@pytest.mark.parametrize('mutation', ['no-key', 'wrong-id', 'wrong-task', 'expired', 'missing-cap', 'wrong-key',
                                      'wrong-session', 'wrong-round', 'reordered', 'missing-end', 'failed',
                                      'workspace-key', 'journal-changed', 'gateway-chain-changed'])
def test_unattested_inputs_fail_closed(tmp_path, mutation, monkeypatch):
    task, key, rows = case(tmp_path)
    kwargs = {}
    if mutation == 'wrong-id': kwargs['gateway_task_id'] = 'a' * 32
    if mutation == 'wrong-task': kwargs['task_dir'] = str(tmp_path / 'other')
    if mutation == 'expired': kwargs['expires_at'] = 0
    if mutation == 'missing-cap': kwargs['caps'] = {'can_block_final': False}
    if mutation == 'wrong-session': rows[1]['reviewer_session_id'] = MAIN
    if mutation == 'wrong-round': rows[2]['round'] = 'R2'
    if mutation == 'reordered': rows[2], rows[3] = rows[3], rows[2]
    if mutation == 'missing-end': rows.pop()
    if mutation == 'failed': rows[3]['success'] = False
    if mutation == 'workspace-key': monkeypatch.setattr(evidence, 'TRUST_DIR', task / 'authority')
    sign(task, key, rows, **kwargs)
    if mutation == 'no-key': (evidence.TRUST_DIR / 'host-journal.key').unlink()
    if mutation == 'wrong-key': (evidence.TRUST_DIR / 'host-journal.key').write_bytes(os.urandom(32))
    if mutation == 'journal-changed':
        with (task / 'receipts/host-journal.jsonl').open('a', encoding='utf-8') as out: out.write('\n')
    if mutation == 'gateway-chain-changed':
        path = gateway._receipts_path()
        path.write_bytes(path.read_bytes().replace(b'task_open', b'other', 1))
    v = lifecycle.verify(task)
    denied(v)
    assert v['errors'] and v['next'] != 'seal', v
    assert not gateway.seal(task)['ok']
    assert not (task / 'deliverables/lifecycle-manifest.json').exists()


@pytest.mark.parametrize('raw', ['', 'not-json', '[]', '{}', '{"seq":1,"seq":2}', '{"event":"present_requested"}'])
def test_journal_is_not_authority(tmp_path, raw):
    task = tmp_path / 'case'
    (task / 'receipts').mkdir(parents=True)
    (task / 'receipts/host-journal.jsonl').write_text(raw, encoding='utf-8')
    v = admission.admission(task)
    denied(v)
    assert 'HOST_JOURNAL_UNTRUSTED' in v['errors']


def test_capability_hints_and_link_checks_are_not_proof(tmp_path):
    task = tmp_path / 'case'
    (task / 'deliverables').mkdir(parents=True)
    paper = task / 'deliverables/final.md'
    paper.write_text('fixture', encoding='utf-8')
    put(task / 'deliverables/lifecycle-manifest.json', dict(sealed_by='research_lifecycle.seal',
                                                          artifact_path=str(paper), artifact_sha256=digest(paper)))
    for adapter in ('unlisted-host', 'generic-cli', 'generic-mcp', 'mcp', 'gateway', 'codex', 'claude-code'):
        plan = gateway.output_guard_plan(adapter=adapter, hooks=['Stop', 'session_event', 'present'])
        assert plan['selected_layer'] == 'none'
        denied(plan)
        denied(gateway.capabilities(adapter, can_block_final=True, can_block_present=True))
    denied(gateway.final_guard('hello', task))
    denied(gateway.dispatch('submit_final', {'task_dir': str(task), 'text': f'[paper](<{paper}>)'}))
    denied(gateway.present_verify(task, paper))
    assert gateway.verify_receipts()['ok']
    last = json.loads(gateway._receipts_path().read_bytes().splitlines()[-1])
    assert last['decision'] == 'deny'


def test_public_validator_checks_portable_identity_on_every_profile(tmp_path):
    task, _, _ = case(tmp_path)
    cmd = [sys.executable, str(ROOT / 'scripts/drl.py'), 'closure6', 'redteam-prompt-validate',
           '--prompt', str(task / 'redteam-prompt-r1.txt'), '--audit', str(task / 'red-team-audit-r1.json')]
    audit = Path(cmd[-1])
    obj = json.loads(audit.read_bytes())
    for sid, accepted in [(CHILD, True), ('redteam-r1', False), ('../other', False)]:
        obj['review_context']['subagent_session_id'] = sid
        put(audit, obj)
        for profile in ('codex', 'claude-code', 'generic-cli', 'generic-mcp', 'unknown-client'):
            cp = subprocess.run(cmd, env=dict(os.environ, DRL_HARNESS=profile), capture_output=True, encoding='utf-8', timeout=25)
            assert json.loads(cp.stdout)['ok'] is accepted, (profile, cp.stdout, cp.stderr)
            assert (cp.returncode == 0) is accepted
