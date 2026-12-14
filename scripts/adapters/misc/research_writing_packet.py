"""Freeze explicitly selected writing inputs; never sends them to a service."""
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


from pathlib import Path
import argparse
import hashlib
import json


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fnv_utf16(text):
    h = 2166136261
    data = text.encode('utf-16-le')
    for i in range(0, len(data), 2):
        h = ((h ^ (data[i] + 256 * data[i + 1])) * 16777619) & 0xffffffff
    return f'{h:08x}'


def build(spec_path, output_path):
    spec_path, output_path = Path(spec_path).resolve(), Path(output_path).resolve()
    spec = json.loads(spec_path.read_text(encoding='utf-8'))
    mode = spec.get('mode')
    if mode not in ('whole-draft-edit', 'source-driven'):
        raise ValueError('mode must be whole-draft-edit or source-driven')
    reference_mode = spec.get('reference_mode')
    if reference_mode not in ('full', 'structure-map', 'none'):
        raise ValueError('reference_mode must be full, structure-map or none')
    contract_position = spec.get('contract_position', 'first')
    if contract_position not in ('first', 'last'):
        raise ValueError('contract_position must be first or last')
    inputs = []

    def read(key, required=True):
        value = spec.get(key)
        if not value:
            if required:
                raise ValueError('Missing input: ' + key)
            return None
        path = (spec_path.parent / value).resolve()
        if path == output_path or path == output_path.with_suffix('.freeze.json'):
            raise ValueError('Output must be separate from inputs')
        data = path.read_bytes()
        text = data.decode('utf-8').replace('\r\n', '\n').replace('\r', '\n')
        if not text.strip():
            raise ValueError('Empty input: ' + key)
        inputs.append({'role': key, 'path': str(path), 'bytes': len(data),
                       'sha256': digest(data), 'characters_lf': len(text)})
        return text

    contract = read('contract')
    outline = read('outline')
    if spec.get('materials') and spec.get('fact_cards'):
        raise ValueError('Use either materials or fact_cards, not both')
    cards_text = read('fact_cards', required=False)
    materials = read('materials', required=cards_text is None)
    units_text = read('units')
    units = json.loads(units_text)
    if not isinstance(units, list) or not units:
        raise ValueError('units must be a nonempty list')
    seen = set()
    for unit in units:
        for key in ('id', 'source_id', 'context', 'content', 'destination'):
            if not isinstance(unit.get(key), str) or not unit[key].strip():
                raise ValueError('Incomplete unit: ' + key)
        if unit['id'] in seen:
            raise ValueError('Duplicate unit: ' + unit['id'])
        seen.add(unit['id'])
    ledger_text = read('ledger', required=False)
    known = None
    source_map = {}
    if ledger_text:
        source_map = {s['id']: s for s in json.loads(ledger_text)['sources']}
        known = set(source_map)
        if any(u['source_id'] not in known for u in units):
            raise ValueError('Unit refers to an unknown source')
    cards = []
    if cards_text is not None:
        if known is None:
            raise ValueError('fact_cards requires a ledger for source-ID checks')
        cards = json.loads(cards_text)
        if not isinstance(cards, list) or not cards:
            raise ValueError('fact_cards must be a nonempty list')
        card_ids = set()
        rendered_cards = []
        for card in cards:
            if not isinstance(card, dict):
                raise ValueError('Each fact card must be an object')
            for key in ('id', 'source_id', 'observation', 'locator', 'scope'):
                if not isinstance(card.get(key), str) or not card[key].strip():
                    raise ValueError('Incomplete fact card: ' + key)
            if card['id'] in card_ids:
                raise ValueError('Duplicate fact card: ' + card['id'])
            card_ids.add(card['id'])
            if card['source_id'] not in known:
                raise ValueError('Fact card refers to an unknown source')
            note = card.get('editorial_note')
            if note is not None and not isinstance(note, str):
                raise ValueError('editorial_note must be a string')
            fields = [f"### 来源 [{card['source_id']}]"]
            for key, label in (('title', '来源题名：'), ('url', '原始URL：')):
                value = source_map[card['source_id']].get(key)
                if isinstance(value, str) and value.strip():
                    fields.append(label + value)
            fields.extend(['来源实际观察或陈述：' + card['observation'],
                      '原文定位：' + card['locator'],
                      '观察适用范围：' + card['scope']])
            interpretation = card.get('interpretation')
            if interpretation is not None:
                if (not isinstance(interpretation, dict)
                        or not isinstance(interpretation.get('text'), str)
                        or not interpretation['text'].strip()):
                    raise ValueError('interpretation requires nonempty text')
                basis = interpretation.get('basis_source_ids')
                if (not isinstance(basis, list) or not basis
                        or any(not isinstance(x, str) or not x.strip() for x in basis)):
                    raise ValueError('interpretation requires basis_source_ids')
                if len(basis) != len(set(basis)):
                    raise ValueError('Duplicate interpretation basis source')
                if any(source_id not in known for source_id in basis):
                    raise ValueError('Interpretation refers to an unknown source')
                references = ''.join('[' + source_id + ']' for source_id in basis)
                fields.append('作者推论（依据' + references
                              + '；这是作者解释，非机构或原作者原话）：'
                              + interpretation['text'])
            # editorial_note remains in the hashed research-side JSON only.
            # Field separation cannot detect editorial language misfiled as data.
            rendered_cards.append('\n'.join(fields))
        materials = '\n\n'.join(rendered_cards)
    explanations_text = read('explanations', required=False)
    explanations = []
    rendered_explanations = []
    if explanations_text is not None:
        explanations = json.loads(explanations_text)
        if not isinstance(explanations, list) or not explanations:
            raise ValueError('explanations must be a nonempty list')
        explanation_ids = set()
        for item in explanations:
            if not isinstance(item, dict):
                raise ValueError('Each explanation must be an object')
            for key in ('id', 'question'):
                if not isinstance(item.get(key), str) or not item[key].strip():
                    raise ValueError('Incomplete explanation: ' + key)
            if item['id'] in explanation_ids:
                raise ValueError('Duplicate explanation: ' + item['id'])
            explanation_ids.add(item['id'])
            if item.get('status') not in ('ready', 'research-needed'):
                raise ValueError('Explanation status must be ready or research-needed')
            kind = item.get('kind')
            if kind not in ('source-supported', 'author-inference', 'illustrative-model'):
                raise ValueError('Unknown explanation kind')
            if item['status'] == 'research-needed':
                raise ValueError('Explanation requires research before writing: '
                                 + item['id'] + ' — ' + item['question'])
            for key in ('observation', 'explanation', 'scope'):
                if not isinstance(item.get(key), str) or not item[key].strip():
                    raise ValueError('Incomplete explanation: ' + key)
            basis = item.get('basis_source_ids', [])
            if (not isinstance(basis, list)
                    or any(not isinstance(x, str) or not x.strip() for x in basis)):
                raise ValueError('Explanation requires a basis_source_ids list')
            if len(basis) != len(set(basis)):
                raise ValueError('Duplicate explanation basis source')
            if kind != 'illustrative-model' and not basis:
                raise ValueError('Source-based explanation requires nonempty basis_source_ids')
            if basis and known is None:
                raise ValueError('Explanation basis_source_ids requires a ledger')
            if any(source_id not in known for source_id in basis):
                raise ValueError('Explanation refers to an unknown source')
            references = ''.join('[' + source_id + ']' for source_id in basis)
            fields = ['### 要回答的问题：' + item['question'],
                      '实际观察或设定：' + item['observation']]
            if kind == 'source-supported':
                fields.append('有来源支撑的解释（依据' + references + '）：'
                              + item['explanation'])
            elif kind == 'author-inference':
                fields.append('作者据材料作出的解释（依据' + references
                              + '；非来源原话）：' + item['explanation'])
            else:
                assumptions = item.get('assumptions')
                if (not isinstance(assumptions, list) or not assumptions
                        or any(not isinstance(x, str) or not x.strip() for x in assumptions)):
                    raise ValueError('Illustrative model requires nonempty assumptions')
                for key in ('calculation', 'result'):
                    if not isinstance(item.get(key), str) or not item[key].strip():
                        raise ValueError('Illustrative model requires nonempty ' + key)
                fields.extend(['教学模型：以下为明确假设下的算例，不是实测结果。',
                               '模型用途：' + item['explanation'],
                               '假设：' + '；'.join(assumptions),
                               '计算过程：' + item['calculation'],
                               '假设下的结果：' + item['result']])
                if references:
                    fields.append('相关来源：' + references)
            fields.append('解释适用范围：' + item['scope'])
            rendered_explanations.append('\n'.join(fields))
    draft = read('manuscript', required=mode == 'whole-draft-edit')
    if mode == 'source-driven' and draft:
        raise ValueError('Declare whole-draft-edit when supplying a manuscript')
    reference = read('reference', required=reference_mode == 'full')
    if reference_mode != 'full' and reference:
        raise ValueError('Full reference supplied under a different reference_mode')
    # Keep internal unit IDs in the freeze, and expose only actual source IDs to
    # the writer's citation surface. One source can still carry multiple cases.
    rendered = []
    for unit in units:
        fields = [f"### 来源 [{unit['source_id']}] · {unit['destination']}",
                  '人物或研究情境：' + unit['context'], '实际内容：' + unit['content']]
        if unit.get('selected_original'):
            value = unit['selected_original']
            fields.append('已读原文片段：' + (value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)))
        if unit.get('locator'):
            fields.append('原文定位：' + unit['locator'])
        rendered.append('\n'.join(fields))
    parts = [('本轮有效写作合同', contract), ('章节职责与样文映射', outline)]
    if rendered_explanations:
        parts.append(('关键解释骨架（公开文章内容）', '\n\n'.join(rendered_explanations)))
    parts.extend([('关键材料及已读原文', '\n\n'.join(rendered)),
                  ('完整可用事实与原始来源', materials)])
    if draft:
        parts.append(('A：完整研究原稿', draft))
    if reference:
        parts.append(('B：完整实际样文，仅作组织参照', reference))
    if contract_position == 'last':
        parts = parts[1:] + [('本轮最终成稿合同', contract)]
    text = '\n\n'.join('【' + title + '】\n' + body.rstrip() for title, body in parts) + '\n'
    manifest = {'schema': 'research-writing-packet-v1', 'mode': mode,
                'reference_mode': reference_mode, 'contract_position': contract_position, 'inputs': inputs,
                'unit_ids': [u['id'] for u in units], 'characters_lf': len(text),
                'utf16_code_units': len(text.encode('utf-16-le')) // 2,
                'sha256_lf': digest(text.encode('utf-8')), 'fnv1a_utf16': fnv_utf16(text),
                'scope': 'Selected input assembly only; no semantic or output-quality certification'}
    if cards:
        manifest['fact_card_ids'] = [card['id'] for card in cards]
        manifest['material_format'] = 'typed-fact-cards'
        manifest['editorial_notes'] = 'Retained only in hashed fact_cards input; not rendered'
    if explanations:
        manifest['explanation_ids'] = [item['id'] for item in explanations]
        manifest['explanation_kinds'] = {item['id']: item['kind'] for item in explanations}
        manifest['explanation_check'] = 'Fields, registered IDs and ready status only; not semantic or arithmetic validation'
    encoded = text.encode('utf-8')
    freeze = output_path.with_suffix('.freeze.json')
    manifest_data = (json.dumps(manifest, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    # Preflight both files before creating either; preserve every earlier input/output.
    for path, value in ((output_path, encoded), (freeze, manifest_data)):
        if path.exists() and path.read_bytes() != value:
            raise FileExistsError('Different existing artifact preserved: ' + str(path))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    for path, value in ((output_path, encoded), (freeze, manifest_data)):
        if not path.exists():
            with path.open('xb') as stream:
                stream.write(value)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--spec', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    result = build(args.spec, args.output)
    print(json.dumps({k: v for k, v in result.items() if k != 'inputs'}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
