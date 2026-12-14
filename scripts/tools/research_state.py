"""Cooperative research-state writer: prior-byte snapshots, ID preservation, key-stable appends.

Two entry points:

    research_state.py <state> <proposed> --expected-sha256 H
        Commit an already-written candidate file (legacy behaviour).

    research_state.py append <state> --payload-file batch.json [--upsert]
    research_state.py append <state> --payload -            # JSON on stdin
        Atomically append records. Every record gets a persistent ``key`` and a
        stable ``id``; cross-batch references may be written as ``@KEY`` and are
        resolved to real IDs *before* anything touches disk. An unresolvable
        reference aborts the whole batch, so a partial write can never leave a
        dangling evidence edge behind.

Why ``key`` exists: a previous generator appended claims without persisting the
caller's key, so the next batch referenced ``None`` and produced dangling edges
(``C011``/``C015`` pointing at nothing). Keys are now derived, stored on every
record, and are the only reference form the writer accepts from other batches.
"""
import sys as _sys
from pathlib import Path as _Path
_ROOT = _Path(__file__).resolve().parent
while _ROOT.name != "scripts" and _ROOT.parent != _ROOT:
    _ROOT = _ROOT.parent
_SKILL_ROOT = _ROOT.parent
for _p in [_ROOT] + [q for q in _ROOT.rglob("*") if q.is_dir()]:
    _s = str(_p)
    if _s not in _sys.path:
        _sys.path.insert(0, _s)
import _paths


import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

TABLES = ('questions', 'sources', 'claims', 'actions')
ID_PREFIX = {'questions': 'Q', 'sources': 'S', 'claims': 'C', 'actions': 'A'}

# table -> field -> target table (singleton) or (target table, plural list)
REFERENCE_FIELDS = {
    'claims': {'evidence': 'sources', 'depends_on': 'claims'},
    'questions': {'claim_ids': 'claims'},
    'actions': {
        'question_ids': 'questions',
        'result_source_ids': 'sources',
        'new_claim_ids': 'claims',
        'changed_claim_ids': 'claims',
    },
}


class StateError(ValueError):
    """Raised for any condition that must abort a write."""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_state(data):
    value = json.loads(data)
    if not isinstance(value, dict):
        raise StateError('State must be an object')
    for table in TABLES:
        rows = value.get(table, [])
        if not isinstance(rows, list):
            raise StateError(f'{table} must be an array')
        ids = [row.get('id') if isinstance(row, dict) else None for row in rows]
        if any(not isinstance(x, str) or not x for x in ids) or len(ids) != len(set(ids)):
            raise StateError(f'{table} requires unique nonempty string IDs')
    return value


def record_key(table, record):
    """Return the persistent key for a record, deriving one when absent."""
    key = record.get('key')
    if isinstance(key, str) and key.strip():
        return key.strip()
    return f'{ID_PREFIX[table]}#{record["id"]}'


def ensure_keys(state):
    """Backfill keys on loaded state so older files gain stable references."""
    changed = 0
    for table in TABLES:
        for row in state.get(table, []):
            if isinstance(row, dict) and not (isinstance(row.get('key'), str) and row['key'].strip()):
                row['key'] = record_key(table, row)
                changed += 1
    return changed


def next_id(table, existing_ids):
    """Allocate the next zero-padded ID for a table, skipping collisions."""
    prefix = ID_PREFIX[table]
    width = 3
    highest = 0
    for identifier in existing_ids:
        match = re.fullmatch(rf'{prefix}(\d+)', str(identifier))
        if match:
            highest = max(highest, int(match.group(1)))
            width = max(width, len(match.group(1)))
    while True:
        highest += 1
        candidate = f'{prefix}{highest:0{width}d}'
        if candidate not in existing_ids:
            return candidate



def resolve_references(state, table, record, key_index):
    """Resolve every @KEY reference in a record, in place. Returns count resolved."""
    resolved = 0

    def lookup(reference, target):
        nonlocal resolved
        if not isinstance(reference, str):
            return reference
        token = reference.strip()
        if not token.startswith('@'):
            return reference
        name = token[1:]
        if name not in key_index.get(target, {}):
            raise StateError(
                f'{table} record references unknown key @{name} (table {target}); '
                f'known keys: {sorted(key_index.get(target, {}))[:8]}'
            )
        resolved += 1
        return key_index[target][name]

    for field, target in REFERENCE_FIELDS.get(table, {}).items():
        value = record.get(field)
        if isinstance(value, list):
            if field == 'evidence':
                for edge in value:
                    if isinstance(edge, dict) and 'source_id' in edge:
                        edge['source_id'] = lookup(edge['source_id'], 'sources')
            else:
                for index, item in enumerate(value):
                    if isinstance(item, dict):
                        continue
                    value[index] = lookup(item, target)
        elif isinstance(value, str):
            record[field] = lookup(value, target)
    return resolved


def validate_references(state):
    """Reject dangling references after resolution; this is the invariant that broke before."""
    ids = {table: {row['id'] for row in state.get(table, []) if isinstance(row, dict)} for table in TABLES}
    errors = []
    for table in TABLES:
        for row in state.get(table, []):
            if not isinstance(row, dict):
                continue
            for field, target in REFERENCE_FIELDS.get(table, {}).items():
                value = row.get(field)
                if isinstance(value, list):
                    items = [e.get('source_id') for e in value if isinstance(e, dict)] if field == 'evidence' else value
                    for item in items:
                        if item is None:
                            errors.append(f'{row["id"]}.{field}: null reference (unpersisted key)')
                        elif isinstance(item, str) and item not in ids[target]:
                            errors.append(f'{row["id"]}.{field}: unknown {target} id {item}')
                elif isinstance(value, str) and value not in ids[target]:
                    errors.append(f'{row["id"]}.{field}: unknown {target} id {value}')
    return errors


def atomic_write(target, payload_bytes, expected_hash):
    """Replace target with payload_bytes, snapshotting the prior bytes."""
    before = target.read_bytes()
    if expected_hash is not None and digest(before) != expected_hash.lower():
        raise StateError('State changed since the expected hash; reread disk and reconcile')
    history = target.with_name(target.name + '.history')
    history.mkdir(exist_ok=True)
    backup = history / (digest(before) + '.json')
    try:
        with backup.open('xb') as handle:
            handle.write(before)
            handle.flush()
            os.fsync(handle.fileno())
    except FileExistsError:
        if backup.read_bytes() != before:
            raise StateError('History identity collision')
    fd, name = tempfile.mkstemp(prefix=target.name + '.', suffix='.proposed', dir=target.parent)
    temporary = Path(name)
    try:
        with os.fdopen(fd, 'wb') as handle:
            handle.write(payload_bytes)
            handle.flush()
            os.fsync(handle.fileno())
        if target.read_bytes() != before:
            raise StateError('Target changed during commit; reconcile first')
        os.replace(temporary, target)
        temporary = None
        actual = target.read_bytes()
        if actual != payload_bytes:
            raise StateError('Post-write bytes differ; inspect disk and history')
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return {'before_sha256': digest(before), 'after_sha256': digest(payload_bytes), 'bytes': len(payload_bytes),
            'snapshot': str(backup)}


def commit(state_path, candidate_path, expected_hash):
    target = Path(state_path).resolve(strict=True)
    candidate = Path(candidate_path).resolve(strict=True)
    if Path(state_path).is_symlink() or target == candidate:
        raise StateError('Use an ordinary target and a separate proposed file')
    lock = target.with_name(target.name + '.guard-lock')
    lock_fd = None
    try:
        lock_fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        before = target.read_bytes()
        if digest(before) != expected_hash.lower():
            raise StateError('State changed since the expected hash; reread disk and reconcile')
        old = load_state(before)
        after = candidate.read_bytes()
        new = load_state(after)
        dropped = {table: sorted({x['id'] for x in old.get(table, [])} - {x['id'] for x in new.get(table, [])})
                   for table in TABLES}
        dropped = {k: v for k, v in dropped.items() if v}
        if dropped:
            raise StateError('Proposed state drops existing IDs: ' + json.dumps(dropped))
        result = atomic_write(target, after, expected_hash)
        result['scope'] = 'Cooperating writers only; no remote-content or semantic validation'
        return result
    finally:
        if lock_fd is not None:
            os.close(lock_fd)
            lock.unlink(missing_ok=True)


def append_records(state_path, payload, upsert=False, expected_hash=None, skip_conflicts=False):
    """Append records with persisted keys, auto IDs and pre-flight reference resolution."""
    target = Path(state_path).resolve(strict=True)
    if Path(state_path).is_symlink():
        raise StateError('Refuse to write through a symlink')
    lock = target.with_name(target.name + '.guard-lock')
    lock_fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        before = target.read_bytes()
        if expected_hash is not None and digest(before) != expected_hash.lower():
            raise StateError('State changed since the expected hash; reread disk and reconcile')
        state = load_state(before)
        backfilled = ensure_keys(state)

        key_index = {table: {row['key']: row['id'] for row in state.get(table, []) if isinstance(row, dict)}
                     for table in TABLES}
        assigned = {table: set() for table in TABLES}
        assigned_count = {}
        skipped: list[dict] = []
        resolved_total = 0

        for table in TABLES:
            batch = payload.get(table) or []
            if not isinstance(batch, list):
                raise StateError(f'payload.{table} must be an array')
            existing = {row['id'] for row in state.get(table, [])}
            staged = []
            for record in batch:
                if not isinstance(record, dict):
                    raise StateError(f'payload.{table} contains a non-object record')
                record = dict(record)
                identifier = record.get('id')
                if identifier:
                    if identifier in existing and not upsert:
                        raise StateError(f'{table}: id {identifier} already exists (use --upsert to replace)')
                    if identifier in existing:
                        staged.append(record)
                        continue
                else:
                    identifier = next_id(table, existing)
                    record['id'] = identifier
                record['key'] = record_key(table, record)
                if record['key'] in key_index[table] and key_index[table][record['key']] != identifier:
                    # A batch used to fail atomically on one colliding key, so a caller
                    # appending 2 records lost both to a naming slip. --skip-conflicts lets
                    # the rest through and reports what was skipped.
                    if skip_conflicts:
                        skipped.append({"table": table, "key": record['key'],
                                        "reason": f"already bound to {key_index[table][record['key']]}",
                                        "title": str(record.get("title") or "")[:120]})
                        continue
                    raise StateError(f'{table}: key {record["key"]} already bound to {key_index[table][record["key"]]}')
                existing.add(identifier)
                key_index[table][record['key']] = identifier
                assigned[table].add(identifier)
                staged.append(record)
            if not staged:
                continue
            for record in staged:
                resolved_total += resolve_references(state, table, record, key_index)
            table_rows = state.setdefault(table, [])
            by_id = {row['id']: index for index, row in enumerate(table_rows)}
            for record in staged:
                if record['id'] in by_id:
                    table_rows[by_id[record['id']]] = record
                else:
                    table_rows.append(record)
            assigned_count[table] = len(staged)

        problems = validate_references(state)
        if problems:
            raise StateError('Reference validation failed (no write performed): ' + '; '.join(problems[:6]))

        payload_bytes = json.dumps(state, ensure_ascii=False, indent=2).encode('utf-8')
        result = atomic_write(target, payload_bytes, expected_hash)
        result.update({
            'saved': True,
            'appended': assigned_count,
            'skipped_conflicts': skipped,
            'assigned_ids': {table: sorted(ids) for table, ids in assigned.items() if ids},
            'keys_backfilled': backfilled,
            'references_resolved': resolved_total,
            'scope': 'Cooperating writers only; keys persisted so later batches can reference @KEY safely',
        })
        return result
    finally:
        os.close(lock_fd)
        lock.unlink(missing_ok=True)


def remove_records(state_path, ids, table='sources', reason='', force=False, expected_hash=None):
    """Delete records by id, with a reference guard.

    The ledger could only ever grow: a source that turned out to be search pollution (a
    calendar page recorded as "Southeast Asia tariff data") stayed forever, polluting
    gain counters and the red-team packet. Deleting is safe only if nothing still points
    at the record, so any incoming reference refuses the delete unless ``force``.
    """
    target = Path(state_path).resolve(strict=True)
    if Path(state_path).is_symlink():
        raise StateError('Refuse to write through a symlink')
    requested = [str(item).strip() for item in ids if str(item).strip()]
    if not requested:
        raise StateError('remove needs at least one id')
    lock = target.with_name(target.name + '.guard-lock')
    lock_fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        before = target.read_bytes()
        if expected_hash is not None and digest(before) != expected_hash.lower():
            raise StateError('State changed since the expected hash; reread disk and reconcile')
        state = load_state(before)
        rows = state.get(table) or []
        if not isinstance(rows, list):
            raise StateError(f'{table} is not a list')
        present = {str(row.get('id')) for row in rows if isinstance(row, dict)}
        missing = [rid for rid in requested if rid not in present]
        if missing:
            raise StateError(f'{table}: unknown ids {missing}')

        # Incoming references: any claim/action/edge that names a doomed id.
        doomed = set(requested)
        incoming = []
        for other_table in TABLES:
            if other_table == table:
                continue
            for row in state.get(other_table) or []:
                if not isinstance(row, dict):
                    continue
                blob = json.dumps(row, ensure_ascii=False)
                for rid in doomed:
                    if f'"{rid}"' in blob:
                        incoming.append({'table': other_table,
                                         'id': row.get('id'),
                                         'references': rid})
        if incoming and not force:
            raise StateError(
                'refusing to remove referenced records: '
                + '; '.join(f"{row['table']}/{row['id']} -> {row['references']}"
                            for row in incoming[:5])
                + ' (use --force to remove anyway)')

        removed = [row for row in rows if str(row.get('id')) in doomed]
        state[table] = [row for row in rows if str(row.get('id')) not in doomed]
        for other_table in TABLES:
            if other_table == table or not force:
                continue
            kept = []
            for row in state.get(other_table) or []:
                if isinstance(row, dict):
                    blob = json.dumps(row, ensure_ascii=False)
                    if any(f'"{rid}"' in blob for rid in doomed):
                        continue
                kept.append(row)
            state[other_table] = kept

        problems = validate_references(state)
        if problems:
            raise StateError('Reference validation failed (no write performed): '
                             + '; '.join(problems[:6]))
        payload_bytes = json.dumps(state, ensure_ascii=False, indent=2).encode('utf-8')
        result = atomic_write(target, payload_bytes, expected_hash)
        result.update({
            'saved': True,
            'removed': {table: [row.get('id') for row in removed]},
            'removed_count': len(removed),
            'reason': reason,
            'incoming_references_ignored': incoming if force else [],
        })
        return result
    finally:
        os.close(lock_fd)
        lock.unlink(missing_ok=True)


def read_payload(payload_arg, payload_file):
    if payload_file:
        text = Path(payload_file).read_text(encoding='utf-8-sig')
    elif payload_arg == '-':
        text = sys.stdin.read()
    elif payload_arg:
        text = payload_arg
    else:
        raise StateError('append requires --payload JSON, --payload - (stdin) or --payload-file PATH')
    data = json.loads(text)
    if not isinstance(data, dict):
        raise StateError('payload must be a JSON object with sources/claims/actions/questions arrays')
    unknown = set(data) - set(TABLES)
    if unknown:
        raise StateError(f'unknown payload tables: {sorted(unknown)}')
    return data


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if hasattr(sys.stdout, 'reconfigure'):
        try:
            sys.stdout.reconfigure(encoding='utf-8')
        except Exception:
            pass
    try:
        if argv and argv[0] == 'remove':
            parser = argparse.ArgumentParser(
                prog='research_state.py remove',
                description='Delete records by id (refuses when something still references them)')
            parser.add_argument('state')
            parser.add_argument('--ids', required=True,
                                help='comma-separated ids, e.g. S013,S014')
            parser.add_argument('--table', default='sources')
            parser.add_argument('--reason', default='')
            parser.add_argument('--force', action='store_true',
                                help='also drop records that point at the removed ids')
            parser.add_argument('--expected-sha256', default=None)
            args = parser.parse_args(argv[1:])
            ids = [item for item in str(args.ids).split(',') if item.strip()]
            print(json.dumps(remove_records(args.state, ids, table=args.table,
                                            reason=args.reason, force=args.force,
                                            expected_hash=args.expected_sha256),
                             ensure_ascii=False))
            return 0
        if argv and argv[0] == 'append':
            parser = argparse.ArgumentParser(prog='research_state.py append', description=__doc__)
            parser.add_argument('state')
            parser.add_argument('--payload', default=None, help='inline JSON, or - for stdin')
            parser.add_argument('--payload-file', default=None)
            parser.add_argument('--upsert', action='store_true', help='replace records whose id already exists')
            parser.add_argument('--skip-conflicts', action='store_true',
                                help='write the rest instead of failing the whole batch on a key collision')
            parser.add_argument('--expected-sha256', default=None, help='optimistic-concurrency guard')
            args = parser.parse_args(argv[1:])
            print(json.dumps(append_records(args.state, read_payload(args.payload, args.payload_file),
                                            upsert=args.upsert, expected_hash=args.expected_sha256,
                                            skip_conflicts=getattr(args, 'skip_conflicts', False)),
                             ensure_ascii=False))
            return 0
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('state')
        parser.add_argument('proposed', nargs='?')
        parser.add_argument('--expected-sha256', required=False)
        args = parser.parse_args(argv)
        if not args.proposed or not args.expected_sha256:
            parser.error('commit requires <proposed> and --expected-sha256, or use: append <state> --payload ...')
        print(json.dumps(commit(args.state, args.proposed, args.expected_sha256), ensure_ascii=False))
        return 0
    except (StateError, ValueError, OSError) as exc:
        print(json.dumps({'saved': False, 'reason': str(exc)}, ensure_ascii=False))
        return 1


if __name__ == '__main__':
    sys.exit(main())
