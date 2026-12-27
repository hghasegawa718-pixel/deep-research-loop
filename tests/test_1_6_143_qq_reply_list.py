from pathlib import Path
import hashlib,json,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import research_qq_channel_comments as m
ASSETS=ROOT/'assets/live-receipts-1.6.143'

class Release1143QQReplyTests(unittest.TestCase):
    def test_manifest_hashes(self):
        man=json.loads((ASSETS/'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(man['schema'],'live-receipts-1.6.143')
        for row in man['files']:
            p=ROOT/row['path'];self.assertTrue(p.is_file(),row['path'])
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),row['sha256'])
            self.assertEqual(p.stat().st_size,row['bytes'])
    def test_live_summary(self):
        s=json.loads((ASSETS/'qq-channel/summary.json').read_text(encoding='utf-8'))
        self.assertEqual(s['root_comments'],14);self.assertEqual(s['replies_read'],14)
        self.assertEqual(s['comment_count_hint'],30);self.assertFalse(s['complete'])
        self.assertEqual(s['reply_list_probe']['reply_list_num'],20)
        self.assertTrue(all(r['bytes']>0 and len(r['sha256'])==64 for r in s['records']))
    def test_dedupe_unions_replies(self):
        rows=[{'id':'c1','body':'a','replies':[{'id':'r1','body':'x'}]},
              {'id':'c1','body':'a','replies':[{'id':'r1','body':'x'},{'id':'r2','body':'y'}]},
              {'id':'c2','body':'b','replies':[]}]
        merged=m.dedupe(rows)
        self.assertEqual(len(merged),2)
        self.assertEqual([r['id'] for r in merged[0]['replies']],['r1','r2'])
    def test_default_reply_list_num(self):
        src=(_paths.find_script(ROOT, "scripts/research_qq_channel_comments.py")).read_text(encoding='utf-8')
        self.assertIn('"--reply-list-num", type=int, default=20',src)
        self.assertIn('"replyListNum": args.reply_list_num',src)

if __name__=='__main__':unittest.main()
