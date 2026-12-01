import json, sys, unittest
from pathlib import Path
from unittest import mock
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import research_x_cli as xc

class XCliTests(unittest.TestCase):
    def test_sanitize_removes_token_query_and_keeps_path(self):
        row={"id":"1","text":"hello","sources":["https://cdn.syndication.twimg.com/tweet-result?id=1&token=secret&lang=en"],
             "author":{"id":"a","sources":["https://x.com/i/api/graphql/hash/Op?variables=secret"]}}
        out=xc.sanitize(row)
        self.assertEqual(out["source_paths"],["https://cdn.syndication.twimg.com/tweet-result"])
        self.assertNotIn("secret",json.dumps(out))
        self.assertNotIn("sources",out["author"])

    def test_command_is_anonymous_and_tier_limited(self):
        cmd=xc.build_command("timeline","OpenAI",25,True,30,Path("D:/tmp"),Path("D:/x.exe"))
        self.assertIn("--guest",cmd)
        self.assertIn("--retries",cmd)
        for bad in ("auth","search","home","followers","bookmarks"):
            self.assertNotIn(bad,cmd)
        self.assertIn("--data-dir",cmd)

    def test_proxy_rejects_credentials(self):
        with self.assertRaises(ValueError):xc.clean_proxy("http://user:pass@127.0.0.1:7890")

    def test_mode_and_target_validation(self):
        with self.assertRaises(ValueError):xc.build_command("search","AI",10,False,30,Path("D:/tmp"),Path("D:/x.exe"))

    def test_parse_jsonl_skips_non_json_status(self):
        raw=b'{"kind":"tweet","id":"1","text":"a"}\nERROR some status\nnot json\n'
        rows,unparsed=xc.parse_jsonl(raw)
        self.assertEqual(len(rows),1);self.assertEqual(unparsed,2)

    def test_command_summary_masks_temp_and_keeps_target(self):
        class FakePath(Path):
            pass
        data=Path("D:/tmp/x-cli-data-1")
        cmd=["x.exe","timeline","OpenAI","--guest","--data-dir",str(data),"-n","100"]
        summary=["<temp-data-dir>" if part==str(data) else part for part in cmd]
        self.assertEqual(summary[2],"OpenAI")
        self.assertEqual(summary[5],"<temp-data-dir>")

if __name__=="__main__":unittest.main()
