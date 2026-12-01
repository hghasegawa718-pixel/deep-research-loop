"""Offline checks for YouTube root continuation paging and redaction."""
import argparse, json, sys, tempfile, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"scripts"))
import research_youtube_invidious_tree as m  # noqa: E402

class YoutubeRootPaging1683(unittest.TestCase):
    def test_root_pages_and_redaction(self):
        calls=[]
        def fake(video_id, instance, continuation, proxy, timeout):
            calls.append(continuation)
            if continuation is None:
                payload={"commentCount":99,"comments":[
                    {"commentId":"r1","author":"a","content":"root1",
                     "replies":{"replyCount":1,"continuation":"SECRET_REPLY"}},
                    {"commentId":"r2","author":"b","content":"root2"}],
                    "continuation":"SECRET_ROOT"}
            elif continuation=="SECRET_ROOT":
                payload={"comments":[{"commentId":"r3","author":"c","content":"root3"}],"continuation":""}
            else:
                payload={"comments":[{"commentId":"c1","author":"d","content":"reply1"}]}
            text="Markdown Content:\n"+json.dumps(payload)
            return {"target":"x","transport":{"status":"ok","raw":text.encode(),"text":text,
                                               "reader":"jina","http_status":200}}
        original=m.fetch_page; m.fetch_page=fake
        try:
            with tempfile.TemporaryDirectory() as tmp:
                out=Path(tmp)/"tree"
                args=argparse.Namespace(video_id="v1",instance="inv.example",root_pages=3,
                                        max_roots=50,max_reply_pages=5,output_dir=str(out),
                                        proxy=None,timeout=10)
                self.assertEqual(m.run(args),0)
                result=json.loads((out/"youtube-invidious-tree-result.json").read_text(encoding="utf-8"))
                self.assertEqual(result["root_pages_fetched"],2)
                self.assertEqual(result["root_stop_reason"],"empty_batch")
                self.assertEqual(result["unique_roots"],3)
                self.assertEqual(result["unique_ids"],4)
                self.assertEqual(result["parent_child_edges"],1)
                self.assertEqual(result["comment_count_hint"],99)
                self.assertEqual(len(calls),3)
                for path in out.rglob("*"):
                    if path.is_file():
                        text=path.read_text(encoding="utf-8",errors="replace")
                        self.assertNotIn("SECRET_ROOT",text)
                        self.assertNotIn("SECRET_REPLY",text)
        finally:
            m.fetch_page=original

    def test_reply_rate_limit_stops_further_requests(self):
        calls=[]
        def fake(video_id, instance, continuation, proxy, timeout):
            calls.append(continuation)
            if continuation is None:
                payload={"commentCount":9,"comments":[
                    {"commentId":"r1","author":"a","content":"root",
                     "replies":{"replyCount":2,"continuation":"REPLY_TOKEN"}}]}
                status="ok"; http=200; error=None
            else:
                payload={}; status="failed"; http=429; error="HTTPError"
            text="Markdown Content:\n"+json.dumps(payload)
            return {"target":"x","transport":{"status":status,"raw":text.encode(),"text":text,
                                               "reader":"jina" if status=="ok" else None,
                                               "http_status":http,"error":error}}
        original=m.fetch_page; m.fetch_page=fake
        try:
            with tempfile.TemporaryDirectory() as tmp:
                args=argparse.Namespace(video_id="v1",instance="inv.example",root_pages=2,
                                        max_roots=20,max_reply_pages=10,output_dir=str(tmp),
                                        proxy=None,timeout=10)
                self.assertEqual(m.run(args),0)
                result=json.loads((Path(tmp)/"youtube-invidious-tree-result.json").read_text(encoding="utf-8"))
                self.assertEqual(result["reply_pages_fetched"],1)
                self.assertEqual(result["reply_stop_reason"],"rate_limited")
                self.assertEqual(len(calls),2)
                self.assertEqual(result["parent_child_edges"],0)
        finally:
            m.fetch_page=original

if __name__=="__main__":
    unittest.main()
