import argparse,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import research_youtube_comment_union as m

class YoutubeUnionInvidious1689(unittest.TestCase):
    def test_reads_invidious_nodes(self):
        payload={"video_id":"abc","nodes":[{"id":"c1","parent_id":None,"text":"a"},
                                           {"id":"c2","parent_id":"c1","text":"b"}]}
        self.assertEqual([r["id"] for r in m.invidious_rows(payload)],["c1","c2"])

    def test_video_identity_from_url_and_field(self):
        self.assertEqual(m.video_id_of({"video_url":"https://www.youtube.com/watch?v=abc&t=1"}),"abc")
        self.assertEqual(m.video_id_of({"video_id":"abc"}),"abc")
        self.assertIsNone(m.video_id_of({"schema":"x"}))

    def test_mismatched_video_ids_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            (d/"y.json").write_text(json.dumps({"video_url":"https://www.youtube.com/watch?v=aaa"}),encoding="utf-8")
            (d/"i.json").write_text(json.dumps({"video_id":"bbb","comments":[]}),encoding="utf-8")
            args=argparse.Namespace(ytdlp_result=str(d/"y.json"),innertube_result=str(d/"i.json"),
                                    extra_innertube_result=[],adlicio_result=[],invidious_tree=[],
                                    output_dir=str(d/"out"))
            self.assertEqual(m.run(args),2)

    def test_invidious_nodes_are_merged_with_parent_edges(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            (d/"y.json").write_text(json.dumps({"video_url":"https://www.youtube.com/watch?v=aaa"}),encoding="utf-8")
            (d/"i.json").write_text(json.dumps({"video_id":"aaa","comments":[]}),encoding="utf-8")
            (d/"v.json").write_text(json.dumps({"video_id":"aaa","nodes":[
                {"id":"c1","parent_id":None,"text":"a"},
                {"id":"c2","parent_id":"c1","text":"b"}]}),encoding="utf-8")
            args=argparse.Namespace(ytdlp_result=str(d/"y.json"),innertube_result=str(d/"i.json"),
                                    extra_innertube_result=[],adlicio_result=[],invidious_tree=[str(d/"v.json")],
                                    output_dir=str(d/"out"))
            self.assertEqual(m.run(args),0)
            result=json.loads((d/"out"/"youtube-comment-union-result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["union_unique"],2)
            self.assertEqual(result["parent_edges_in_union"],1)
            self.assertEqual(result["invidious_tree_rows"],2)
            self.assertIsNone(result["coverage_hint"])

if __name__=="__main__":unittest.main()
