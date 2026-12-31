from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import threading


def test_loopback_review_has_no_tools_and_matches_session(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / 'scripts' / 'hosts'))
    from cli_adapter import review
    requests = []
    class LocalModel(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            requests.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
            audit = {'verdict': 'pass', 'summary': 'fixture', 'findings': []}
            data = json.dumps({'choices': [{'finish_reason': 'stop', 'message': {
                'role': 'assistant', 'content': json.dumps(audit)}}]}).encode()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(data)

    with HTTPServer(('127.0.0.1', 0), LocalModel) as model:
        worker = threading.Thread(target=model.handle_request, daemon=True)
        worker.start()
        sessions = []
        def snapshot(session):
            sessions.append(session)
            return 'immutable paper'
        session, audit = review(snapshot, base_url=f'http://127.0.0.1:{model.server_port}/v1', model='fixture', timeout=5)
        worker.join(timeout=5)
    assert sessions == [session] and audit['verdict'] == 'pass'
    assert requests[0]['messages'][-1]['content'] == 'immutable paper'
    assert 'tools' not in requests[0] and requests[0]['stream'] is False
