"""Audit an explicit public-community comparison table; never infer opinion or truth.

No network, platform login, scraping or automatic content classification. The caller
records short observations and attribution, then reviews the retained originals.
"""
from __future__ import annotations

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
import datetime as dt
import hashlib
import ipaddress
import json
from pathlib import Path
import re
from urllib.parse import parse_qsl, unquote, urlsplit, urlunsplit

VOICE = {'post_body', 'nested_repost', 'comment', 'recommendation', 'aggregation', 'unknown'}
ATTRIBUTION = {'author', 'quoted_speaker', 'unassigned'}
ORIGINS = {'original', 'mirror', 'index', 'retrospective', 'unknown'}
STAGES = {'call_to_action', 'self_report', 'observed_output', 'official_response', 'official_order', 'none', 'unknown'}
BASES = {'visible_text', 'author_report', 'visible_artifact', 'attributed_report', 'official_record', 'unknown'}
STAGE_BASES = {
    'call_to_action': {'visible_text', 'official_record'},
    'self_report': {'author_report'},
    'observed_output': {'visible_artifact', 'official_record'},
    'official_response': {'attributed_report', 'official_record'},
    'official_order': {'official_record'},
    'none': BASES,
    'unknown': BASES,
}
MAX_INPUT = 4 * 1024 * 1024


def digest(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def canonical_json(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')


def text(value, name, limit=1600):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or '\x00' in value:
        raise ValueError(f'{name}: expected nonempty text up to {limit} characters')
    return value.strip()


def public_url(value):
    """Bounded public HTTP(S) identity, with obvious session/tracking URLs refused.

    A syntactically public URL is not proof of public access, genuine authorship,
    or a read result. The function never resolves or requests it.
    """
    value = text(value, 'url', 2048)
    if re.search(r'[\x00-\x20\x7f\\]', value) or re.search(r'[\x00-\x1f\x7f]', unquote(value)):
        raise ValueError('url: ambiguous whitespace, control character or backslash')
    parsed = urlsplit(value)
    if parsed.scheme.lower() not in {'http', 'https'} or not parsed.netloc or parsed.username is not None or parsed.password is not None:
        raise ValueError('url: need absolute HTTP(S) without credentials')
    host = (parsed.hostname or '').rstrip('.').lower()
    if not host or '%' in host or host == 'localhost' or host.endswith(('.localhost', '.local')):
        raise ValueError('url: public hostname required')
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        try:
            host = host.encode('idna').decode('ascii')
        except UnicodeError as exc:
            raise ValueError('url: invalid hostname') from exc
        if '.' not in host or re.search(r'[^a-z0-9.-]', host):
            raise ValueError('url: public hostname required')
    else:
        if not ip.is_global:
            raise ValueError('url: local/private address refused')
        if ip.version == 6:
            host = '[' + host + ']'
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError('url: invalid port') from exc
    if port and not (parsed.scheme.lower() == 'https' and port == 443 or parsed.scheme.lower() == 'http' and port == 80):
        host += ':' + str(port)
    sensitive = {'access_token', 'token', 'auth', 'authorization', 'cookie', 'password', 'passwd', 'session', 'sessionid', 'xsec_token', 'api_key', 'apikey', 'key', 'fbclid', 'igshid', 'gclid'}
    for key, _ in parse_qsl(parsed.query, keep_blank_values=True):
        if key.casefold() in sensitive or key.casefold().startswith('utm_'):
            raise ValueError('url: use a canonical public link without session/tracking parameters')
    if re.search(r'(?i)(?:token|password|session|api_key)=', parsed.fragment):
        raise ValueError('url: credential-like fragment refused')
    return urlunsplit((parsed.scheme.lower(), host, parsed.path or '/', parsed.query, ''))


def unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError('Duplicate JSON key: ' + key)
        out[key] = value
    return out


def read_document(path):
    raw = Path(path).read_bytes()
    if len(raw) > MAX_INPUT:
        raise ValueError('Input exceeds 4MiB')
    return raw, json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique_object)


def sample_row(sample, definitions):
    if not isinstance(sample, dict):
        raise ValueError('sample must be an object')
    sid = text(sample.get('id'), 'id', 80)
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_.-]*', sid):
        raise ValueError('id: use a stable explicit identifier')
    row = {'id': sid, 'sample_sha256': digest(canonical_json(sample)), 'url': public_url(sample.get('url'))}
    for key in ('platform', 'language', 'public_author_role', 'published_at', 'observed_at', 'locator', 'source_family'):
        row[key] = text(sample.get(key), key, 600 if key in {'locator', 'public_author_role'} else 180)
    try:
        dt.datetime.fromisoformat(row['observed_at'].replace('Z', '+00:00'))
    except ValueError as exc:
        raise ValueError('observed_at: use an ISO date/time') from exc
    for field, values in (('voice_scope', VOICE), ('attribution', ATTRIBUTION), ('content_origin', ORIGINS)):
        if sample.get(field) not in values:
            raise ValueError(field + ': unrecognized explicit category')
        row[field] = sample[field]
    stance = sample.get('stance')
    if not isinstance(stance, dict):
        raise ValueError('stance: expected an explicitly coded object')
    label = text(stance.get('label'), 'stance.label', 80)
    if label not in definitions:
        raise ValueError('stance.label absent from stance_definitions')
    row['stance'] = {'label': label}
    if stance.get('condition') is not None:
        row['stance']['condition'] = text(stance['condition'], 'stance.condition', 800)
    action = sample.get('action')
    if not isinstance(action, dict) or action.get('stage') not in STAGES or action.get('basis') not in BASES:
        raise ValueError('action: explicit stage and basis required')
    row['action'] = {key: action[key] for key in ('stage', 'basis')}
    row['action']['target'] = text(action.get('target'), 'action.target', 300)
    row['action']['description'] = text(action.get('description'), 'action.description', 1600)
    if sample.get('stated_effect') is not None:
        row['stated_effect'] = text(sample['stated_effect'], 'stated_effect', 1000)
    if sample.get('actor_id') is not None:
        # Explicit researcher identity only. Display names or an "anonymous"
        # role do not establish that two different posts have the same author.
        row['actor_id'] = text(sample['actor_id'], 'actor_id', 180)
    warnings, exclusions = [], []
    if row['voice_scope'] in {'recommendation', 'aggregation', 'unknown'} or row['attribution'] == 'unassigned':
        exclusions.append('speaker not assigned to a comparable post/comment voice')
    if row['voice_scope'] == 'nested_repost' and row['attribution'] != 'quoted_speaker':
        exclusions.append('nested repost requires separately attributed quoted speaker')
    if row['content_origin'] == 'unknown':
        exclusions.append('content origin unknown')
    if label == 'unknown':
        exclusions.append('position on this proposition unknown')
    if row['published_at'].casefold() == 'unknown':
        warnings.append('publication date unknown; do not place in a precise causal sequence')
    if row['content_origin'] in {'mirror', 'index', 'retrospective'}:
        warnings.append('origin is ' + row['content_origin'] + '; review original/time/lineage before factual use')
    stage, basis = action['stage'], action['basis']
    if basis not in STAGE_BASES[stage]:
        row['effective_action_stage'] = 'unknown'
        warnings.append('declared action stage exceeds its declared evidence basis; consequence remains unestablished')
    else:
        row['effective_action_stage'] = stage
    # These are declaration checks. Even official_record is a reviewer-supplied
    # label: it is never promoted to an authenticated government finding here.
    row.update(matrix_eligible=not exclusions, exclusions=exclusions, warnings=warnings)
    return row


def audit(document, input_sha256=None):
    if not isinstance(document, dict):
        raise ValueError('Input must be an object')
    question = text(document.get('question'), 'question', 5000)
    proposition = text(document.get('proposition'), 'proposition', 2000)
    sampling = text(document.get('sampling'), 'sampling', 3000)
    definitions = document.get('stance_definitions')
    if not isinstance(definitions, dict) or not 1 <= len(definitions) <= 40 or 'unknown' not in definitions:
        raise ValueError('stance_definitions needs custom labels and an explicit unknown category')
    normalized = {text(k, 'stance label', 80): text(v, 'stance definition', 600) for k, v in definitions.items()}
    if len(normalized) != len(definitions):
        raise ValueError('stance_definitions: normalized labels collide')
    definitions = normalized
    samples = document.get('samples')
    if not isinstance(samples, list) or len(samples) > 1000:
        raise ValueError('samples must be an array of at most 1000 entries')
    rows, rejected, ids, url_families = [], [], set(), {}
    for sample in samples:
        try:
            row = sample_row(sample, definitions)
            if row['id'] in ids:
                raise ValueError('duplicate sample id')
            ids.add(row['id'])
            old = url_families.setdefault(row['url'], row['source_family'])
            if old != row['source_family']:
                raise ValueError('same canonical URL assigned different source families')
            rows.append(row)
        except (ValueError, TypeError) as exc:
            rejected.append({'id': sample.get('id') if isinstance(sample, dict) else None, 'error': str(exc)})
    cells, family_positions, actor_positions = {}, {}, {}
    for row in rows:
        if not row['matrix_eligible']:
            continue
        key = (row['platform'], row['language'], row['stance']['label'])
        cell = cells.setdefault(key, {'platform': key[0], 'language': key[1], 'stance': key[2], 'sample_ids': [], 'source_families': set(), 'action_stages': set()})
        cell['sample_ids'].append(row['id'])
        cell['source_families'].add(row['source_family'])
        cell['action_stages'].add(row['effective_action_stage'])
        family_positions.setdefault(row['source_family'], set()).add(row['stance']['label'])
        if row.get('actor_id'):
            actor_positions.setdefault((row['platform'], row['actor_id']), []).append({'id': row['id'], 'public_author_role': row['public_author_role'], 'published_at': row['published_at'], 'stance': row['stance']})
    matrix = []
    for key, cell in sorted(cells.items()):
        cell['sample_count'] = len(cell['sample_ids'])
        cell['family_count'] = len(cell['source_families'])
        cell['source_families'] = sorted(cell['source_families'])
        cell['action_stages'] = sorted(cell['action_stages'])
        matrix.append(cell)
    return {'schema': 'public-social-comparison-audit-v1', 'mechanical_pass': not rejected,
            'input_sha256': input_sha256 or digest(canonical_json(document)),
            'question': question, 'proposition': proposition, 'sampling': sampling,
            'stance_definitions': definitions, 'samples': rows, 'rejected': rejected, 'matrix': matrix,
            'counts': {'submitted': len(samples), 'valid': len(rows), 'rejected': len(rejected),
                       'matrix_samples': sum(r['matrix_eligible'] for r in rows),
                       'unknown_or_unassigned': sum(not r['matrix_eligible'] for r in rows),
                       'unique_families_in_matrix': len(family_positions)},
            'family_coding_review': [{'source_family': family, 'stance_labels': sorted(labels)} for family, labels in sorted(family_positions.items()) if len(labels) > 1],
            'actor_timelines': [{'platform': key[0], 'actor_id': key[1], 'observations': observations} for key, observations in sorted(actor_positions.items()) if len(observations) > 1],
            'scope': 'Observed, explicitly coded public samples only. Cell family counts overlap across cells and must not be summed into people or independent consensus. Labels, dates, identities, action bases, authenticity, causal links and semantic support require original-source review; this tool establishes none of them.'}


def matrix_markdown(report):
    def esc(value):
        return str(value).replace('|', '\\|').replace('\n', ' ').replace('\r', ' ')
    lines = ['# 公开社群样本对照', '', report['proposition'], '',
             '| 平台 | 语言 | 对本命题的立场 | 可归属样本 | 来源家族 | 行动证据阶段 |',
             '| --- | --- | --- | ---: | ---: | --- |']
    for row in report['matrix']:
        values = [row['platform'], row['language'], row['stance'], row['sample_count'], row['family_count'], ', '.join(row['action_stages'])]
        lines.append('| ' + ' | '.join(esc(v) for v in values) + ' |')
    lines += ['', f"待归属或立场未知：{report['counts']['unknown_or_unassigned']}；格式拒绝：{report['counts']['rejected']}。", '',
              '计数只描述本次登记样本；跨格家族可能重叠，不表示人数、总体比例、独立共识或行动成功。', '',
              '检索与抽样范围：' + report['sampling'], '', '输入字节 SHA256：' + report['input_sha256'], '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['check'])
    parser.add_argument('input')
    parser.add_argument('--output')
    parser.add_argument('--matrix-markdown')
    args = parser.parse_args()
    try:
        raw, doc = read_document(args.input)
        result = audit(doc, digest(raw))
        encoded = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
        for path, data in ((args.output, encoded), (args.matrix_markdown, matrix_markdown(result))):
            if path:
                # Existing researcher material is never overwritten. New result
                # filenames are explicit; a failed partial export may remain.
                with Path(path).open('x', encoding='utf-8', newline='\n') as handle:
                    handle.write(data)
        print(encoded, end='')
        return 0 if result['mechanical_pass'] else 1
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(json.dumps({'mechanical_pass': False, 'error': str(exc)}, ensure_ascii=False))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
