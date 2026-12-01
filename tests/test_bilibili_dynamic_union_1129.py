import sys, json, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import research_bilibili_dynamic_union as m


def _write(path, rows, receipts=None, hint=10):
    data = {"schema": m.SOURCE_SCHEMA, "dynamic_id": "1", "resolved_oid": "2",
            "comment_count_hint": hint, "root_modes": [2, 3],
            "comments": rows, "receipts": receipts or [], "complete": False}
    path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    return path


def test_merge_dedup_and_parent_edges(tmp_path):
    a = _write(tmp_path/'a.json', [
        {"id": "1", "text": "first", "parent_id": None},
        {"id": "2", "text": "child", "parent_id": "1"},
    ], hint=5)
    b = _write(tmp_path/'b.json', [
        {"id": "1", "text": "", "parent_id": None},
        {"id": "3", "text": "new", "parent_id": "1"},
    ], hint=6)
    inputs = [m.load_input(a), m.load_input(b)]
    nodes, hints = m.merge(inputs)
    assert hints == [5, 6] and len(nodes) == 3
    assert nodes['1']['text'] == 'first' and nodes['1']['sources'] == [0, 1]
    assert set(nodes['3']['sources']) == {1}
    topo = m.topology(nodes)
    assert topo['root_count'] == 1 and topo['parent_edges'] == 2
    assert topo['orphan_count'] == 0


def test_run_reports_baseline_delta_and_stays_bounded(tmp_path):
    a = _write(tmp_path/'base.json', [{"id": "1", "text": "a", "parent_id": None}])
    b = _write(tmp_path/'more.json', [{"id": "1", "text": "a", "parent_id": None},
                                      {"id": "2", "text": "b", "parent_id": "1"}])
    out = tmp_path/'out'
    rc = m.run(type('Args', (), {'input': [str(a), str(b)], 'baseline': str(a),
                                'output_dir': str(out)})())
    result = json.loads((out/'bilibili-dynamic-union-result.json').read_text(encoding='utf-8'))
    assert rc == 0 and result['unique_nodes'] == 2
    assert result['new_nodes_vs_baseline'] == 1 and result['new_node_ids'] == ['2']
    assert result['complete'] is False and result['cookies_read'] is False


def test_rejects_wrong_schema_and_unreadable_input(tmp_path):
    bad = tmp_path/'bad.json'
    bad.write_text('{"schema":"other","comments":[]}', encoding='utf-8')
    try:
        m.load_input(bad)
    except ValueError as exc:
        assert 'unexpected_input_schema' in str(exc)
    else:
        raise AssertionError('wrong schema accepted')
    rc = m.run(type('Args', (), {'input': [str(bad), str(bad)], 'baseline': None,
                                'output_dir': str(tmp_path/'out2')})())
    assert rc == 2


def test_packaged_live_union_gain_is_real():
    root = Path(__file__).resolve().parent.parent
    p = root/'assets/live-receipts-1.6.129/bilibili-dynamic-mode-union/union-result.json'
    d = json.loads(p.read_text(encoding='utf-8'))
    assert d['schema'] == m.SCHEMA
    assert d['unique_nodes'] == 1165 and d['new_nodes_vs_baseline'] == 4
    assert set(d['new_node_ids']) == {'320763385201', '320780205281',
                                      '324559989888', '324568544144'}
    assert d['topology']['parent_edges'] == 593 and d['complete'] is False
    assert all(x['sha256'] for item in d['raw_receipts'] for x in item['files'])
