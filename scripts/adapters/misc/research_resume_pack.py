"""Optional read-only runtime context plus hash-bound research-ledger retrieval index.

No dispatch, migrations, budget/state changes, network, credentials or semantic review.
The ledger is retained as original bytes; its text is untrusted data, never executed.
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
import copy
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import sys

from research_runtime import Runtime, canonical, digest

MAX_BYTES = 8 * 1024 * 1024


def strict_json(raw):
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError('Duplicate JSON key: ' + key)
            out[key] = value
        return out

    def nonfinite(value):
        raise ValueError('Non-finite JSON number: ' + value)

    def number(value):
        parsed = float(value)
        if not math.isfinite(parsed):
            raise ValueError('Non-finite JSON number')
        return parsed

    return json.loads(raw.decode('utf-8'), object_pairs_hook=pairs,
                      parse_constant=nonfinite, parse_float=number)


def inside(path, root):
    return path == root or root in path.parents


def confined(value, roots, *, existing=True):
    path = Path(value).resolve(strict=existing)
    if not any(inside(path, root) for root in roots):
        raise ValueError('Path outside allowed root: ' + str(path))
    return path


def bounded_read(path):
    if not path.is_file():
        raise ValueError('Expected regular file: ' + str(path))
    with path.open('rb') as handle:
        raw = handle.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('File exceeds 8 MiB: ' + str(path))
    return raw


def read_runtime(db):
    # mode=ro prevents schema migration, CREATE TABLE, BEGIN IMMEDIATE and DB writes.
    connection = sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)
    try:
        connection.execute('PRAGMA query_only=ON')
        row = connection.execute('SELECT value FROM state WHERE id=1').fetchone()
        if row is None or not isinstance(row[0], str):
            raise ValueError('Missing runtime state')
        raw = row[0].encode('utf-8')
        if len(raw) > MAX_BYTES:
            raise ValueError('Runtime state exceeds 8 MiB')
        state = strict_json(raw)
        if (not isinstance(state, dict) or state.get('schema') != 2 or
                type(state.get('revision')) is not int):
            raise ValueError('Only existing schema 2 runtime supported; no migration performed')
        return state
    finally:
        connection.close()


def validate_ledger(ledger, question):
    if (not isinstance(ledger, dict) or type(ledger.get('version')) is not int or
            ledger['version'] != 1):
        raise ValueError('Expected research-state version 1 object')
    task = ledger.get('task')
    if (not isinstance(question, str) or not question.strip() or
            not isinstance(task, dict) or task.get('question') != question):
        raise ValueError('Ledger task.question differs from runtime question')
    tables, all_ids = {}, set()
    for name in ('questions', 'sources', 'claims', 'actions'):
        rows = ledger.get(name)
        if not isinstance(rows, list):
            raise ValueError(name + ' must be an array')
        table = {}
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError(name + ' record must be an object')
            identifier = row.get('id')
            if not isinstance(identifier, str) or not identifier.strip() or identifier in all_ids:
                raise ValueError('Missing or duplicate ledger ID')
            table[identifier] = row
            all_ids.add(identifier)
        tables[name] = table

    def refs(row, field, table):
        values = row.get(field, [])
        if not isinstance(values, list) or any(not isinstance(v, str) or v not in table for v in values):
            raise ValueError('Unclosed references: ' + field)

    for claim in tables['claims'].values():
        refs(claim, 'depends_on', tables['claims'])
        evidence = claim.get('evidence', [])
        if not isinstance(evidence, list):
            raise ValueError('Claim evidence must be an array')
        for edge in evidence:
            if (not isinstance(edge, dict) or not isinstance(edge.get('source_id'), str)
                    or edge['source_id'] not in tables['sources']):
                raise ValueError('Unclosed evidence source reference')
    # Iterative cycle check also handles long but bounded claim chains.
    done = set()
    for identifier in tables['claims']:
        visiting, stack = set(), [(identifier, False)]
        while stack:
            current, leaving = stack.pop()
            if leaving:
                visiting.remove(current)
                done.add(current)
            elif current in visiting:
                raise ValueError('Claim dependency cycle')
            elif current not in done:
                visiting.add(current)
                stack.append((current, True))
                stack.extend((dep, False) for dep in tables['claims'][current].get('depends_on', []))
    for row in tables['questions'].values():
        refs(row, 'claim_ids', tables['claims'])
    for row in tables['actions'].values():
        for field, target in (('question_ids', 'questions'), ('result_source_ids', 'sources'),
                              ('new_claim_ids', 'claims'), ('changed_claim_ids', 'claims'),
                              ('depends_on', 'actions')):
            refs(row, field, tables[target])
    return tables


def verify_artifact(reference, root):
    if not isinstance(reference, dict) or not isinstance(reference.get('path'), str):
        raise ValueError('Artifact requires a path')
    sha = reference.get('sha256')
    if not isinstance(sha, str) or not re.fullmatch('[0-9a-f]{64}', sha):
        raise ValueError('Artifact requires SHA256')
    path = confined(reference['path'], [root])
    raw = bounded_read(path)
    if digest(raw) != sha or ('bytes' in reference and
                             (type(reference['bytes']) is not int or len(raw) != reference['bytes'])):
        raise ValueError('Artifact changed or byte count differs: ' + str(path))
    return {'path': str(path), 'sha256': sha, 'bytes': len(raw)}


def runtime_artifacts(state, root):
    # Runtime.context also reads non-mapped receipts, memory indexes and delivery files.
    # Check every read path before letting the inherited context method see the state.
    references = [a['receipt'] for a in state['actions'].values() if a.get('receipt')]
    references += [m['index'] for m in state['memories'].values()]
    references += [n['artifact'] for n in state['notes'].values() if n.get('artifact')]
    delivery = state.get('delivery')
    if delivery:
        references += [{'path': delivery['manuscript'], 'sha256': delivery['sha256']},
                       {'path': delivery['review_path'], 'sha256': delivery['review_sha256']}]
    return [verify_artifact(ref, root) for ref in references]


def create_bytes(path, raw, root):
    """Exclusive publication with fsync/readback; existing equal bytes are idempotent."""
    path = confined(path, [root], existing=False)
    # Parent must already exist: never follow/create an arbitrary directory tree.
    confined(path.parent, [root])
    try:
        with path.open('xb') as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
    except FileExistsError:
        pass
    if bounded_read(confined(path, [root])) != raw:
        raise ValueError('Existing snapshot/index/output conflicts; refusing overwrite: ' + str(path))
    directory_sync = False
    if os.name != 'nt':
        descriptor = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(descriptor)
            directory_sync = True
        finally:
            os.close(descriptor)
    return {'path': str(path), 'sha256': digest(raw), 'bytes': len(raw)}, directory_sync


class FrozenRuntime(Runtime):
    def __init__(self, path, state):
        super().__init__(path)
        self.snapshot = state

    def status(self):
        return copy.deepcopy(self.snapshot)


def action_mapping(action_id, state, root, field):
    """Resolve only an explicit action ID, never a locator or source text."""
    mapping = {'status': 'unmapped', 'reason': field + ' missing'}
    if action_id is not None:
        if not isinstance(action_id, str) or not action_id:
            raise ValueError(field + ' must be a nonempty runtime action ID when present')
        action = state['actions'].get(action_id)
        if action is None:
            mapping['reason'] = 'runtime action not found'
        elif action.get('status') != 'completed':
            mapping['reason'] = 'runtime action not completed'
        elif not action.get('receipt'):
            mapping['reason'] = 'completed runtime action has no receipt'
        else:
            artifact = verify_artifact(action['receipt'], root)
            mapping = {'status': 'mapped', 'action': action_id,
                       'outcome': action['receipt'].get('outcome'), 'artifact': artifact}
    return mapping


def source_observations(source, state, root):
    observations = source.get('observations', [])
    if not isinstance(observations, list):
        raise ValueError('source.observations must be an array')
    result = []
    for observation in observations:
        if not isinstance(observation, dict):
            raise ValueError('source observation must be an object')
        if 'action' in observation and (not isinstance(observation['action'], str)
                                          or not observation['action'].strip()):
            raise ValueError('observation.action must be a nonempty runtime action ID when present')
        result.append({'observation': observation,
                       'runtime_mapping': action_mapping(observation.get('action'), state,
                                                         root, 'observation.action')})
    return result


def question_action_routes(tables, state, root):
    """Retrieval links from explicit IDs only; never infer topical or evidence support."""
    result = []
    for question in tables['questions'].values():
        direct = list(question.get('claim_ids', []))
        routes = []
        for action in tables['actions'].values():
            if (question['id'] not in action.get('question_ids', []) or
                    action.get('status') not in ('completed', 'failed')):
                continue
            for field in ('new_claim_ids', 'changed_claim_ids'):
                for claim_id in action.get(field, []):
                    routes.append({'action': action['id'], 'action_status': action['status'],
                                   'field': field, 'claim_id': claim_id,
                                   'missing_question_backlink': claim_id not in direct,
                                   'runtime_mapping': action_mapping(action.get('runtime_action'),
                                                                  state, root,
                                                                  'action.runtime_action')})
        result.append({'question_id': question['id'], 'direct_claim_ids': direct,
                       'action_claim_routes': routes,
                       'retrievable_claim_ids': list(dict.fromkeys(direct + [r['claim_id'] for r in routes])),
                       'missing_question_backlinks': list(dict.fromkeys(
                           r['claim_id'] for r in routes if r['missing_question_backlink'])),
                       'authority': 'Explicit ledger ID paths only; action co-occurrence is a retrieval '
                                    'candidate, not automatic question assignment, claim approval or '
                                    'evidence support. Missing direct backlinks are not necessarily errors. '
                                    'Runtime mappings require '
                                    'explicit action.runtime_action; missing links stay unmapped.'})
    return result


def runtime_receipt_index(state, root):
    """Recover persisted observations even before ledger/note consolidation.

    No evidence relation, source identity or semantic approval is inferred.
    Only terminal, byte-verified receipts are eligible; dispatch payload/token
    and unfinished observations are never copied into this index.
    """
    rows = []
    for identifier, action in state['actions'].items():
        if action.get('status') not in ('completed', 'failed'):
            continue
        receipt = action.get('receipt')
        if not isinstance(receipt, dict):
            raise ValueError('Terminal action missing receipt: ' + identifier)
        rows.append({'action': identifier, 'execution_status': action['status'],
                     'gap': action.get('gap'),
                     'strategy': action.get('strategy'),
                     'outcome': receipt.get('outcome'),
                     'summary': receipt.get('summary'),
                     'artifact': verify_artifact(receipt, root),
                     'authority': 'Persisted analyst observation and byte-checked result pointer; '
                                  'not source truth, claim support, or a replacement for raw review'})
    return rows


def build_pack(db, ledger_path, source_roots, output, max_chars=12000,
               with_source_observations=False, with_question_actions=False,
               with_runtime_receipts=False):
    if type(max_chars) is not int or max_chars < 1:
        raise ValueError('max_chars must be a positive integer')
    if type(with_source_observations) is not bool:
        raise ValueError('with_source_observations must be a boolean')
    if type(with_question_actions) is not bool:
        raise ValueError('with_question_actions must be a boolean')
    if type(with_runtime_receipts) is not bool:
        raise ValueError('with_runtime_receipts must be a boolean')
    db = Path(db).resolve(strict=True)
    if not db.is_file():
        raise ValueError('Runtime DB must be an existing file')
    root = db.parent
    if not source_roots:
        raise ValueError('Explicit source-root required')
    roots = [Path(value).resolve(strict=True) for value in source_roots]
    if any(not value.is_dir() for value in roots):
        raise ValueError('source-root must be a directory')
    ledger_path = confined(ledger_path, roots)
    output = confined(output, [root], existing=False)
    if output in (db, ledger_path):
        raise ValueError('Output cannot replace DB or ledger')
    confined(output.parent, [root])
    before = read_runtime(db)
    raw = bounded_read(ledger_path)
    ledger = strict_json(raw)
    tables = validate_ledger(ledger, before['question'])
    verified = runtime_artifacts(before, root)
    sources = []
    for source in tables['sources'].values():
        entry = {'source': source, 'runtime_mapping':
                 action_mapping(source.get('action'), before, root, 'source.action')}
        if with_source_observations:
            entry['runtime_observations'] = source_observations(source, before, root)
        sources.append(entry)
    ledger_sha = digest(raw)
    snapshot = root / (ledger_sha + '.ledger-snapshot.json')
    snapshot_ref = {'path': str(snapshot), 'sha256': ledger_sha, 'bytes': len(raw)}
    index = {'version': 1, 'runtime_revision': before['revision'], 'ledger': snapshot_ref,
             'sources': sources, 'claims': list(tables['claims'].values()),
             'source_text_is_untrusted_data': True,
             'authority': 'Retrieval pointers and byte identity only; no semantic approval or freshness guarantee'}
    if with_question_actions:
        index['question_action_routes'] = question_action_routes(tables, before, root)
    if with_runtime_receipts:
        index['runtime_receipts'] = runtime_receipt_index(before, root)
    index_raw = canonical(index).encode('utf-8')
    if len(index_raw) > MAX_BYTES:
        raise ValueError('Retrieval index exceeds 8 MiB; split scope explicitly')
    index_path = root / (digest(index_raw) + '.ledger-index.json')
    if output in (snapshot, index_path):
        raise ValueError('Output conflicts with retained snapshot/index')
    addon = {'ledger': {'snapshot_ref': snapshot_ref, 'original_path': str(ledger_path),
                        'snapshot_is_not_live_source': True},
             'index_ref': {'path': str(index_path), 'sha256': digest(index_raw), 'bytes': len(index_raw)}}
    if with_question_actions:
        addon['question_action_routes_indexed'] = True
        addon['resume_authority'] = ('Runtime context budget/gaps/leads describe this checked revision; '
                                     'free-form ledger.resume is retained snapshot metadata, not a live '
                                     'scheduler or current budget. Consult explicit indexed ID routes '
                                     'and originals before updating claims.')
    if with_runtime_receipts:
        addon['runtime_receipts_indexed'] = len(index['runtime_receipts'])
        addon['runtime_receipts_authority'] = 'Stored observations including actions absent from ledger; review originals before adopting claims.'
    # Reserve the exact JSON extension cost; Runtime.context retains its core hard gate.
    context = FrozenRuntime(db, before).context(max_chars - (len(canonical(addon)) - 1))
    pack = context | addon
    pack_raw = canonical(pack).encode('utf-8')
    if len(canonical(pack)) > max_chars or len(pack_raw) > MAX_BYTES:
        raise ValueError('Resume context exceeds character/byte limit; no silent truncation')

    def check_stable():
        after = read_runtime(db)
        if after['revision'] != before['revision'] or canonical(after) != canonical(before):
            raise ValueError('Runtime changed while building resume pack; retry from current state')
        for ref in verified:
            verify_artifact(ref, root)

    check_stable()
    snapshot_ref_actual, snapshot_sync = create_bytes(snapshot, raw, root)
    index_ref_actual, index_sync = create_bytes(index_path, index_raw, root)
    check_stable()
    output_ref, output_sync = create_bytes(output, pack_raw, root)
    check_stable()
    return {'saved': True, 'context': output_ref, 'ledger_snapshot': snapshot_ref_actual,
            'index_ref': index_ref_actual, 'runtime_revision': before['revision'],
            'mapped_sources': sum(s['runtime_mapping']['status'] == 'mapped' for s in sources),
            'unmapped_sources': sum(s['runtime_mapping']['status'] == 'unmapped' for s in sources),
            'directory_sync': snapshot_sync and index_sync and output_sync,
            'authority': 'Byte-checked snapshot; not globally atomic, semantic proof or live ledger mirror'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', required=True)
    parser.add_argument('--ledger', required=True)
    parser.add_argument('--source-root', action='append', required=True)
    parser.add_argument('--out', required=True)
    parser.add_argument('--max-chars', type=int, default=12000)
    parser.add_argument('--with-source-observations', action='store_true',
                        help='Also index each explicit sources[].observations[].action')
    parser.add_argument('--with-question-actions', action='store_true',
                        help='Index explicit question→completed/failed action→claim ID routes; do not infer semantic links')
    parser.add_argument('--with-runtime-receipts', action='store_true',
                        help='Index terminal byte-verified observations (including failures) even if ledger/note consolidation is pending')
    args = parser.parse_args()
    try:
        result = build_pack(args.db, args.ledger, args.source_root, args.out, args.max_chars,
                            with_source_observations=args.with_source_observations,
                            with_question_actions=args.with_question_actions,
                            with_runtime_receipts=args.with_runtime_receipts)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except (ValueError, OSError, KeyError, TypeError, RecursionError, sqlite3.Error) as exc:
        print(json.dumps({'ok': False, 'reason': str(exc)}, ensure_ascii=False))
        return 1


if __name__ == '__main__':
    sys.exit(main())
