import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import research_xhs_rednote_comments as xr

class FakeClient:
    def __init__(self, replies):
        self.replies = list(replies)
        self.paths = []
    def _main_api_get(self, path, params):
        self.paths.append((path, params.get("cursor")))
        return self.replies.pop(0)

class XhsWindowTests(unittest.TestCase):
    def test_has_more_empty_page_is_recorded_as_window_boundary(self):
        root1={"id":"r1","content":"root","user_info":{"nickname":"n","user_id":"u"}}
        sub={"id":"s1","content":"child","user_info":{"nickname":"c","user_id":"cu"}}
        client=FakeClient([
            {"comments":[root1],"has_more":True,"cursor":"next"},
            {"comments":[],"has_more":True,"cursor":"next2"},
            {"comments":[sub],"has_more":True,"cursor":"subnext"},
            {"comments":[],"has_more":True,"cursor":"subnext2"},
        ])
        roots,subs,log=xr.collect(client,"0"*24,"token",4,3)
        self.assertEqual(len(roots),1)
        self.assertEqual(len(subs),1)
        boundaries=[row for row in log if row.get("boundary")=="anonymous_window_exhausted"]
        self.assertEqual([row["kind"] for row in boundaries],["roots","subs"])
        self.assertTrue(all(row["has_more"] for row in boundaries))

if __name__=="__main__":unittest.main()
