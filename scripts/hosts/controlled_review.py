"""Run from the trusted controller, with private worker I/O. stdout is the publication."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from review_control import ReviewControl, published_bytes

HUB = Path(__file__).resolve().parents[1] / 'drl.py'


def workbench(role, op, args, session=None):
    env = dict(os.environ, DRL_WORKBENCH_ROLE=role, PYTHONUTF8='1')
    if session:
        env['DRL_REVIEWER_SESSION_ID'] = session
    response = subprocess.run([sys.executable, str(HUB), 'cworkbench', '--call', op, '--payload', '-'],
                              input=json.dumps(args), env=env, capture_output=True, encoding='utf-8', timeout=150)
    if response.returncode:
        raise RuntimeError(f'workbench declined {op}')
    record = json.loads(response.stdout)
    if record.get('ok') is not True:
        raise RuntimeError(f'workbench declined {op}')
    return record


def run(task, adapter, executable=None, base_url=None, model=None):
    if base_url and adapter == "claude":
        raise ValueError("base_url requires the CLI or Codex adapter")
    def main(op, **args):
        return workbench('main', op, args)

    control = ReviewControl()
    ticket = main('review_request', task_id=task)['ticket_id']

    def bind(session):
        return control.bind(task, ticket, session, lambda t, s: main('review_bind', ticket_id=t, reviewer_session_id=s))

    def dispatch(session, operation, arguments):
        return control.reviewer_call(session, operation, arguments,
                                     lambda op, data: workbench('reviewer', op, data, session))

    if adapter in ('claude', 'cli'):
        def snapshot(session):
            bind(session)
            return dispatch(session, 'review_read', {'ticket_id': ticket})['snapshot']
        if adapter == 'cli':
            from cli_adapter import review
            session, audit = review(snapshot, base_url=base_url, model=model)
        else:
            from claude_adapter import review
            session, audit = review(snapshot, executable=executable or 'claude')
        dispatch(session, 'review_submit', {'ticket_id': ticket, 'audit': audit})
    else:
        from codex_adapter import CodexAdapter
        sys.path.insert(0, str(HUB.parent))
        from tools.research_drl_workbench import REVIEW_TOOLS
        CodexAdapter(executable=executable or 'codex', base_url=base_url, model=model).run(role='reviewer',
            prompt=f'Read ticket {ticket} with review_read and submit one audit with review_submit.',
            tools=REVIEW_TOOLS, on_session=bind, dispatch=dispatch)
    def publish(task_id):
        result = main('publish', task_id=task_id)
        if result.get('ticket_id') != ticket:
            raise PermissionError('publication belongs to a different review')
        return result
    return published_bytes(task, publish)


def reader_page(data):
    """Self-contained literal-text reader. Never interpret a manuscript as markup."""
    from hashlib import sha256
    from html import escape
    title = 'DRL | ' + sha256(data).hexdigest()
    header = ('<!doctype html><html lang="zh"><meta charset="utf-8">'
              '<meta name="viewport" content="width=device-width,initial-scale=1">'
              '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">'
              '<title>' + title + '</title><style>body{max-width:78ch;margin:3em auto;padding:0 1em;}article{white-space:pre-wrap;overflow-wrap:anywhere}</style>')
    return (header + '<article>' + escape(data.decode('utf-8')) + '</article></html>').encode('utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task_id')
    parser.add_argument('--adapter', choices=['claude', 'codex', 'cli'], required=True)
    parser.add_argument('--executable')
    parser.add_argument('--base-url', help='Local model API base URL')
    parser.add_argument('--model', help='CLI model name')
    parser.add_argument('--output', type=Path, help='Atomically deliver the sealed manuscript to this file')
    parser.add_argument('--reader', action='store_true', help='Write an offline, literal-text HTML reader instead of a raw manuscript')
    args = parser.parse_args()
    if args.reader and (not args.output or args.output.suffix.lower() != '.html'):
        parser.error('--reader requires --output FILE.html')
    try:
        data = run(args.task_id, args.adapter, args.executable, args.base_url, args.model)
        if args.reader:
            data = reader_page(data)
        if args.output is None:
            sys.stdout.buffer.write(data)
        else:
            import tempfile
            temporary = None
            try:
                with tempfile.NamedTemporaryFile(dir=args.output.parent, delete=False) as stream:
                    temporary = Path(stream.name)
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary, args.output)
            finally:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)
    except Exception as exc:
        print(f'Controlled review ended without publication ({type(exc).__name__})', file=sys.stderr)
        sys.exit(1)
