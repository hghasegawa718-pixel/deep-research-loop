"""Optional cooperating-role host setup and idle phase changes; no model/network tools."""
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
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def save(path, value):
    with path.open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def pins(workspace):
    config = read(workspace / 'harness/host-manifest.json')
    frozen = workspace / config['frozen_directory']
    manifest = workspace / 'frozen-manifest.json'
    if sha(manifest) != config['frozen_manifest_sha256']:
        raise ValueError('Task source manifest changed')
    for name, expected in read(manifest)['files'].items():
        source = (frozen / name).resolve(strict=True)
        if not source.is_relative_to(frozen.resolve()) or sha(source) != expected:
            raise ValueError('Frozen source changed')
    for name, key in [('research-host.cjs', 'host_sha256'),
                      ('cooperative-ledger-host.py', 'ledger_gate_sha256')]:
        if sha(workspace / 'harness' / name) != config[key]:
            raise ValueError('Pinned task host changed')
    return config, frozen


def runtime(workspace, frozen, args):
    result = subprocess.run([sys.executable, '-B', '-X', 'utf8',
                             str(frozen / 'scripts/research_runtime.py'), '--db',
                             str(workspace / 'skill/runtime.sqlite'), *args],
                            capture_output=True, text=True, encoding='utf-8')
    if result.returncode:
        raise ValueError('Runtime command refused; original workspace retained: ' + result.stderr[-600:])
    return json.loads(result.stdout)


def init(args):
    import re
    source = Path(args.skill).resolve(strict=True) if args.skill else _SKILL_ROOT
    question = Path(args.question_file).read_text(encoding='utf-8-sig').strip()
    actors = read(Path(args.roles))
    operations = read(Path(args.operations))
    if not question or not isinstance(actors, dict) or not actors or len(actors) > 10:
        raise ValueError('Nonempty question and 1–10 explicitly configured roles required')
    prefixes = []
    for name, rule in actors.items():
        if (not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,31}', name)
                or not isinstance(rule, dict) or not re.fullmatch(r'[0-9]', str(rule.get('prefix', '')))):
            raise ValueError('Role names and unique one-digit ID prefixes required')
        prefixes.append(str(rule['prefix']))
        if 'max_calls' in rule and (type(rule['max_calls']) is not int or rule['max_calls'] < 1):
            raise ValueError('Role cap must be a positive dispatch count')
    if len(set(prefixes)) != len(prefixes) or args.coordinator not in actors:
        raise ValueError('Unique prefixes and an existing coordinating role required')
    active = args.active or [args.coordinator]
    if len(set(active)) != len(active) or not set(active).issubset(actors):
        raise ValueError('Active roles must be distinct configured roles')
    if (not isinstance(operations, dict) or not operations
            or any(not isinstance(k, str) or not k or not isinstance(v, list) or not v
                   or any(not isinstance(kind, str) or not kind for kind in v)
                   for k, v in operations.items())):
        raise ValueError('Explicit capability -> allowed kind arrays required')
    if not 0 <= args.reserve < args.budget or args.max_inflight < 1:
        raise ValueError('Invalid shared budget, reserve or concurrency')
    workspace = Path(args.workspace).resolve()
    if workspace.is_relative_to(source) or source.is_relative_to(workspace):
        raise ValueError('Task workspace must be separate from Skill source')
    if not (source / 'SKILL.md').is_file():
        raise ValueError('Explicit Skill source required')
    sources = [p for p in source.rglob('*') if p.is_file()
               and '__pycache__' not in p.parts and p.suffix != '.pyc']
    if len(sources) > 256 or sum(p.stat().st_size for p in sources) > 32 * 1024 * 1024:
        raise ValueError('Select the bounded Skill source folder, not a data directory')
    for path in sources:
        if path.is_symlink() or not path.resolve(strict=True).is_relative_to(source):
            raise ValueError('Ordinary Skill source files required')
    workspace.mkdir(parents=True, exist_ok=False)  # Never reinitialize an existing task.
    frozen = workspace / 'frozen-skill'
    for path in sources:
        target = frozen / path.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    harness, study = workspace / 'harness', workspace / 'skill'
    harness.mkdir(); study.mkdir()
    shutil.copyfile(frozen / 'scripts/research_cooperative_host.cjs', harness / 'research-host.cjs')
    shutil.copyfile(frozen / 'scripts/research_cooperative_ledger.py', harness / 'cooperative-ledger-host.py')
    save(workspace / 'frozen-manifest.json', {'files': {p.relative_to(frozen).as_posix(): sha(p)
                                                   for p in frozen.rglob('*') if p.is_file()}})
    save(harness / 'host-manifest.json', {
        'host_sha256': sha(harness / 'research-host.cjs'),
        'ledger_gate_sha256': sha(harness / 'cooperative-ledger-host.py'),
        'frozen_manifest_sha256': sha(workspace / 'frozen-manifest.json'),
        'frozen_directory': 'frozen-skill', 'budget': args.budget,
        'max_inflight': args.max_inflight, 'actors': actors,
        'coordinator_actor': args.coordinator, 'operations': operations,
        'python_executable': sys.executable,
    })
    save(study / 'phase.json', {'status': 'research', 'allowed_actors': active,
                               'parent_owns_phase': True})
    save(study / 'research-state.json', {
        'version': 1, 'task': {'question': question, 'phase': 'researching'},
        'questions': [], 'sources': [], 'claims': [], 'actions': [],
        'delivery': {'status': 'draft'},
    })
    (workspace / 'question.txt').write_text(question + '\n', encoding='utf-8')
    command = ['init', '--question', question, '--budget', str(args.budget),
               '--reserve', str(args.reserve), '--max-inflight', str(args.max_inflight),
               '--source-root', str(study)]
    for capability in operations:
        command += ['--capability', capability]
    for name, rule in actors.items():
        if 'max_calls' in rule:
            command += ['--actor-limit', name + '=' + str(rule['max_calls'])]
    runtime(workspace, frozen, command)
    return {'created': True, 'workspace': str(workspace), 'phase_sha256': sha(study / 'phase.json'),
            'budget': args.budget, 'reserve': args.reserve, 'max_inflight': args.max_inflight,
            'active_roles': active, 'network_or_model_started': False,
            'host': str(harness / 'research-host.cjs')}


def phase(args):
    workspace = Path(args.workspace).resolve(strict=True)
    config, frozen = pins(workspace)
    if len(set(args.active)) != len(args.active) or not set(args.active).issubset(config['actors']):
        raise ValueError('Only configured distinct roles can be activated')
    if args.status != 'research' and args.active:
        raise ValueError('Non-research phase cannot grant dispatch permission')
    state = runtime(workspace, frozen, ['status'])
    if any(a['status'] in ('running', 'uncertain') for a in state['actions'].values()):
        raise ValueError('In-flight/uncertain action remains; inspect original action, do not replay')
    target = workspace / 'skill/phase.json'
    if sha(target) != args.expected_phase_sha256:
        raise ValueError('Phase changed; reread rather than retrying stale transition')
    proposal = workspace / 'skill' / ('phase-proposal-' + args.expected_phase_sha256 + '.json')
    save(proposal, {'status': args.status, 'allowed_actors': args.active,
                    'parent_owns_phase': True, 'stage': args.stage})
    spec = importlib.util.spec_from_file_location('cooperative_phase_writer', frozen / 'scripts/research_state.py')
    writer = importlib.util.module_from_spec(spec); spec.loader.exec_module(writer)
    receipt = writer.commit(target, proposal, args.expected_phase_sha256)
    return {'saved': True, 'phase_sha256': sha(target), 'receipt': receipt,
            'scope': 'Idle runtime plus cooperative CAS only; caller must separately verify actual workers stopped'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='op', required=True)
    new = sub.add_parser('init')
    for name in ['workspace', 'question-file', 'roles', 'operations']:
        new.add_argument('--' + name, required=True)
    new.add_argument('--skill')
    new.add_argument('--coordinator', default='coordinator')
    new.add_argument('--active', action='append')
    new.add_argument('--budget', type=int, required=True)
    new.add_argument('--reserve', type=int, required=True)
    new.add_argument('--max-inflight', type=int, default=1)
    change = sub.add_parser('phase')
    for name in ['workspace', 'expected-phase-sha256', 'stage']:
        change.add_argument('--' + name, required=True)
    change.add_argument('--status', choices=['research', 'review', 'stopped'], required=True)
    change.add_argument('--active', action='append', default=[])
    args = parser.parse_args()
    try:
        result = init(args) if args.op == 'init' else phase(args)
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(json.dumps({'saved': False, 'error': str(error)}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
