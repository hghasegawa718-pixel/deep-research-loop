from pathlib import Path
import hashlib,json,unittest
ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets/live-receipts-1.6.142'

class Release1142BoundaryTests(unittest.TestCase):
    def test_manifest_hashes(self):
        manifest=json.loads((ASSETS/'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['schema'],'live-receipts-1.6.142')
        self.assertEqual(len(manifest['files']),5)
        for row in manifest['files']:
            p=ROOT/row['path']
            self.assertTrue(p.is_file(),row['path'])
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),row['stored_sha256'])
            self.assertEqual(p.stat().st_size,row['bytes'])

    def test_raw_receipt_hashes_are_recorded(self):
        for name in ['reddit-rss-summary.json','anonymous-reader-backends-summary.json','wayback-cdx-summary.json','douyin-signed-reply-summary.json','douyin-upstream-contract-summary.json']:
            obj=json.loads((ASSETS/'boundaries'/name).read_text(encoding='utf-8'))
            self.assertFalse(obj['complete'])
            self.assertTrue(obj['raw_receipts'])
            for r in obj['raw_receipts']:
                self.assertEqual(len(r['sha256']),64)
                self.assertGreater(r['bytes'],0)

    def test_classifications(self):
        reddit=json.loads((ASSETS/'boundaries/reddit-rss-summary.json').read_text(encoding='utf-8'))
        self.assertEqual(reddit['classification'],'NEED_LOGIN/LOGIN_SHELL')
        self.assertEqual(reddit['observations']['header_variants']['status_200'],2)
        readers=json.loads((ASSETS/'boundaries/anonymous-reader-backends-summary.json').read_text(encoding='utf-8'))
        self.assertEqual(readers['classification'],'TARGET_BLOCK_NOT_BACKEND_OUTAGE')
        self.assertEqual(len(readers['observations']['control_example_com']),2)
        way=json.loads((ASSETS/'boundaries/wayback-cdx-summary.json').read_text(encoding='utf-8'))
        self.assertTrue(way['observations']['all_empty_array'])
        douyin=json.loads((ASSETS/'boundaries/douyin-signed-reply-summary.json').read_text(encoding='utf-8'))
        self.assertEqual(douyin['classification'],'EMBEDDED_PREVIEWS_ONLY')
        self.assertEqual(douyin['observations']['page_click_gate']['reply_requests'],0)
        self.assertTrue(all(v['bytes_text']==0 for v in douyin['observations']['signed_reply_variants'].values()))

if __name__=='__main__': unittest.main()
