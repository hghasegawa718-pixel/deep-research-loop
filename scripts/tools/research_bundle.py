"""Build both artifacts in a private directory; publish one verified directory or nothing."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from zipfile import BadZipFile, ZipFile

EXPORTER = Path(__file__).with_name('research_docx_export.py')
NAMES = {'md': 'report.md', 'docx': 'report.docx', 'verification': 'report.export.json'}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_bundle(task: Path, ticket_id: str, article_sha256: str, bundle: dict) -> bool:
    try:
        return _verify_files(task, ticket_id, article_sha256, bundle)
    except (OSError, TypeError, ValueError, AttributeError, KeyError, BadZipFile, RuntimeError):
        return False


def _verify_files(task, ticket_id, article_sha256, bundle):
    if not re.fullmatch(r'[0-9a-f]{24}', ticket_id):
        return False
    base = task / 'deliverables' / ticket_id
    if (bundle.get('ok') is not True or bundle.get('ticket_id') != ticket_id
            or not re.fullmatch(r'v[0-9]{4,}', bundle['revision']) or set(bundle['files']) != set(NAMES)):
        return False
    origin = task / 'manuscript/drafts' / bundle['revision'] / 'article.md'
    if origin.resolve() != origin or digest(origin) != article_sha256:
        return False
    for key, name in NAMES.items():
        path = base / name
        entry = bundle['files'][key]
        if (entry['path'] != str(path) or path.resolve() != path or not path.is_file()
                or path.stat().st_nlink != 1 or entry['sha256'] != digest(path)):
            return False
    info = json.loads((base / NAMES['verification']).read_bytes())
    parity = info['parity']
    if (info.get('ok') is not True or info['source']['sha256'] != article_sha256
            or info['toc']['status'] != bundle['toc_status'] or bundle['pagination_verified'] is not False
            or parity.get('within_1pct') is not True or any(parity[k] for k in
                ('dangling_citations', 'unused_references', 'raw_markdown_residue', 'issues'))):
        return False
    for field, name in (('docx','docx'),('markdown_copy','md')):
        if any(info[field][k] != bundle['files'][name][k] for k in ('path','sha256')):
            return False
    with ZipFile(base / NAMES['docx']) as archive:
        return (bundle['files']['md']['sha256'] == article_sha256 and archive.testzip() is None
                and bool(archive.read('word/document.xml')))


def export_bundle(task: Path, revision: str, article_sha256: str, ticket_id: str) -> dict:
    """Called only after seal verification. Paths are generated, never supplied by a tool."""
    if not re.fullmatch(r'v\d{4,}', revision) or not re.fullmatch('[0-9a-f]{24}', ticket_id):
        raise ValueError('INVALID_BUNDLE_ID')
    article = task / 'manuscript/drafts' / revision / 'article.md'
    state = task / 'research-state.json'
    base = task / 'deliverables'
    target = base / ticket_id
    if (base.resolve() != base or target.exists() or target.is_symlink() or article.resolve() != article
            or state.resolve() != state or digest(article) != article_sha256):
        raise ValueError('BUNDLE_INPUT_CHANGED')
    # An authored image path must not give a text-only workbench arbitrary local file access.
    if re.search(r'!\[|<img\b', article.read_text(encoding='utf-8'), re.I):
        raise ValueError('BUNDLE_EXTERNAL_IMAGE_UNSUPPORTED')
    base.mkdir(exist_ok=True)
    stage = Path(tempfile.mkdtemp(dir=base, prefix='.export-'))
    try:
        out = stage / NAMES['docx']
        cp = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(EXPORTER), '--task', str(task),
                             '--article', str(article), '--state', str(state), '--out', str(out),
                             '--version', revision, '--render', 'none'], capture_output=True, timeout=120)
        if cp.returncode != 0:
            raise ValueError('DOCX_EXPORT_FAILED')
        report = stage / NAMES['verification']
        info = json.loads(report.read_bytes())
        parity = info['parity']
        if (info.get('ok') is not True or info['source']['sha256'] != article_sha256
                or digest(article) != article_sha256 or info['markdown_copy']['sha256'] != article_sha256
                or digest(stage / NAMES['md']) != article_sha256 or info['docx']['sha256'] != digest(out)
                or parity.get('within_1pct') is not True or any(parity[k] for k in
                    ('dangling_citations', 'unused_references', 'raw_markdown_residue', 'issues'))):
            raise ValueError('DOCX_PARITY_FAILED')
        with ZipFile(out) as archive:
            if archive.testzip() is not None or not archive.read('word/document.xml'):
                raise ValueError('DOCX_PACKAGE_INVALID')
        info['docx']['path'] = str(target / NAMES['docx'])
        info['markdown_copy']['path'] = str(target / NAMES['md'])
        report.write_bytes((json.dumps(info, ensure_ascii=False, indent=2) + '\n').encode())
        entries = {k: {'path': str(target / n), 'sha256': digest(stage / n)} for k, n in NAMES.items()}
        os.rename(stage, target)
        return {'ok': True, 'files': entries, 'toc_status': info['toc']['status'],
                'revision': revision, 'ticket_id': ticket_id, 'pagination_verified': False}
    finally:
        if stage.is_dir():
            shutil.rmtree(stage)
