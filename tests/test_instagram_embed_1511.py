import json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'scripts'))
import research_instagram_embed as ie

SAMPLE='''<div class="Embed" data-permalink="https://www.instagram.com/p/ABC12/?utm_source=ig_embed" data-media-type="GraphImage" data-media-id="99" data-owner-id="7"><div><div class="Header"><div class="AvatarContainer"><a class="Avatar" href="https://www.instagram.com/owner_name/?utm_source=ig_embed"><img class="EmbeddedMediaImage" alt="Instagram post shared by @owner_name" src="https://cdn.example.com/a.jpg?token=secret"></a>'''

class InstagramEmbedTests(unittest.TestCase):
    def test_parse_url(self):
        self.assertEqual(ie.parse_post('https://www.instagram.com/reel/ABC12/?x=1')['shortcode'],'ABC12')
        for bad in ['https://example.com/p/ABC12','https://u:p@instagram.com/p/ABC12','https://instagram.com/']:
            with self.assertRaises(ValueError): ie.parse_post(bad)
    def test_parse_embed_and_sanitize_media_url(self):
        post=ie.parse_embed(SAMPLE,'ABC12')
        self.assertEqual(post['owner_username'],'owner_name')
        self.assertEqual(post['media_id'],'99')
        self.assertEqual(post['preview_media_url'],'https://cdn.example.com/a.jpg')
        self.assertEqual(post['comments'],[])
        self.assertFalse(post['comments_status'] == 'complete')
    def test_run_writes_bounded_result(self):
        with tempfile.TemporaryDirectory() as td:
            args=mock.Mock(url='https://www.instagram.com/p/ABC12/',output_dir=td,proxy=None,timeout=5)
            with mock.patch.object(ie,'fetch',return_value={'url':'x','http_status':200,'raw':SAMPLE.encode(),'error':None}):
                self.assertEqual(ie.run(args),0)
            out=json.loads((Path(td)/'instagram-embed-result.json').read_text(encoding='utf-8'))
            self.assertEqual(out['status'],'ok'); self.assertFalse(out['complete'])

if __name__=='__main__': unittest.main()
