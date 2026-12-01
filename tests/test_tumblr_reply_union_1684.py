"""Offline checks for Tumblr notes + thread union."""
import argparse, json, sys, tempfile, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"scripts"))
import research_tumblr_reply_union as m  # noqa: E402

class TumblrReplyUnion1684(unittest.TestCase):
    def test_exact_join_and_parent_edges(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            notes={"notes":[
                {"type":"reply","blog_name":"Alice","reply_text":"hello","timestamp":1000.5},
                {"type":"reply","blog_name":"Bob","reply_text":"note only","timestamp":1002.0}]}
            thread={"flat":[
                {"id":"1","parent_id":None,"author":"alice","text":" hello ","timestamp":1000,
                 "depth":0,"reply_count":1,"reply_url":"u1"},
                {"id":"2","parent_id":"1","author":"Carol","text":"child","timestamp":1004,
                 "depth":1,"reply_count":0,"reply_url":"u2"}]}
            np=base/"notes.json"; tp=base/"thread.json"; out=base/"out"
            np.write_text(json.dumps(notes),encoding="utf-8")
            tp.write_text(json.dumps(thread),encoding="utf-8")
            code=m.run(argparse.Namespace(notes_receipt=str(np),thread_receipt=str(tp),output_dir=str(out)))
            self.assertEqual(code,0)
            d=json.loads((out/"tumblr-reply-union-result.json").read_text(encoding="utf-8"))
            self.assertEqual(d["overlap"],1)
            self.assertEqual(d["thread_only"],1)
            self.assertEqual(d["notes_only"],1)
            self.assertEqual(d["union_replies"],3)
            self.assertEqual(d["parent_edges_total"],1)
            self.assertEqual(d["parent_edges_resolved"],1)
            self.assertFalse(d["complete"])
            self.assertFalse(d["cookies_read"])
            enriched=[r for r in d["replies"] if r["id"]=="1"][0]
            self.assertEqual(enriched["sources"],["notes","thread"])
            self.assertEqual(len(d["sources"]),2)

if __name__=="__main__":
    unittest.main()
