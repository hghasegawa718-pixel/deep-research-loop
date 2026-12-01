"""Offline checks for multi-source anonymous YouTube comment union (1.5.43)."""
import json, sys, tempfile, unittest
from pathlib import Path
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import research_youtube_comment_union as U


class YoutubeUnionMultiTests(unittest.TestCase):
    def test_multi_source_union_and_adlicio_synthetic_ids(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            def write(name, payload):
                path = base / name
                path.write_text(json.dumps(payload), encoding="utf-8")
                return str(path)
            y = write("y.json", {"comments": [{"id": "a", "text": "A"}]})
            i1 = write("i1.json", {"comments": [{"id": "b", "text": "B"}],
                                   "comment_count_hint": 3})
            i2 = write("i2.json", {"comments": [{"id": "c", "text": "C"}]})
            a = write("a.json", {"comments": [
                {"body": "D", "author": "x"}, {"body": "D", "author": "x"}]})
            out = base / "out"
            code = U.main(["--ytdlp-result", y, "--innertube-result", i1,
                           "--extra-innertube-result", i2, "--adlicio-result", a,
                           "--output-dir", str(out)])
            self.assertEqual(code, 0)
            result = json.loads((out / "youtube-comment-union-result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["union_unique"], 4)
            self.assertEqual(result["adlicio_rows"], 2)
            self.assertFalse(result["complete"])
            self.assertEqual(len(result["inputs"]), 4)
