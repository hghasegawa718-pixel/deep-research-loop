"""Deterministic public responses for workbench protocol tests; never patched into production."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
BODIES = {
    'https://example.org/archive': 'The catalog records a handwritten letter. It carries no publication date.',
    'https://example.com/index': 'The printed index describes a separate publication, not the manuscript.',
    'https://example.net/correction': 'The revised archive identifies the original correspondent by a signed note.',
    'https://example.edu/dates': 'The university collection places the document in a later series of letters.',
}


def plan(extra=False):
    urls = list(BODIES)[2:] if extra else list(BODIES)[:2]
    return {'objective': 'Cross-check the catalog and the original publication record',
            'sources': [{'url': url, 'title': url.rsplit('/', 1)[-1], 'channel': channel}
                        for url, channel in zip(urls, ['web', 'primary'])]}


def paper(title='Smoke test'):
    return (f'# {title}\n\n## Evidence\n\nThe catalog lists a letter [S001].\n\n'
            'The index describes a publication [S002].\n\nScope limitation: coverage is restricted to the cited records.\n\n## References\n\n'
            '- [S001] Archive. https://example.org/archive\n- [S002] Index. https://example.com/index\n')


def packet():
    return {'mode_evidence': {'origin': 'C2', 'crosscheck': 'C1'}, 'limitations': 'Scope limitation: coverage is restricted to the cited records.', 'hypotheses': [{'text': title, 'falsification': condition} for title, condition in [
        ('A single letter', 'A distinct printed work is located'),
        ('Two related works', 'An inventory proves the works identical'),
        ('Unrelated works', 'A contemporary record explicitly connects the works')]],
        'claims': [
            {'source_id': 'S001', 'quote': 'a handwritten letter', 'text': 'The catalog lists a letter',
             'ratings': ['consistent', 'consistent', 'neutral']},
            {'source_id': 'S002', 'quote': 'a separate publication', 'text': 'The index describes a publication',
             'ratings': ['inconsistent', 'consistent', 'neutral']}]}


def checks(revised=False):
    rows = [('S005', 'the original correspondent', 'The corrected archive identifies the correspondent.'),
            ('S006', 'a later series of letters', 'The collection records a later series.')] if revised else [
            ('S001', 'a handwritten letter', 'The catalog names a manuscript letter.'),
            ('S002', 'a separate publication', 'The index distinguishes a printed work.')]
    return [{'claim_id': f'C{i}', 'source_id': sid, 'quote': q, 'assessment': reason}
            for i, (sid, q, reason) in enumerate(rows, 1)]


def isolated_skill(tmp_path):
    # Exercise actual subprocess and CLI boundaries without a live connection or a production test switch.
    directory = tmp_path / 'portable skill'
    files = ['SKILL.md', 'docs/adapter-audit/ROLES.md', 'assets/docx-theme.json', 'scripts/drl.py', 'scripts/_paths.py']
    for f in files:
        dest = directory / f
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / f, dest)
    for rel in ('scripts/tools', 'scripts/engine', 'scripts/hosts', 'scripts/adapters/runtime',
                'agent_wholly_reach'):
        shutil.copytree(ROOT / rel, directory / rel, ignore=shutil.ignore_patterns('__pycache__', '*.bak', '*.pyc'))
    public = directory / 'scripts/tools/research_public_sources.py'
    with public.open('a', encoding='utf-8') as f:
        f.write('\n\n# Temporary offline transport for this test process only.\n')
        f.write('def fetch_public(url):\n    return ' + repr(BODIES) + '[validate_url(url)].encode()\n')
    return directory
