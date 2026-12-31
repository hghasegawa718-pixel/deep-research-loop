import json
from pathlib import Path
from types import SimpleNamespace
import pytest


@pytest.mark.parametrize('fault', ['', 'session', 'revise', 'bad-result'])
def test_controller_publishes_only_current_review(tmp_path, monkeypatch, fault):
    root = Path(__file__).resolve().parents[1]
    monkeypatch.syspath_prepend(str(root / 'scripts/hosts'))
    import controlled_review as runner
    import claude_adapter as adapter
    monkeypatch.setenv('DRL_STATE_HOME', str(tmp_path))
    monkeypatch.setenv('DRL_WORKBENCH_ROOT', str(tmp_path / 'tasks'))
    monkeypatch.setenv('DRL_GATEWAY_HOME', str(tmp_path / 'gateway'))
    monkeypatch.setenv('DRL_HARNESS', 'generic-cli')
    opened = runner.workbench('main', 'task_open', {'question':'controller regression'})
    task = opened['task_id']
    manuscript = '# Working paper\n\nA study of trees.\n'
    runner.workbench('main', 'article_write', {'task_id':task,'content':manuscript,'base_revision':opened['current_revision']})
    assert runner.workbench('main', 'ground', {'task_id':task})['hard_pass']
    def client(argv, **kwargs):
        assert '--safe-mode' in argv and argv[argv.index('--tools')+1] == ''
        assert manuscript in kwargs['input'] and kwargs['capture_output']
        sid = argv[argv.index('--session-id')+1]
        audit = {'verdict':'revise_required' if fault == 'revise' else 'pass', 'summary':'private reviewer notes', 'findings':[]}
        envelope = {'type':'result','subtype':'success','is_error':False,'session_id':'different' if fault=='session' else sid,'result':'draft' if fault=='bad-result' else json.dumps(audit)}
        return SimpleNamespace(returncode=0,stdout=json.dumps(envelope))
    monkeypatch.setattr(adapter,'subprocess',SimpleNamespace(run=client))
    if fault:
        with pytest.raises((ValueError,RuntimeError,PermissionError)):
            runner.run(task,'claude')
    else:
        assert runner.run(task,'claude') == manuscript.encode()
