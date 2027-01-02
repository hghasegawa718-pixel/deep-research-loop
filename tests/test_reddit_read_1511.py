import json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'scripts'))
import research_reddit_read as rr

class RedditReadFallbackTests(unittest.TestCase):
    def test_uses_direct_json_when_successful(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            (base/'direct-json').mkdir()
            (base/'direct-json'/'reddit-public-result.json').write_text(json.dumps({'status':'ok','posts':[]}),encoding='utf-8')
            args=mock.Mock(url='https://www.reddit.com/r/x/comments/1/a/',output_dir=td,timeout=30)
            def fake_invoke(script,a,out):
                return {'returncode':0,'stdout':'','stderr':''}
            with mock.patch.object(rr,'invoke',side_effect=fake_invoke):
                code=rr.run(args)
            out=json.loads((base/'reddit-read-result.json').read_text(encoding='utf-8'))
            self.assertEqual(code,0); self.assertEqual(out['selected']['route'],'reddit_public_json')
    def test_falls_back_to_public_web_reader(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            (base/'direct-json').mkdir()
            (base/'direct-json'/'reddit-public-result.json').write_text(json.dumps({'status':'failed'}),encoding='utf-8')
            (base/'agent-reach-web-read').mkdir()
            (base/'agent-reach-web-read'/'agent-reach-result.json').write_text(json.dumps({'status':'ok','items':[{'url':'https://www.reddit.com/r/x/comments/1/a/','text':'body'}]}),encoding='utf-8')
            args=mock.Mock(url='https://www.reddit.com/r/x/comments/1/a/',output_dir=td,timeout=30)
            with mock.patch.object(rr,'invoke',return_value={'returncode':0,'stdout':'','stderr':''}):
                code=rr.run(args)
            out=json.loads((base/'reddit-read-result.json').read_text(encoding='utf-8'))
            self.assertEqual(code,0); self.assertEqual(out['selected']['route'],'agent_reach_public_web_read')
            self.assertFalse(out['complete'])

    def test_mismatched_saved_archive_is_not_evidence_and_denial_stops(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            for filename, data in [('direct-json/reddit-public-result.json', {'status':'blocked'}),
                                   ('arctic-shift-archive/reddit-archive-result.json', {'status':'ok','post_id':'other'})]:
                dest = base / filename
                dest.parent.mkdir()
                dest.write_text(json.dumps(data))
            with mock.patch.object(rr, 'invoke', return_value={'returncode':2}) as invoke:
                code = rr.run(mock.Mock(url='https://www.reddit.com/r/x/comments/1khbx7l/',output_dir=td,timeout=90))
            self.assertEqual(invoke.call_count, 3)
            self.assertEqual(code, 2)
            self.assertIsNone(json.loads((base/'reddit-read-result.json').read_bytes())['selected'])

    def test_uses_archive_when_direct_and_web_reader_fail(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            (base/'direct-json').mkdir()
            (base/'direct-json'/'reddit-public-result.json').write_text(json.dumps({'status':'blocked'}),encoding='utf-8')
            (base/'arctic-shift-archive').mkdir()
            (base/'arctic-shift-archive'/'reddit-archive-result.json').write_text(json.dumps({
                'status':'ok','post_id':'1khbx7l','roots_returned':2,'comments_returned':5,'max_depth':2,
                'comments':[{'id':'a','body':'x'}]}),encoding='utf-8')
            args=mock.Mock(url='https://www.reddit.com/r/x/comments/1khbx7l/',output_dir=td,timeout=90)
            with mock.patch.object(rr,'invoke',return_value={'returncode':2,'stdout':'','stderr':''}):
                code=rr.run(args)
            out=json.loads((base/'reddit-read-result.json').read_text(encoding='utf-8'))
        self.assertEqual(code,0)
        self.assertEqual(out['selected']['route'],'arctic_shift_archive')
        self.assertEqual(out['selected']['comments_returned'],5)
        self.assertFalse(out['complete'])


if __name__=='__main__': unittest.main()
