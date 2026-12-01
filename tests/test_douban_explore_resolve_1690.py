import argparse,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import research_douban_group_topic as m

class DoubanResolve1690(unittest.TestCase):
    def test_topic_id_from_mobile_and_desktop(self):
        self.assertEqual(m.topic_id("https://m.douban.com/group/topic/506062472/"),"506062472")
        self.assertEqual(m.topic_id("https://www.douban.com/group/topic/506062472/?_spm_id=x"),"506062472")
        self.assertIsNone(m.topic_id("https://www.douban.com/group/"))

    def test_bare_topic_is_resolved_through_explore(self):
        def fake(url,proxy,timeout):
            if url==m.EXPLORE:
                text='<a href="https://www.douban.com/group/topic/123/?_spm_id=abc">t</a>'
            else:
                text='<title>resolved</title><div class="rich-content topic-richtext"><div>body</div></div>'
            return {"http_status":200,"raw":text.encode("utf-8"),"text":text,"error":None}
        with tempfile.TemporaryDirectory() as tmp:
            args=argparse.Namespace(topic_url="https://m.douban.com/group/topic/123/",
                                    output_dir=tmp,proxy=None,max_topics=8,timeout=10,no_resolve=False)
            m.fetch=fake
            self.assertEqual(m.run(args),0)
            result=json.loads((Path(tmp)/"douban-group-result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["resolved_from_bare"][0]["to"],
                             "https://www.douban.com/group/topic/123/?<query redacted>")
            self.assertTrue(result["receipts"][0]["resolved"])

if __name__=="__main__":unittest.main()
