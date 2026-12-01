import argparse,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import research_youtube_comment_union as m

class YoutubeUnionDirectTree1694(unittest.TestCase):
    def test_direct_tree_merged_with_own_source_label(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            (d/"y.json").write_text(json.dumps({"video_url":"https://www.youtube.com/watch?v=aaa"}),encoding="utf-8")
            (d/"i.json").write_text(json.dumps({"video_id":"aaa","comments":[]}),encoding="utf-8")
            (d/"v.json").write_text(json.dumps({"video_id":"aaa","nodes":[
                {"id":"r1","parent_id":None,"text":"root"},
                {"id":"c1","parent_id":"r1","text":"child"}]}),encoding="utf-8")
            args=argparse.Namespace(ytdlp_result=str(d/"y.json"),innertube_result=str(d/"i.json"),
                                    extra_innertube_result=[],adlicio_result=[],invidious_tree=[],
                                    direct_tree=[str(d/"v.json")],output_dir=str(d/"out"))
            self.assertEqual(m.run(args),0)
            result=json.loads((d/"out"/"youtube-comment-union-result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["union_unique"],2)
            self.assertEqual(result["parent_edges_in_union"],1)
            self.assertEqual(result["direct_tree_rows"],2)
            self.assertEqual(result["direct_tree_only"],2)
            self.assertEqual(result["invidious_tree_rows"],0)
            self.assertTrue(all(row["source"]=="invidious_direct_tree" for row in result["comments"]))
            self.assertFalse(result["complete"])

    def test_cross_video_direct_tree_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            (d/"y.json").write_text(json.dumps({"video_url":"https://www.youtube.com/watch?v=aaa"}),encoding="utf-8")
            (d/"i.json").write_text(json.dumps({"video_id":"aaa","comments":[]}),encoding="utf-8")
            (d/"v.json").write_text(json.dumps({"video_id":"bbb","nodes":[]}),encoding="utf-8")
            args=argparse.Namespace(ytdlp_result=str(d/"y.json"),innertube_result=str(d/"i.json"),
                                    extra_innertube_result=[],adlicio_result=[],invidious_tree=[],
                                    direct_tree=[str(d/"v.json")],output_dir=str(d/"out"))
            self.assertEqual(m.run(args),2)

if __name__=="__main__":unittest.main()
