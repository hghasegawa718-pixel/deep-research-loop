import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import research_x_twitterviewer as xv

class XTwitterViewerTests(unittest.TestCase):
    def test_parse_post_id_and_url(self):
        self.assertEqual(xv.parse_post("2122750124543926515"),"2122750124543926515")
        self.assertEqual(xv.parse_post("https://x.com/OpenAI/status/2122750124543926515?s=20"),"2122750124543926515")
        with self.assertRaises(ValueError):xv.parse_post("not-a-post")

    def test_cursor_value_never_survives_sanitize(self):
        row={"id":"1","url":"https://x.com/u/status/1","cursor":"DAAKsecretcursor",
             "media":[{"url":"https://pbs.twimg.com/media/a.jpg?name=orig&token=secret"}]}
        out=xv.sanitize(row)
        blob=json.dumps(out)
        self.assertNotIn("DAAKsecretcursor",blob)
        self.assertNotIn("secret",blob)
        self.assertNotIn("cursor",out)
        self.assertEqual(out["media"][0]["url"],"https://pbs.twimg.com/media/a.jpg")

    def test_proxy_rejects_credentials(self):
        with self.assertRaises(ValueError):xv.run(type("A",(),{"pages":1,"timeout":5,"proxy":"http://u:p@h:1","post":"1","url":None,"output_dir":"D:/x","sorts":None})())

    def test_page_budget_validation(self):
        with self.assertRaises(ValueError):xv.run(type("A",(),{"pages":0,"timeout":5,"proxy":None,"post":"1","url":None,"output_dir":"D:/x","sorts":None})())

    def test_sorts_are_bounded(self):
        self.assertEqual(xv.SORTS,("relevant","recent"))

    def test_timeline_handle_and_kind_validation(self):
        with self.assertRaises(ValueError):xv.crawl_timeline(None,"not-valid!", "posts",1,5,None)
        with self.assertRaises(ValueError):xv.crawl_timeline(None,"OpenAI","following",1,5,None)

    def test_timeline_record_has_no_cursor(self):
        row={"id":"1","url":"https://x.com/u/status/1","cursor":"DAAKsecret","createdAt":"2026-01-01T00:00:00Z"}
        out=xv.sanitize(row)
        self.assertNotIn("cursor",out)
        self.assertNotIn("DAAKsecret",json.dumps(out))

    def test_search_sort_and_field_constants(self):
            self.assertEqual(xv.SEARCH_SORTS, ("top", "latest"))
            self.assertEqual(xv.SEARCH_FIELDS["all"], "all")
            self.assertEqual(xv.SEARCH_FIELDS["min_likes"], "minLikes")

    def test_search_validation_requires_a_filter(self):
            args=type("A",(),{"mode":"search","pages":1,"timeout":5,"proxy":None,
                              "output_dir":"D:/x","all":"","phrase":"","any":"","none":"",
                              "tags":"","from":"","to":"","mention":"","since":"","until":"",
                              "lang":"","min_replies":"","min_likes":"","min_reposts":"",
                              "media":False,"verified":False,"exclude_replies":False,
                              "include_reposts":False,"search_sorts":None})()
            with self.assertRaises(ValueError):xv.run(args)

    def test_search_date_lang_and_count_validation(self):
            base={"mode":"search","pages":1,"timeout":5,"proxy":None,"output_dir":"D:/x",
                  "all":"","phrase":"","any":"","none":"","tags":"","from":"","to":"",
                  "mention":"","since":"","until":"","lang":"","min_replies":"",
                  "min_likes":"","min_reposts":"","media":False,"verified":False,
                  "exclude_replies":False,"include_reposts":False,"search_sorts":None}
            for field,value in (("since","2026/01/01"),("until","bad"),("lang","english"),
                                ("min_likes","0"),("min_replies","abc")):
                row=dict(base);row[field]=value;row["all"]="x"
                with self.assertRaises(ValueError):xv.run(type("A",(),row)())

    def test_search_params_and_no_persisted_cursor(self):
            class Response:
                status_code=200
                content=b'{"items":[{"id":"1","text":"hello","cursor":"site-secret"}],"cursor":"next-secret"}'
                def json(self):return {"items":[{"id":"1","text":"hello","cursor":"site-secret"}],"cursor":"next-secret"}
            class Session:
                headers={}
                def __init__(self):self.urls=[]
                def get(self,url,proxies=None,timeout=None):self.urls.append(url);return Response()
            session=Session()
            out=xv.crawl_search(session,{"all":"OpenAI","lang":"en"},"top",1,5,None)
            self.assertIn("all=OpenAI",session.urls[0])
            self.assertIn("lang=en",session.urls[0])
            self.assertEqual(out["unique_count"] if "unique_count" in out else len(out["records"]),1)
            self.assertNotIn("site-secret",json.dumps(out))
            self.assertNotIn("next-secret",json.dumps(out))
            self.assertTrue(out["pages"][0]["cursor_advanced"])



if __name__=="__main__":unittest.main()
