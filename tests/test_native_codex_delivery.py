"""Opt-in actual Codex -> real workbench -> user artifact, no remote inference."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import round_support as cases
import os
from pathlib import Path
import re
import subprocess
import sys
from threading import Thread

import pytest


@pytest.mark.skipif(not os.getenv('DRL_TEST_CODEX_EXE'), reason='requires native Codex')
def test_native_codex_delivery(tmp_path):
    hub = cases.isolated_skill(tmp_path) / 'scripts/drl.py'
    env = dict(os.environ, DRL_HARNESS='codex', DRL_STATE_HOME=str(tmp_path),
               DRL_GATEWAY_HOME=str(tmp_path/'gateway'), DRL_WORKBENCH_ROOT=str(tmp_path/'tasks'), PYTHONUTF8='1')
    def call(op, **args):
        proc = subprocess.run([sys.executable, str(hub), 'cworkbench', '--call', op, '--payload', '-'],
                              input=json.dumps(args).encode(), cwd=tmp_path, env=env, capture_output=True, check=True, timeout=30)
        return json.loads(proc.stdout)
    task = call('task_open', question='protocol test',mode='forensic')
    tid = task['task_id']
    text = cases.paper('交付字节')
    assert call('investigate',task_id=tid,plan=cases.plan())['ok']
    call('article_write', task_id=tid, base_revision=task['current_revision'], content=text)
    assert call('ground', task_id=tid, packet=cases.packet())['hard_pass']
    catalogs = []
    class Responses(BaseHTTPRequestHandler):
        def log_message(self, *_): pass
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            catalogs.append(sorted(tool['name'] for tool in body['tools']))
            n = len(catalogs)
            if n == 1:
                Responses.ticket = re.search(r'Read ticket ([0-9a-f]{24})', json.dumps(body)).group(1)
            if n < 3:
                args = {'ticket_id': Responses.ticket}
                if n == 2:
                    args['audit'] = {'verdict':'pass', 'claim_checks': cases.checks(), 'summary': 'fixture', 'findings':[]}
                item = {'type':'function_call','name':['review_read','review_submit'][n-1], 'call_id':f'call{n}', 'arguments':json.dumps(args)}
            else:
                item = {'type':'message','id':'msg','role':'assistant','content':[{'type':'output_text','text':'private notes'}]}
            rid = f'response-{n}'
            events = [{'type':'response.created','response':{'id':rid}}, {'type':'response.output_item.done','item':item},
                      {'type':'response.completed','response':{'id':rid,'status':'completed','output':[]}}]
            data = ''.join('data: '+json.dumps(e)+'\n\n' for e in events).encode()
            self.send_response(200); self.send_header('Content-Type','text/event-stream'); self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data)
    with ThreadingHTTPServer(('127.0.0.1',0), Responses) as server:
        thread = Thread(target=server.serve_forever, daemon=True); thread.start()
        try:
            out = tmp_path/'report.md'
            proc = subprocess.run([sys.executable,str(hub),'controlled-review',tid,'--adapter','codex','--executable',
                env['DRL_TEST_CODEX_EXE'],'--base-url',f'http://127.0.0.1:{server.server_port}/v1','--model','gpt-5.4','--output',str(out)],
                env=env, cwd=tmp_path, capture_output=True, timeout=90)
            assert proc.returncode == 0, proc.stderr
            assert out.read_bytes() == text.encode() and proc.stdout == b''
            assert catalogs == [['review_read','review_submit']]*3
        finally:
            server.shutdown(); thread.join(timeout=3)
