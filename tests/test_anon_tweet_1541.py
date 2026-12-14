import importlib.util,json,sys
from pathlib import Path
S=Path(__file__).resolve().parents[1]/"scripts"
spec=importlib.util.spec_from_file_location("research_anon_tweet",_paths.find_script(S, "research_anon_tweet.py"))
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
import unittest

class AnonTweetTests(unittest.TestCase):
    def test_identifiers(self):
        self.assertEqual(m.post_id("https://x.com/a/status/1234567890123456789"),"1234567890123456789")
        self.assertEqual(m.shortcode("https://www.instagram.com/p/ABCde_123/"),"ABCde_123")
        with self.assertRaises(ValueError): m.post_id("nonsense")

    def test_cursor_dedupe_and_error(self):
        paths=[]
        def fetch(path):
            paths.append(path)
            if len(paths)==1: return 200,json.dumps({"tweets":[{"id_str":"1","text":"a"},{"id_str":"2","text":"b"}],"nextCursor":"C1"})
            return 200,json.dumps({"tweets":[{"id_str":"2","text":"dup"},{"id_str":"3","text":"c"}],"nextCursor":None})
        result=m.crawl("replies",fetch,identifier="123456789",pages=2)
        self.assertEqual(len(result["items"]),3)
        self.assertEqual(result["pages_read"],2)
        self.assertIn("cursor=C1",paths[1])
        self.assertIsNone(result["next_cursor_pending"])
        err=m.crawl("search",lambda p:(200,json.dumps({"error":"Not enabled"})),query="x")
        self.assertEqual(err["status"],"failed")
        self.assertIn("Not enabled",err["error"])

if __name__=="__main__": unittest.main()
