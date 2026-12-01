"""Offline checks for bounded empty-page continuation in Bilibili dynamic roots."""
import argparse, json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"scripts"))
import research_bilibili_dynamic_reply_tree as m  # noqa: E402

def raw(payload):
    body=json.dumps(payload).encode("utf-8")
    return payload,body

class BiliDynamicEmpty1685(unittest.TestCase):
    def test_empty_page_with_advancing_cursor_is_continued(self):
        detail=raw({"data":{"item":{"comment_id_str":"123","comment_type":1}}})
        pages=[raw({"data":{"replies":[{"rpid":1,"rcount":0}],"cursor":{"next":2,"is_end":False,"all_count":3}}}),
               raw({"data":{"replies":[],"cursor":{"next":3,"is_end":False,"all_count":3}}}),
               raw({"data":{"replies":[{"rpid":2,"rcount":0}],"cursor":{"next":4,"is_end":False,"all_count":3}}}),
               raw({"data":{"replies":[],"cursor":{"next":5,"is_end":True,"all_count":3}}})]
        with tempfile.TemporaryDirectory() as tmp:
            args=argparse.Namespace(dynamic_id="123",root_modes=[2],max_root_pages=10,
                                    max_child_roots=10,child_pages=2,max_empty_pages=3,
                                    output_dir=str(tmp),timeout=10)
            with mock.patch.object(m,"fetch",side_effect=[detail]+pages):
                self.assertEqual(m.run(args),0)
            result=json.loads((Path(tmp)/"bilibili-dynamic-reply-tree-result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["unique_nodes"],2)
            self.assertEqual([r["page"] for r in result["receipts"] if r["kind"]=="root"],[0,1,2,3])

    def test_zero_empty_budget_stops_on_first_empty_page(self):
        detail=raw({"data":{"item":{"comment_id_str":"123","comment_type":1}}})
        p0=raw({"data":{"replies":[{"rpid":1,"rcount":0}],"cursor":{"next":2,"is_end":False,"all_count":3}}})
        p1=raw({"data":{"replies":[],"cursor":{"next":3,"is_end":False,"all_count":3}}})
        with tempfile.TemporaryDirectory() as tmp:
            args=argparse.Namespace(dynamic_id="123",root_modes=[2],max_root_pages=10,
                                    max_child_roots=10,child_pages=2,max_empty_pages=0,
                                    output_dir=str(tmp),timeout=10)
            with mock.patch.object(m,"fetch",side_effect=[detail,p0,p1]):
                self.assertEqual(m.run(args),0)
            result=json.loads((Path(tmp)/"bilibili-dynamic-reply-tree-result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["unique_nodes"],1)
            self.assertEqual(len([r for r in result["receipts"] if r["kind"]=="root"]),2)

if __name__=="__main__":
    unittest.main()
