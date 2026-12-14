"""Optional explicit claim disposition checks; never semantic approval."""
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
import re
from pathlib import Path
from urllib.parse import urldefrag, urlsplit, urlunsplit

from research_ledger import (REFERENCE_TITLES, REFERENCE_SUFFIX,
                             citation_group, without_fenced_code)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    raw = Path(path).read_bytes()
    return raw, json.loads(raw.decode('utf-8-sig'))


def unmapped_bracket_ids(text):
    """Flag citation-like identifiers outside the explicitly supported S-ID format."""
    text = re.sub(r'`[^`\r\n]+`', '', text)
    found = set()
    for group in re.findall(r'\[([^\[\]\r\n]+)\]', text):
        for token in re.findall(r'\b[A-Z]{1,3}\d{1,6}\b', group):
            if not re.fullmatch(r'S\d{3,}', token):
                found.add(token)
    return sorted(found)


def check(ledger_path, manuscript_path, dispositions_path):
    ledger_raw, ledger = load(ledger_path)
    manuscript_raw = Path(manuscript_path).read_bytes()
    manuscript = manuscript_raw.decode('utf-8-sig')
    _, plan = load(dispositions_path)
    errors, rows = [], []
    if plan.get('ledger_sha256') != sha(ledger_raw):
        errors.append('Disposition ledger binding is stale or missing')
    if plan.get('manuscript_sha256') != sha(manuscript_raw):
        errors.append('Disposition manuscript binding is stale or missing')
    claims = ledger.get('claims', [])
    ids = [c['id'] for c in claims]
    if len(ids) != len(set(ids)):
        errors.append('Duplicate ledger claim IDs')
    declared = plan.get('claims', [])
    if not isinstance(declared, list):
        raise ValueError('claims must be an array')
    by_id = {}
    for item in declared:
        cid = item.get('claim_id')
        if cid not in ids or cid in by_id:
            errors.append('Unknown or duplicate disposition: ' + str(cid))
        else:
            by_id[cid] = item
    # No textual inference: the caller must account for every registered claim.
    for claim in claims:
        cid = claim['id']
        item = by_id.get(cid)
        if item is None:
            errors.append(cid + ': no explicit disposition')
            rows.append({'claim_id': cid, 'status': 'unaccounted'})
            continue
        state = item.get('status')
        if state == 'included':
            excerpt = item.get('excerpt')
            if not isinstance(excerpt, str) or len(excerpt.strip()) < 12:
                errors.append(cid + ': included excerpt missing or too short')
            elif excerpt not in manuscript:
                errors.append(cid + ': included excerpt absent from manuscript')
            # These are literal placement checks, not proof the excerpt states
            # or supports this claim. Human review remains necessary.
        elif state in ('excluded', 'deferred'):
            if not isinstance(item.get('reason'), str) or not item['reason'].strip():
                errors.append(cid + ': exclusion/deferment requires a reason')
        else:
            errors.append(cid + ': invalid disposition status')
        rows.append({'claim_id': cid, 'status': state})
    return {'schema': 'explicit-delivery-coverage-v1',
            'mechanical_pass': not errors, 'errors': errors, 'claims': rows,
            'ledger_sha256': sha(ledger_raw), 'manuscript_sha256': sha(manuscript_raw),
            'scope': 'All registered claim IDs accounted for by explicit declarations, with literal excerpt placement or reasons. Not semantic support, sufficient coverage, source truth, completeness of the ledger, or research approval.'}


def check_references(ledger_path, manuscript_path, require_reference_use=False,
                     min_used_urls=None):
    """Inventory explicit S-ID citations; count placement, never semantic support."""
    ledger_raw, ledger = load(ledger_path)
    data = Path(manuscript_path).read_bytes()
    text = data.decode('utf-8-sig')
    clean = without_fenced_code(text, preserve_offsets=True)
    heading = re.search(
        rf"(?im)^[ \t]{{0,3}}(?:#{{1,6}}[ \t]+{REFERENCE_TITLES}{REFERENCE_SUFFIX}[ \t]*|\*\*{REFERENCE_TITLES}{REFERENCE_SUFFIX}\*\*[ \t]*)\r?$", clean)
    errors, warnings = [], []
    if min_used_urls is not None and (type(min_used_urls) is not int or min_used_urls < 0):
        raise ValueError('min_used_urls must be a nonnegative integer')
    body = without_fenced_code(text[:heading.start()] if heading else text)
    references = without_fenced_code(text[heading.end():] if heading else '')
    used, parse_warnings = set(), []
    for match in re.finditer(r"\[([^\[\]\r\n]+)\]", body):
        ids, notes = citation_group(match[1])
        used.update(ids)
        parse_warnings.extend(notes)
    entries = re.findall(
        r"(?m)^[ \t]*(?:[-*+][ \t]+)?\[(S\d{3,})\](?=[:. \t]|$)", references)
    listed = set(entries)
    if not heading:
        errors.append('No recognized Markdown reference heading; inventory undetermined')
    if heading and not listed:
        errors.append('No canonical S-ID reference entries; supply explicit source mapping')
    numeric_citations = re.findall(r"\[\d+(?:[ ,，;；–-]+\d+)*\]", body)
    if numeric_citations:
        errors.append('Numeric citations require an explicit S-ID mapping; no positional inference')
    unmapped = unmapped_bracket_ids(body)
    if unmapped:
        errors.append('Unmapped bracket identifiers require an explicit S-ID mapping: ' + ', '.join(unmapped))
    source_rows = ledger.get('sources', [])
    sources = {v['id']: v for v in source_rows}
    if len(sources) != len(source_rows):
        errors.append('Duplicate ledger source IDs')
    unknown = sorted((used | listed) - set(sources))
    if unknown:
        errors.append('Unknown source IDs: ' + ', '.join(unknown))
    unused, missing = sorted(listed - used), sorted(used - listed)
    if unused:
        message = 'Listed source IDs absent from body: ' + ', '.join(unused)
        (errors if require_reference_use else warnings).append(message)
    if missing:
        errors.append('Body citations missing reference entries: ' + ', '.join(missing))
    if len(entries) != len(listed):
        warnings.append('Repeated reference entries do not increase unique source count')
    warnings.extend(sorted(set(parse_warnings)))
    if require_reference_use and parse_warnings:
        errors.append('Unresolved citation parsing warnings')
    urls = set()
    for sid in used & set(sources):
        url = sources[sid].get('url')
        if not isinstance(url, str):
            continue
        parts = urlsplit(urldefrag(url)[0])
        if parts.scheme.lower() in ('http', 'https') and parts.netloc:
            urls.add(urlunsplit((parts.scheme.lower(), parts.netloc.lower(),
                                parts.path, parts.query, '')))
    count = len(urls) if heading and not numeric_citations and not unmapped else None
    if min_used_urls is not None:
        if count is None:
            errors.append('Used URL minimum cannot be evaluated for this format')
        elif count < min_used_urls:
            errors.append(f'Used unique HTTP URLs {count} below required {min_used_urls}')
    return {
        'schema': 'explicit-reference-use-v1',
        'mechanical_pass': not errors, 'errors': errors, 'warnings': warnings,
        'reference_heading_found': bool(heading),
        'body_source_ids': sorted(used), 'listed_source_ids': sorted(listed),
        'unused_listed_ids': unused, 'used_ids_without_entries': missing,
        'unknown_source_ids': unknown,
        'unmapped_bracket_ids': unmapped,
        'reference_entry_occurrences': len(entries),
        'unique_listed_source_count': len(listed),
        'unique_used_http_url_count': count,
        'used_http_urls': sorted(urls),
        'ledger_sha256': sha(ledger_raw), 'manuscript_sha256': sha(data),
        'scope': 'Explicit S-ID placement and ledger URL inventory; fragments removed, host/scheme case normalized, query identity retained. Not evidence support, successful reading, independent sources, coverage adequacy, or writing quality.'
    }


def assemble_references(ledger_path, manuscript_path, output_path):
    ledger_raw, ledger = load(ledger_path)
    raw = Path(manuscript_path).read_bytes()
    text = raw.decode('utf-8-sig')
    clean = without_fenced_code(text)
    heading = re.search(
        rf"(?im)^[ \t]{{0,3}}(?:#{{1,6}}[ \t]+{REFERENCE_TITLES}{REFERENCE_SUFFIX}[ \t]*|\*\*{REFERENCE_TITLES}{REFERENCE_SUFFIX}\*\*[ \t]*)\r?$", clean)
    if heading:
        raise ValueError('Existing reference section: retain the original and review it separately')
    if re.search(r"\[\d+(?:[ ,，;；–-]+\d+)*\]", clean):
        raise ValueError('Numeric citations require an explicit source mapping')
    if unmapped_bracket_ids(clean):
        raise ValueError('Unmapped bracket identifiers require an explicit S-ID mapping')
    used, notes = set(), []
    for match in re.finditer(r"\[([^\[\]\r\n]+)\]", clean):
        ids, warnings = citation_group(match[1])
        used.update(ids); notes.extend(warnings)
    if not used or notes:
        raise ValueError('Explicit S-ID citations required without unresolved parsing warnings')
    rows = ledger.get('sources', [])
    sources = {row['id']: row for row in rows}
    if len(rows) != len(sources) or used - set(sources):
        raise ValueError('Duplicate ledger IDs or unknown body citations')
    entries = []
    for sid in sorted(used):
        row = sources[sid]
        title, url = row.get('title'), row.get('url')
        if not isinstance(title, str) or not title.strip() or '\n' in title or '\r' in title:
            raise ValueError('Source title missing or multiline: ' + sid)
        if not isinstance(url, str) or re.search(r'\s', url):
            raise ValueError('Source URL missing or contains whitespace: ' + sid)
        parts = urlsplit(url)
        if parts.scheme.lower() not in ('http', 'https') or not parts.netloc:
            raise ValueError('HTTP source URL required: ' + sid)
        entries.append(f'[{sid}] {title.strip()} — {url}')
    data = (text.rstrip() + '\n\n## 参考资料\n\n' + '\n\n'.join(entries) + '\n').encode('utf-8')
    output = Path(output_path)
    if output.resolve() == Path(manuscript_path).resolve() or output.is_symlink():
        raise ValueError('Use a separate ordinary output file to preserve the original')
    if output.exists():
        if output.read_bytes() != data:
            raise ValueError('Different output already exists; original preserved')
    else:
        with output.open('xb') as handle:
            handle.write(data)
    if output.read_bytes() != data:
        raise ValueError('Post-write output bytes differ')
    return {'schema': 'body-id-reference-assembly-v1', 'mechanical_pass': True,
            'output': str(output), 'source_ids': sorted(used),
            'input_sha256': sha(raw), 'ledger_sha256': sha(ledger_raw),
            'output_sha256': sha(data),
            'scope': 'Body preserved; reference titles and URLs copied from ledger only for explicit cited S-IDs. No semantic support, access, independence, or writing-quality approval.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ledger', required=True)
    p.add_argument('--manuscript', required=True)
    p.add_argument('--dispositions')
    p.add_argument('--references-only', action='store_true',
                   help='Inventory S-ID body citations against the bibliography')
    p.add_argument('--assemble-references', metavar='OUTPUT',
                   help='Preserve a body-only original and append cited ledger references in a separate file')
    p.add_argument('--require-reference-use', action='store_true',
                   help='Treat listed-only IDs and parse warnings as errors')
    p.add_argument('--min-used-urls', type=int,
                   help='Optional task-specific minimum; uses body-cited unique HTTP URLs')
    a = p.parse_args()
    if a.assemble_references and (a.references_only or a.dispositions or a.require_reference_use or a.min_used_urls is not None):
        p.error('--assemble-references is a separate mode')
    if not a.references_only and not a.dispositions and not a.assemble_references:
        p.error('--dispositions is required unless a reference mode is used')
    if not a.references_only and (a.require_reference_use or a.min_used_urls is not None):
        p.error('Reference inventory options require --references-only')
    try:
        result = (assemble_references(a.ledger, a.manuscript, a.assemble_references)
                  if a.assemble_references else
                  check_references(a.ledger, a.manuscript,
                                  a.require_reference_use, a.min_used_urls)
                  if a.references_only else
                  check(a.ledger, a.manuscript, a.dispositions))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result['mechanical_pass'] else 1
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as e:
        print(json.dumps({'mechanical_pass': False, 'error': str(e)}, ensure_ascii=False))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
