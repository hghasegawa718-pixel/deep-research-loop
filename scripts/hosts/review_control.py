"""Per-run authorization for a controller that owns the worker transport and display.

The controller supplies the session identifier from its transport. Never take that
identifier, the dispatch callback or the publication record from model messages.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from threading import RLock


@dataclass(frozen=True)
class Assignment:
    task: str
    ticket: str
    session: str


class ReviewControl:
    def __init__(self):
        self._lock = RLock()
        self._sessions = {}
        self._tickets = set()

    def bind(self, task, ticket, session, bind_ticket):
        with self._lock:
            if not all(isinstance(v, str) and v.strip() for v in (task, ticket, session)):
                raise ValueError('missing assignment identity')
            row = Assignment(task, ticket, session)
            if self._sessions.get(session) == row:
                return row
            if session in self._sessions or ticket in self._tickets:
                raise PermissionError('assignment already in use')
            result = bind_ticket(ticket, session)
            if result.get('ok') is not True:
                raise PermissionError('workbench declined binding')
            self._sessions[session] = row
            self._tickets.add(ticket)
            return row

    def reviewer_call(self, session, operation, arguments, dispatch):
        with self._lock:
            row = self._sessions.get(session)
            if row is None or operation not in ('review_read', 'review_submit'):
                raise PermissionError('reviewer operation denied')
            if not isinstance(arguments, dict) or arguments.get('ticket_id') != row.ticket:
                raise PermissionError('ticket does not match assignment')
            fields = {'ticket_id'} if operation == 'review_read' else {'ticket_id', 'audit'}
            if set(arguments) != fields:
                raise ValueError('unexpected operation fields')
            result = dispatch(operation, arguments)
            if operation == 'review_submit' and result.get('ok') is True:
                del self._sessions[session]
            return result


def published_bytes(task, publish):
    """Render only bytes retrieved directly from the controller-owned workbench."""
    record = publish(task)
    if (record.get('ok') is not True or record.get('task_id') != task
            or record.get('seal_accepted') is not True or record.get('seal_status') != 'sealed'
            or record.get('acceptance_scope') != 'workbench-seal'):
        raise PermissionError('verified publication required')
    text = record.get('artifact_text')
    if not isinstance(text, str):
        raise ValueError('missing publication content')
    data = text.encode('utf-8')
    if sha256(data).hexdigest() != record.get('article_sha256'):
        raise ValueError('publication digest mismatch')
    return data
