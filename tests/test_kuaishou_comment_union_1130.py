import sys, json, tempfile, shutil
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import research_kuaishou_comment_union as m


def _make_inputs(root):
    tesla = root/'tesla'
    amagi = root/'amagi'
    receipts = amagi/'receipts'
    receipts.mkdir(parents=True)
    (tesla).mkdir(parents=True)
    raw = {"response": {"data": {
        "commentCount": 3,
        "rootComments": [{"comment_id": 1, "content": "one", "author_name": "a"},
                         {"comment_id": 2, "content": "two", "author_name": "b"}],
        "subCommentsMap": {"1": {"subComments": [
            {"comment_id": 3, "content": "child", "author_name": "c"}]}}}}}
    (receipts/'comments.json').write_text(json.dumps(raw), encoding='utf-8')
    digest = m.sha256(receipts/'comments.json')
    result = {"photo_id": "p", "receipts": [{"file": "receipts/comments.json", "sha256": digest}]}
    (amagi/'kuaishou-amagi-result.json').write_text(json.dumps(result), encoding='utf-8')
    tesla_result = {"photo_id": "p", "root_total_hint": 3,
                    "roots": [{"commentId": "1", "content": "one"}],
                    "children": [{"commentId": "3", "root": "1", "content": "child"}],
                    "receipts": []}
    (tesla/'kuaishou-tesla-tree-result.json').write_text(json.dumps(tesla_result), encoding='utf-8')
    return tesla/'kuaishou-tesla-tree-result.json', amagi/'kuaishou-amagi-result.json'


def test_union_merges_routes_and_keeps_parent_edges(tmp_path):
    tesla, amagi = _make_inputs(tmp_path)
    out = tmp_path/'out'
    rc = m.run(type('Args', (), {'tesla': str(tesla), 'amagi': str(amagi),
                                'output_dir': str(out)})())
    d = json.loads((out/'kuaishou-comment-union-result.json').read_text(encoding='utf-8'))
    assert rc == 0 and d['union_nodes'] == 3
    assert d['union_roots'] == 2 and d['union_children'] == 1
    assert d['new_vs_tesla'] == 1 and d['new_node_ids'] == ['2']
    assert next(x for x in d['comments'] if x['id'] == '3')['parent_id'] == '1'
    assert d['complete'] is False and d['cookies_read'] is False


def test_receipt_hash_mismatch_is_rejected(tmp_path):
    tesla, amagi = _make_inputs(tmp_path)
    p = amagi.parent/'receipts/comments.json'
    p.write_text('{"response":{}}', encoding='utf-8')
    rc = m.run(type('Args', (), {'tesla': str(tesla), 'amagi': str(amagi),
                                'output_dir': str(tmp_path/'out2')})())
    assert rc == 2


def test_packaged_live_union_gain():
    root = Path(__file__).resolve().parent.parent
    p = root/'assets/live-receipts-1.6.130/kuaishou-comment-union/union-result.json'
    d = json.loads(p.read_text(encoding='utf-8'))
    assert d['schema'] == m.SCHEMA and d['photo_id'] == '3x939pzdn2kawvw'
    assert d['route_counts'] == {'tesla': 32, 'amagi': 49}
    assert d['union_nodes'] == 49 and d['union_roots'] == 32 and d['union_children'] == 17
    assert d['new_vs_tesla'] == 17 and d['complete'] is False
    assert d['hint'] == {'tesla_root_total': 51, 'amagi_root_total': 51}
