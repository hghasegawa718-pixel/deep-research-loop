import json
import round_support as cases
from pathlib import Path
from types import SimpleNamespace
import pytest


@pytest.mark.parametrize('fault', ['', 'session', 'revise', 'bad-result', 'manifest'])
def test_controller_publishes_only_current_review(tmp_path, monkeypatch, fault):
    root = Path(__file__).resolve().parents[1]
    monkeypatch.syspath_prepend(str(root / 'scripts/hosts'))
    import controlled_review as runner
    import claude_adapter as adapter
    monkeypatch.setenv('DRL_STATE_HOME', str(tmp_path))
    monkeypatch.setenv('DRL_WORKBENCH_ROOT', str(tmp_path / 'tasks'))
    monkeypatch.setenv('DRL_GATEWAY_HOME', str(tmp_path / 'gateway'))
    monkeypatch.setenv('DRL_HARNESS', 'generic-cli')
    monkeypatch.setattr(runner, 'HUB', cases.isolated_skill(tmp_path) / 'scripts/drl.py')
    opened = runner.workbench('main', 'task_open', {'question':'controller regression', 'mode':'forensic'})
    task = opened['task_id']
    runner.workbench('main','investigate',{'task_id':task, 'plan':cases.plan()})
    manuscript = cases.paper('Working paper')
    runner.workbench('main', 'article_write', {'task_id':task,'content':manuscript,'base_revision':opened['current_revision']})
    assert runner.workbench('main', 'ground', {'task_id':task, 'packet': cases.packet()})['hard_pass']
    def client(argv, **kwargs):
        assert '--safe-mode' in argv and argv[argv.index('--tools')+1] == ''
        assert manuscript in kwargs['input'] and kwargs['capture_output']
        assert 'fresh_sources' in kwargs['input'] and 'a handwritten letter' in kwargs['input']
        sid = argv[argv.index('--session-id')+1]
        audit = {'verdict':'revise_required' if fault == 'revise' else 'pass', 'claim_checks': cases.checks(), 'summary': 'private reviewer notes', 'findings':[]}
        envelope = {'type':'result','subtype':'success','is_error':False,'session_id':'different' if fault=='session' else sid,'result':'draft' if fault=='bad-result' else json.dumps(audit)}
        return SimpleNamespace(returncode=0,stdout=json.dumps(envelope))
    monkeypatch.setattr(adapter,'subprocess',SimpleNamespace(run=client))
    if fault == 'manifest':
        manifest = json.loads(runner.run(task, 'claude', bundle_manifest=True))
        assert manifest['completed'] and manifest['e2e_accepted'] is False
        assert manifest['delivery_status'] == 'unattested_draft'
        files = manifest['bundle']['files']
        assert Path(files['md']['path']).read_bytes() == manuscript.encode()
        assert Path(files['docx']['path']).is_file()
        assert 'private reviewer notes' not in json.dumps(manifest)
    elif fault:
        with pytest.raises((ValueError,RuntimeError,PermissionError)):
            runner.run(task,'claude')
    else:
        assert runner.run(task,'claude') == manuscript.encode()
