"""Private Codex stdio contract; optional real executable + loopback Responses fixture."""
import json
import os
from pathlib import Path
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from hosts.codex_adapter import CodexAdapter, CodexAdapterError

SESSION = '01990000-0000-7000-8000-000000000001'
TURN = '01990000-0000-7000-8000-000000000002'
TOOLS = [{'name': name, 'description': name, 'inputSchema': {'type': 'object', 'properties': {
    'ticket_id': {'type': 'string'}}, 'required': ['ticket_id']}} for name in ('review_read', 'review_submit')]
PRIVATE = 'private-text-should-never-reach-controller'

# A separate process is essential: also exercise framing, EOF, stderr and cleanup.
PEER = '''
import json, os, sys, time
from pathlib import Path
mode, sid, tid, private = sys.argv[1:]
def recv(): return json.loads(sys.stdin.readline())
def send(**m): print(json.dumps(m), flush=True)
def notify(method, **params): send(method=method, params=params)
def call(i, method, **params):
    send(id=i,method=method,params=params)
    r=recv(); assert r['id']==i; return r
assert 'OPENAI_API_KEY' not in os.environ and Path(os.environ['CODEX_HOME']).is_dir()
assert not list(Path.cwd().iterdir())
print(private, file=sys.stderr, flush=True)
a=recv(); assert a['method']=='initialize' and a['params']['capabilities']['experimentalApi'] is True
send(id=a['id'],result={}); assert recv()['method']=='initialized'
a=recv(); p=a['params']; assert a['method']=='thread/start'
assert p['ephemeral'] and p['environments']==[] and p['isolatedDynamicTools']
assert {t['name'] for t in p['dynamicTools']}=={'review_read','review_submit'}
assert 'review evidence' not in json.dumps(p)
notify('thread/started',thread={'id':tid}); notify('item/agentMessage/delta',delta=private)
r=dict(thread=dict(id=sid,ephemeral=True),isolatedDynamicTools=True,approvalPolicy='never',sandbox={'type':'readOnly','networkAccess':False},instructionSources=[])
if mode=='old': del r['isolatedDynamicTools']
if mode=='wrong_id': send(id=True,result=r); sys.exit()
if mode=='missing_id': del r['thread']['id']
if mode=='unsafe': r['sandbox']['networkAccess']=True
send(id=a['id'],result=r)
if mode=='hang': time.sleep(15); sys.exit()
a=recv(); assert a['method']=='turn/start' and a['params']['threadId']==sid
send(id=a['id'],result={'turn':{'id':tid,'status':'inProgress'}})
if mode=='eof': sys.exit()
if mode=='auth':
    notify('turn/completed',threadId=sid,turn={'id':tid,'status':'failed','error':{'codexErrorInfo':'unauthorized','message':private}}); sys.exit()
if mode=='bad': print(private,flush=True); sys.exit()
base={'threadId':sid,'turnId':tid,'callId':'a','tool':'review_read','arguments':{'ticket_id':'ticket'}}
for patch in ({'threadId':tid},{'turnId':sid},{'tool':'publish'},{'namespace':'other'},{'arguments':[]}):
    assert not call(17,'item/tool/call',**(base|patch))['result']['success']
for method in ('item/commandExecution/requestApproval','item/fileChange/requestApproval'):
    assert call(18,method)['result']=={'decision':'decline'}
assert call(19,'item/permissions/requestApproval')['result']['permissions']=={}
assert 'error' in call(20,'account/chatgptAuthTokens/refresh')
assert call(21,'item/tool/call',**base)['result']['success']
assert not call(22,'item/tool/call',**base)['result']['success']
assert call(23,'item/tool/call',**(base|{'tool':'review_submit','callId':'b'}))['result']['success']
assert not call(24,'item/tool/call',**(base|{'callId':'c'}))['result']['success']
notify('turn/completed',threadId=tid,turn={'id':tid,'status':'failed'})
notify('turn/completed',threadId=sid,turn={'id':tid,'status':'completed','items':[{'type':'agentMessage','text':private}]})
'''


def run_peer(tmp_path, monkeypatch, mode, bind=None):
    executable = tmp_path / 'peer.py'
    executable.write_text(PEER, encoding='utf8')
    calls = []
    monkeypatch.setenv('OPENAI_API_KEY', 'fake-test-marker')
    adapter = CodexAdapter(timeout=0.5 if mode == 'hang' else 10)
    monkeypatch.setattr(adapter, '_argv', lambda: [sys.executable, '-I', str(executable), mode, SESSION, TURN, PRIVATE])

    def on_session(sid):
        assert sid == SESSION
        calls.append(('bind', sid))
        if bind:
            return bind(sid)

    def dispatch(sid, name, args):
        assert sid == SESSION and args == {'ticket_id': 'ticket'} and calls[0] == ('bind', SESSION)
        calls.append((name, sid))
        return {'ok': True}

    return adapter.run(role='reviewer', prompt='review evidence', tools=TOOLS, on_session=on_session, dispatch=dispatch), calls


def test_private_pipe(tmp_path, monkeypatch, capfd):
    status, calls = run_peer(tmp_path, monkeypatch, 'normal')
    assert calls == [(op, SESSION) for op in ('bind', 'review_read', 'review_submit')]
    assert status == dict(ok=True, status='completed', session_id=SESSION, turn_id=TURN, submitted=True, denied=11)
    assert PRIVATE not in str(capfd.readouterr())


@pytest.mark.parametrize('mode,code', [('old','ISOLATION_UNCONFIRMED'), ('unsafe','ISOLATION_UNCONFIRMED'),
    ('missing_id','INVALID_HOST_ID'), ('wrong_id','UNEXPECTED_RESPONSE'), ('eof','STREAM_CLOSED'),
    ('bad','INVALID_FRAME'), ('hang','TIMEOUT')])
def test_fail_closed(tmp_path, monkeypatch, mode, code):
    with pytest.raises(CodexAdapterError, match=code):
        run_peer(tmp_path, monkeypatch, mode)


def test_provider_auth_diagnostic(tmp_path, monkeypatch):
    result, _ = run_peer(tmp_path, monkeypatch, 'auth')
    assert result['ok'] is False and result['error'] == 'CODEX_PROVIDER_AUTH_REQUIRED'
    assert PRIVATE not in str(result)


def test_binding_gate(tmp_path, monkeypatch):
    with pytest.raises(CodexAdapterError, match='BIND_FAILED'):
        run_peer(tmp_path, monkeypatch, 'normal', bind=lambda _: {'ok': False})


def test_unlisted_tool_and_unknown_role():
    for role, tools in [('reviewer', [dict(TOOLS[0], name='publish')]), ('main', TOOLS)]:
        with pytest.raises(ValueError):
            CodexAdapter().run(role=role, prompt='test', tools=tools, on_session=None, dispatch=None)


@pytest.mark.skipif(not os.environ.get('DRL_TEST_CODEX_EXE'), reason='set DRL_TEST_CODEX_EXE to trusted native Codex')
def test_native_dynamic_catalog_and_private_turn(capfd):
    """Real app-server, loopback-only fake inference, no account/session credentials."""
    catalogs = []
    dispatched = []

    class Responses(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            data = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            catalogs.append([tool.get('name', tool['type']) for tool in data['tools']])
            rid = 'response-' + str(len(catalogs))
            item = ({'type': 'function_call', 'name': 'review_read', 'call_id': 'read1',
                     'arguments': json.dumps({'ticket_id': 'fixture'})} if len(catalogs) == 1 else {
                    'type': 'message', 'id': 'msg1', 'role': 'assistant', 'content': [{'type': 'output_text', 'text': PRIVATE}]})
            events = [dict(type='response.created', response=dict(id=rid)),
                      dict(type='response.output_item.done', item=item),
                      dict(type='response.completed', response=dict(id=rid, status='completed', output=[]))]
            body = ''.join('data: '+json.dumps(e)+'\n\n' for e in events).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'text/event-stream')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(('127.0.0.1', 0), Responses)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        adapter = CodexAdapter(os.environ['DRL_TEST_CODEX_EXE'], model='gpt-5.4', timeout=35,
                               base_url=f'http://127.0.0.1:{server.server_port}/v1')
        result = adapter.run(role='reviewer', tools=TOOLS, prompt='Read the assigned fixture.',
                             on_session=lambda s: dispatched.append(('bind', s)),
                             dispatch=lambda s, op, a: dispatched.append((op, s)) or {'ok': True})
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
    assert result['ok'] and result['submitted'] is False
    assert dispatched == [('bind', result['session_id']), ('review_read', result['session_id'])]
    assert len(catalogs) == 2 and all(sorted(c) == ['review_read', 'review_submit'] for c in catalogs)
    assert PRIVATE not in str((result, capfd.readouterr()))
