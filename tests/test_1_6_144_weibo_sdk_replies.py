from pathlib import Path
import hashlib, json, unittest

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets/live-receipts-1.6.144'
VENDOR = ROOT / 'assets/vendor/weibo-sdk-0.8.0'
WRAPPER = ROOT / 'scripts/research_weibo_sdk_replies.mjs'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Release1144WeiboSDKTests(unittest.TestCase):
    def test_vendored_sdk_is_self_contained_and_licensed(self):
        bundle = VENDOR / 'browser.mjs'
        self.assertTrue(bundle.is_file())
        self.assertGreater(bundle.stat().st_size, 500_000)
        license_text = (VENDOR / 'LICENSE.md').read_text(encoding='utf-8')
        self.assertIn('MIT License', license_text)
        meta = json.loads((VENDOR / 'package.json').read_text(encoding='utf-8'))
        self.assertEqual(meta['name'], '@chilfish/weibo-sdk')
        self.assertEqual(meta['version'], '0.8.0')
        source = WRAPPER.read_text(encoding='utf-8')
        self.assertIn('browser.mjs', source)
        self.assertIn("auth: 'guest'", source)
        for forbidden in ('--cookie-file', 'COOKIE_FILE', 'browser-profile', 'userDataDir'):
            self.assertNotIn(forbidden, source)

    def test_result_never_claims_a_complete_tree(self):
        for name in ('weibo-sdk-smoke', 'weibo-sdk-full'):
            result = json.loads((ASSETS / name / 'weibo-sdk-replies-result.json').read_text(encoding='utf-8'))
            self.assertEqual(result['schema'], 'research-weibo-sdk-replies-v1')
            self.assertEqual(result['auth'], 'guest')
            self.assertFalse(result['complete'])
            self.assertFalse(result['cookie_file_read'])
            self.assertFalse(result['token_read'])
            self.assertFalse(result['browser_profile_read'])
            self.assertEqual(result['automatic_retries'], 0)
            self.assertGreater(result['replies_read'], 0)
            self.assertEqual(len(result['replies']), result['replies_read'])

    def test_manifest_binds_sdk_and_raw_receipts(self):
        for name in ('weibo-sdk-smoke', 'weibo-sdk-full'):
            directory = ASSETS / name
            manifest = json.loads((directory / 'manifest.json').read_text(encoding='utf-8'))
            self.assertEqual(manifest['sdk']['sha256'], digest(VENDOR / 'browser.mjs'))
            self.assertEqual(manifest['result']['sha256'], digest(directory / 'weibo-sdk-replies-result.json'))
            raw = directory / 'raw-replies.ndjson'
            self.assertEqual(manifest['raw']['sha256'], digest(raw))
            lines = raw.read_text(encoding='utf-8').splitlines()
            self.assertTrue(lines)
            for line in lines:
                row = json.loads(line)
                self.assertEqual(row['sha256'], hashlib.sha256(json.dumps(row['raw'], ensure_ascii=False, separators=(',', ':')).encode('utf-8')).hexdigest())

    def test_full_read_expands_replies_beyond_embedded_samples(self):
        result = json.loads((ASSETS / 'weibo-sdk-full' / 'weibo-sdk-replies-result.json').read_text(encoding='utf-8'))
        self.assertEqual(result['post_id'], '5352434046339577')
        self.assertGreaterEqual(result['roots_targeted'], 700)
        self.assertGreater(result['replies_read'], 1424)


if __name__ == '__main__':
    unittest.main()

