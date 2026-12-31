"""Offline transcript, timing and task-boundary regressions; no live host access."""
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from scripts.tools import research_closure_v3 as closure
from scripts.tools import research_host_journal as journal


ROOT = Path(__file__).resolve().parents[1]
REREAD = 'python scripts/drl.py gate reread --round R1 --out reread-r1.json'
AUDIT = 'red-team-audit-r1.json'
PROMPT = 'redteam-prompt-r1.json'


def save(tmp_path, *rows):
    path = tmp_path / 'transcript.jsonl'
    path.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8-sig')
    return path


def journal_event(kind, data, sid='child'):
    return {'schema': 'drl-host-journal-v1', 'event_type': kind, 'session_id': sid,
            'host_time': 1700000000000, 'event': {'data': data}}


def hook(event, name='Bash', params=None, **kw):
    return {'hook_event_name': event, 'tool_name': name, 'tool_use_id': 'use1',
            'session_id': 'reviewer-1', 'tool_input': params if params is not None else {'command': REREAD}, **kw}


def codex(kind, **kw):
    return {'type': 'response_item', 'payload': {'type': kind, **kw}}


def generic(name, args=None, **kw):
    return {'type': 'tool_call', 'name': name, 'args': args or {}, **kw}


def events(path, **options):
    return journal.project(path, **options)['events']


def test_versioned_legacy_descriptor_and_raw_session(tmp_path):
    case = tmp_path / 'case'
    case.mkdir()
    rows = [journal_event('subagent/descriptor', {'label': 'Reviewer R1'})]
    for name, filename in [('write', PROMPT), ('read', PROMPT), ('edit', AUDIT)]:
        rows.append(journal_event('tool/call', {'name': name, 'arguments': json.dumps({'file_path': str(case / filename)})}))
    rows.extend([journal_event('turn/end', {}), journal_event('tool/call', {'name': 'present', 'arguments': {
        'files': [{'path': str(case / 'paper.md')}]}})])
    projected = events(save(tmp_path, *rows), task_dir=case, schema='journal')
    assert [e['event'] for e in projected] == ['reviewer_spawned', 'prompt_published', 'reviewer_prompt_consumed',
                                               'reviewer_file_written', 'reviewer_turn_ended', 'present_requested']
    assert [e['seq'] for e in projected] == list(range(1, 7))
    assert all(e['reviewer_session_id'] == 'child' and e['time'] == 1700000000000 for e in projected)
    assert projected[0]['round'] == 'R1'
    assert journal.load_generic(case / 'receipts' / 'host-journal.jsonl') == projected
    session = save(tmp_path, {'type': 'tool/call', 'data': {'name': 'pwsh', 'arguments': {'command': REREAD}}},
                   journal_event('tool/call', {'name': 'web_search'}))
    assert closure.check_reread_timing(session)['ok']


@pytest.mark.parametrize('row', [
    {'type': 'unrecognized', 'tool_name': 'reread'},
    {'type': 'tool_call', 'name': 'reread', 'status': 'unknown'},
    generic('bash', {'description': REREAD}), generic('bash', {'command': REREAD + ' --help'}),
    generic('pwsh', {'command': 'echo ' + REREAD}), generic('bash', {'command': 'drl.py gate reread-check'}),
    generic('reread', phase='pre'), generic('reread', success=False),
    hook('PreToolUse'), hook('PostToolUseFailure'), hook('PostToolUse', tool_response={'exitCode': 1}),
    codex('function_call', name='exec_command', call_id='id', arguments=json.dumps({'cmd': REREAD})),
])
def test_unrecognized_or_unfinished_reread_never_passes(tmp_path, row):
    result = closure.check_reread_timing(save(tmp_path, row))
    assert not result['ok'] and 'REREAD_NOT_FOUND_IN_SESSION' in result['errors']


def test_claude_reread_uses_completion_not_pre_hook(tmp_path):
    pre, post = hook('PreToolUse'), hook('PostToolUse', tool_response={'exit_code': 0})
    search = hook('PreToolUse', 'WebSearch', {'query': 'x'}, tool_use_id='search')
    early = save(tmp_path, pre, search, post)
    result = closure.check_reread_timing(early, transcript_schema='claude-code')
    assert result['errors'] == ['REREAD_NOT_PRECEDING_FIRST_RETRIEVAL']
    assert result['first_retrieval'][0] == 1 and result['reread'][0] == 2
    assert closure.check_reread_timing(save(tmp_path, pre, post, search))['ok']
    assert not closure.check_reread_timing(early, transcript_schema='codex')['ok']


@pytest.mark.parametrize('name,path,expected', [('Read', PROMPT, 'reviewer_prompt_consumed'),
                                                ('Write', AUDIT, 'reviewer_file_written'),
                                                ('Edit', PROMPT, 'prompt_published')])
def test_hooks_only_project_completed_reads_and_writes(tmp_path, name, path, expected):
    args = {'file_path': path}
    pre = hook('PreToolUse', name, args)
    for bad in [hook('PostToolUseFailure', name, args), hook('PostToolUse', name, args, is_error=True),
                hook('PostToolUse', name, args, tool_response={'success': False}),
                hook('PostToolUse', name, args, tool_response={'error': 'blocked'})]:
        assert all(e['event'].endswith('_requested') for e in events(save(tmp_path, pre, bad)))
    result = events(save(tmp_path, pre, hook('PostToolUse', name, args)), schema='claude-hooks')
    assert [e['event'] for e in result].count(expected) == 1


def test_claude_read_prior_audit_once_and_ignore_output(tmp_path):
    args = {'file_path': AUDIT}
    path = save(tmp_path, hook('PreToolUse', 'Read', args), hook('PostToolUse', 'Read', args),
                hook('PostToolUse', 'Write', args, tool_use_id='write'),
                hook('PostToolUse', 'Read', {'path': 'notes'}, tool_use_id='other', tool_response={'text': AUDIT}))
    result = closure.scan_session_prior_audit_access(path, 'R2')
    assert result['prior_audit_access'] and len(result['hits']) == 1
    assert result['hits'][0]['older_audits'] == [1]


def test_claude_content_blocks_and_failed_result(tmp_path):
    call = {'type': 'assistant', 'message': {'content': [{'type': 'tool_use', 'id': 'u', 'name': 'Write',
                                                          'input': {'file_path': AUDIT}}]}}
    result = {'type': 'user', 'message': {'content': [{'type': 'tool_result', 'tool_use_id': 'u', 'is_error': True}]}}
    assert not any(e['event'] == 'reviewer_file_written' for e in events(save(tmp_path, call, result)))
    result['message']['content'][0]['is_error'] = False
    assert events(save(tmp_path, call, result))[-1]['event'] == 'reviewer_file_written'


def test_codex_rollout_correlates_result_by_session_and_call(tmp_path):
    meta = {'type': 'session_meta', 'payload': {'id': 'thread-1', 'cwd': str(tmp_path)}}
    call = codex('function_call', name='exec_command', arguments=json.dumps({'cmd': REREAD}), call_id='a')
    search = codex('web_search_call', action={'query': 'x'})
    out = codex('function_call_output', call_id='a', output='Process exited with code 0\nOutput:\n{}')
    assert closure.check_reread_timing(save(tmp_path, meta, call, out, search), transcript_schema='codex-rollout')['ok']
    assert not closure.check_reread_timing(save(tmp_path, meta, call, search, out))['ok']
    for other in [{'type': 'session_meta', 'payload': {'id': 'other'}},
                  codex('function_call_output', call_id='a', output='Process exited with code 2'),
                  codex('function_call_output', call_id='a', output=json.dumps({'metadata': {'exit_code': 1}}))]:
        assert not closure.check_reread_timing(save(tmp_path, meta, call, other, out))['ok']
    patch = {'type': 'event_msg', 'payload': {'type': 'patch_apply_end', 'success': True,
                                               'changes': {AUDIT: {'type': 'add'}}}}
    projected = events(save(tmp_path, meta, patch), task_dir=tmp_path, schema='codex')
    assert [(e['reviewer_session_id'], e['event']) for e in projected] == [('thread-1', 'reviewer_file_written')]
    patch['payload']['success'] = False
    assert not events(save(tmp_path, meta, patch), schema='codex')


@pytest.mark.parametrize('timestamp', ['2023-11-14T22:13:20Z', '2023-11-15T06:13:20+08:00',
                                      1700000000, 1700000000000, 1700000000000000, 1700000000000000000])
def test_receipt_time_seconds_to_nanoseconds_and_iso(tmp_path, timestamp):
    path = save(tmp_path, generic('reread', timestamp=timestamp), generic('web_fetch'))
    receipt = tmp_path / 'receipt'
    receipt.touch()
    os.utime(receipt, (1699999700, 1699999700))
    assert closure.check_reread_timing(path, receipt)['ok']
    os.utime(receipt, (1699999699, 1699999699))
    assert 'REREAD_TOOL_CALL_AFTER_RECEIPT_MTIME' in closure.check_reread_timing(path, receipt)['errors']
    bad = save(tmp_path, generic('reread', timestamp='not a timestamp'))
    assert not closure.check_reread_timing(bad, receipt)['ok']


def test_task_scope_excludes_other_paths_same_basename_and_shared_session(tmp_path):
    own = tmp_path / 'one' / 'case'
    other = tmp_path / 'two' / 'case'
    own.mkdir(parents=True)
    outside = str(other / AUDIT)
    inside = str(own / AUDIT)
    rows = [journal_event('subagent/descriptor', {'label': 'Reviewer R5'}),
            generic('write', {'file_path': outside, 'content': str(own)}, session_id='child'),
            generic('write', {'file_path': inside}, session_id='child', task_dir=str(other)),
            generic('write', {'file_path': '../case2/' + AUDIT}, cwd=str(own), session_id='child'),
            generic('write', {'file_path': AUDIT}, cwd=str(own), session_id='child'),
            generic('write', {'file_path': outside}, task_dir=str(own), session_id='child'),
            generic('write_file', {'path': outside, 'files': [inside]}, session_id='child'),
            generic('present', {'files': [{'path': inside}, {'path': outside}]}, session_id='child'),
            generic('present', {'files': 42}, session_id='child'), journal_event('turn/end', {})]
    result = events(save(tmp_path, *rows), task_dir=own)
    assert [e['event'] for e in result] == ['reviewer_file_written', 'present_requested']
    assert result[-1]['files'] == [{'path': inside}]


def test_cli_aliases_inline_and_file_map_with_real_dispatch(tmp_path):
    mapping = {'shell': ['RunLocal'], 'retrieval': ['LookUp'], 'reread_commands': ['verify now'],
               'read': ['Inspect']}
    path = save(tmp_path, generic('runlocal', {'cmd': 'verify now'}), generic('LOOKUP'),
                generic('Inspect', {'path': AUDIT}))
    assert not closure.check_reread_timing(path)['ok']
    tool_file = tmp_path / 'tool-map.json'
    tool_file.write_text(json.dumps(mapping), encoding='utf-8-sig')
    audit_path = tmp_path / 'audit.json'
    audit_path.write_text(json.dumps({'round': 'R2', 'review_context': {
        'reviewer_id': 'r', 'subagent_session_id': 'session-2', 'independent': True, 'blind': True,
        'prior_audit_access': False, 'prompt_sha256': 'a' * 64}}), encoding='utf-8')
    cmd = [sys.executable, str(ROOT / 'scripts/drl.py'), 'closure']
    flags = ['--session', str(path), '--transcript-schema', 'generic-cli', '--tool-map']
    for spec in [str(tool_file), json.dumps(mapping)]:
        output = subprocess.check_output([*cmd, 'reread-timing', *flags, spec])
        assert json.loads(output)['first_retrieval'][1] == 'LOOKUP'
    proc = subprocess.run([*cmd, 'independence', '--audit', str(audit_path), *flags, str(tool_file)], capture_output=True)
    assert proc.returncode == 1 and json.loads(proc.stdout)['session_scan']['prior_audit_access']
    assert not closure.check_reread_timing(path)['ok']
    with pytest.raises(SystemExit) as exc:
        closure.main(['reread-timing', *flags, '{"read":"not a list"}'])
    assert exc.value.code == 2


def test_codex_emitted_call_and_result_with_different_task_are_not_completion(tmp_path):
    call = codex('function_call', status='completed', call_id='id', name='exec_command',
                 task_dir='case1', arguments=json.dumps({'cmd': REREAD}))
    out = codex('function_call_output', call_id='id', task_dir='case2', output='Exit code: 0')
    assert not closure.check_reread_timing(save(tmp_path, call, out))['ok']


def test_hostjournal_cli_stdin_jsonl_and_failure_filter(tmp_path):
    output = tmp_path / 'host.jsonl'
    rows = [generic('read_file', {'path': PROMPT}), generic('write_file', {'path': AUDIT}, result={'exit_code': 5})]
    proc = subprocess.run([sys.executable, str(ROOT / 'scripts/drl.py'), 'hostjournal', '--transcript-schema',
                           'generic-cli', '--out', str(output)], input=json.dumps(rows, indent=2),
                          text=True, encoding='utf-8', capture_output=True, check=True)
    result = json.loads(proc.stdout)
    assert result['count'] == 1 and result['events'][0]['event'] == 'reviewer_prompt_consumed'
    assert journal.load_generic(output) == result['events']
