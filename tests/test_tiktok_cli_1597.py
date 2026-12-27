import json, sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import research_tiktok_cli as tc

class TikTokCliTests(unittest.TestCase):
    def test_signed_urls_are_reduced_to_paths(self):
        row={"id":"1","cover":"https://p16.tiktokcdn.com/a.jpg?x-signature=secret&x-expires=1",
             "play_addr":"https://v16.tiktokcdn.com/video/x/?token=abc&tk=def",
             "text":"see https://www.tiktok.com/@u/video/1?u_code=secret"}
        out=tc.sanitize(row)
        blob=json.dumps(out)
        self.assertNotIn("secret",blob)
        self.assertNotIn("x-signature",blob)
        self.assertNotIn("token=abc",blob)
        self.assertEqual(out["cover"],"https://p16.tiktokcdn.com/a.jpg")
        self.assertEqual(out["play_addr"],"https://v16.tiktokcdn.com/video/x/")

    def test_cookie_like_keys_are_dropped(self):
        out=tc.sanitize({"cookie":"secret","normal":"ok","authorization":"Bearer x"})
        self.assertEqual(out,{"normal":"ok"})

    def test_only_read_modes_exposed(self):
        for mode in ("video","raw","comments","replies","user","posts","search"):
            cmd=tc.build_command(mode,"abc",10,30,Path("D:/tmp"))
            self.assertEqual(cmd[1],mode)
            self.assertIn("--data-dir",cmd)
        with self.assertRaises(ValueError):tc.build_command("upload","abc",10,30,Path("D:/tmp"))

    def test_command_contains_no_credentials(self):
        cmd=tc.build_command("video","123",10,30,Path("D:/tmp"))
        self.assertFalse(any("cookie" in str(x).lower() or "token" in str(x).lower() for x in cmd))

    def test_proxy_rejects_credentials(self):
        with self.assertRaises(ValueError):tc.run(type("A",(),{"mode":"video","target":"1","output_dir":"D:/x","proxy":"http://u:p@h:1","limit":1,"timeout":10})())

    def test_parse_records_json_and_jsonl(self):
        rows,bad=tc.parse_records(b'[{"id":"1","text":"a"}]\n')
        self.assertEqual(len(rows),1);self.assertEqual(bad,0)
        rows,bad=tc.parse_records(b'{"id":"1"}\nstatus line\n')
        self.assertEqual(len(rows),1);self.assertEqual(bad,1)

if __name__=="__main__":unittest.main()