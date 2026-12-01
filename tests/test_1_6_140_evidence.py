from pathlib import Path
import hashlib, json, unittest
ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets/live-receipts-1.6.140'

class Release1140EvidenceTests(unittest.TestCase):
    def test_manifest_hash_and_expanded_samples(self):
        manifest=json.loads((ASSETS/'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['schema'],'live-receipts-1.6.140')
        by_path={row['path'].replace('\\','/'):row for row in manifest['files']}
        self.assertEqual(len(by_path),len(manifest['files']))
        for rel,row in by_path.items():
            p=ROOT/rel
            self.assertTrue(p.is_file(),rel)
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),row['stored_sha256'],rel)
        for platform,expected in [('facebook',100),('instagram',100),('x',100)]:
            rel=f'assets/live-receipts-1.6.140/zocial-expanded/{platform}/result.json'
            rec=json.loads((ROOT/rel).read_text(encoding='utf-8'))
            self.assertEqual(rec['status'],'ok')
            self.assertEqual(rec['comments_returned'],expected)
            self.assertFalse(rec['pagination']['complete'])
            self.assertFalse(rec['credential_handling']['user_cookie_read'])
            self.assertFalse(rec['credential_handling']['browser_profile_used'])
            self.assertEqual(len(rec['comments']),expected)

    def test_boundary_receipts(self):
        getx=json.loads((ASSETS/'getxapi-boundary/direct-result.json').read_text(encoding='utf-8'))
        self.assertEqual(getx['http_status'],401)
        self.assertIn('Please verify',getx['head'])
        jd=json.loads((ASSETS/'ecom-boundary/jd-taobao-result.json').read_text(encoding='utf-8'))
        self.assertEqual([r['name'] for r in jd],['jd_summaries','jd_page','jd_club_page','taobao_feed'])
        self.assertEqual([r['http_status'] for r in jd][:3],[444,404,444])
        qovia=json.loads((ASSETS/'ecom-boundary/qovia-result.json').read_text(encoding='utf-8'))
        self.assertEqual(qovia['http_status'],401)
        limit=json.loads((ASSETS/'ecom-boundary/zocial-reddit-limit.json').read_text(encoding='utf-8'))
        self.assertEqual(limit['status'],'failed')
        self.assertIn('Sign in',limit['error'])

if __name__=='__main__': unittest.main()
