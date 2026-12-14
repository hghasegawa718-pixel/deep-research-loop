from pathlib import Path
import hashlib, json, unittest
ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets/live-receipts-1.6.141'

class Release1141Tests(unittest.TestCase):
    def test_manifest_hashes(self):
        manifest=json.loads((ASSETS/'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['schema'],'live-receipts-1.6.141')
        for row in manifest['files']:
            p=ROOT/row['path']
            self.assertTrue(p.is_file(),row['path'])
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),row['stored_sha256'])

    def test_socialfetch_x_receipts(self):
        for name in ['post','user']:
            rec=json.loads((ASSETS/f'socialfetch-x/{name}/result.json').read_text(encoding='utf-8'))
            self.assertEqual(rec['status'],'ok')
            self.assertTrue(rec['payload']['ok'])
            self.assertFalse(rec['complete'])
            self.assertFalse(rec['cookies_read'])
            self.assertIsNotNone(rec['proxy'])
        post=json.loads((ASSETS/'socialfetch-x/post/result.json').read_text(encoding='utf-8'))
        self.assertEqual(post['payload']['data']['id'],'2111180963661435219')
        self.assertIn('text',post['payload']['data'])

    def test_adapter_encoding_and_proxy(self):
        src=(_paths.find_script(ROOT, "scripts/research_socialfetch.py")).read_text(encoding='utf-8')
        self.assertIn('PYTHONIOENCODING',src)
        self.assertIn('utf-8',src)
        self.assertIn('"--proxy"',src)
        self.assertIn('proxy_must_be_http_host_port_without_credentials',src)

    def test_boundaries(self):
        probe=json.loads((ASSETS/'boundaries/tiktok-dom-probe.json').read_text(encoding='utf-8'))
        value=json.loads(json.loads(probe['stdout'])['results'][1]['value'])
        self.assertEqual(sum(value['cls'].values()),0)
        lurk=json.loads((ASSETS/'boundaries/lurkapi-401.json').read_text(encoding='utf-8'))
        self.assertTrue(all(row['detail'].endswith('401: Unauthorized') for row in lurk))

if __name__=='__main__': unittest.main()
