import json
import round_support as cases
import os
from pathlib import Path
import subprocess
import sys
from threading import Thread
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

HUB = Path(__file__).resolve().parents[1] / 'scripts/drl.py'


@pytest.mark.parametrize('profile', ['generic-cli', 'claude-code', 'codex', 'generic-mcp', 'unknown-client'])
@pytest.mark.parametrize('reader', [False, True])
def test_rejected_second_review_preserves_publication(tmp_path, profile, reader):
    env = dict(os.environ, DRL_HARNESS=profile, DRL_WORKBENCH_ROLE='main',
               DRL_STATE_HOME=str(tmp_path), DRL_GATEWAY_HOME=str(tmp_path / 'gateway'),
               DRL_WORKBENCH_ROOT=str(tmp_path / 'tasks'), PYTHONUTF8='1')
    hub = cases.isolated_skill(tmp_path) / 'scripts/drl.py'
    def invoke(*args, payload=None):
        return subprocess.run([sys.executable, str(hub), *args], env=env, cwd=tmp_path,
                              input=json.dumps(payload).encode(), capture_output=True, timeout=40)
    def call(op, **args):
        result = invoke('cworkbench', '--call', op, '--payload', '-', payload=args)
        result.check_returncode()
        return json.loads(result.stdout)

    manuscript = cases.paper('跨宿主交付')
    task = call('task_open', question='交付测试', mode='forensic')
    task_id = task['task_id']
    call('investigate', task_id=task_id, plan=cases.plan())
    written = call('article_write', task_id=task_id, base_revision=task['current_revision'], content=manuscript)
    assert call('ground', task_id=task_id, packet=cases.packet())['hard_pass']
    verdicts = iter(['pass', 'revise_required'])
    class FixtureModel(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass
        def do_POST(self):
            self.rfile.read(int(self.headers['Content-Length']))
            audit = {'verdict': next(verdicts), 'claim_checks': cases.checks(), 'summary': 'fixture', 'findings': []}
            body = {'choices': [{'finish_reason': 'stop', 'message': {'role': 'assistant', 'content': json.dumps(audit)}}]}
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

    output = tmp_path / ('final.html' if reader else 'final.md')
    with HTTPServer(('127.0.0.1', 0), FixtureModel) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for expected_code in (0, 1):
                if expected_code:
                    call('article_write', task_id=task_id, base_revision=written['revision'],
                         content=cases.paper('Second review').replace('S001', 'S003').replace('S002', 'S004'))
                    assert call('investigate', task_id=task_id, plan=cases.plan())['ok']
                    packet = cases.packet()
                    for i, c in enumerate(packet['claims'], 3):
                        c['source_id'] = f'S{i:03d}'
                    assert call('ground', task_id=task_id, packet=packet)['review_ready']
                result = invoke('controlled-review', task_id, '--adapter', 'cli', '--model', 'fixture',
                                '--base-url', f'http://127.0.0.1:{server.server_port}/v1', '--output', str(output), *(['--reader'] if reader else []))
                assert result.returncode == expected_code, result.stderr
                if expected_code:
                    assert b'REINVESTIGATION_REQUIRED' in result.stderr
                    assert call('status', task_id=task_id)['research']['phase'] == 'reinvestigate'
                assert result.stdout == b''
                if expected_code == 0:
                    delivered = output.read_bytes()
                    if reader:
                        assert ('<article>' + manuscript + '</article>').encode() in delivered
                    else:
                        assert delivered == manuscript.encode()
                assert output.read_bytes() == delivered
        finally:
            server.shutdown()
            thread.join(timeout=5)
