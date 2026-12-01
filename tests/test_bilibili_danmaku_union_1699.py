import json, pathlib, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import research_bilibili_danmaku_union as m

META = {"oid": "123", "parsed": {"count_hint": 377, "command_danmaku": [{
    "command_type": "#VOTE#", "title": "投票弹幕", "position_ms": 17500,
    "payload": {"vote_id": 1, "question": "选哪个", "options": [
        {"idx": 1, "desc": "甲", "cnt": 2}], "secret": "drop"},
    "payload_parse_error": False}], "special_danmaku_urls": []}}
SEGMENTS = {"oid": "123", "bvid": "BV1", "danmaku": [{"text": "普通弹幕"}]}


class T(unittest.TestCase):
    def test_summary_drops_unlisted_payload_keys(self):
        summary = m.command_summary(META["parsed"]["command_danmaku"][0])
        self.assertEqual(summary["command_type"], "#VOTE#")
        self.assertEqual(summary["payload_summary"]["question"], "选哪个")
        self.assertNotIn("secret", json.dumps(summary, ensure_ascii=False))

    def test_union_requires_same_oid_and_writes_result(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            (root / "meta").mkdir(); (root / "seg").mkdir(); (root / "out").mkdir()
            (root / "meta" / "bilibili-danmaku-meta-result.json").write_text(
                json.dumps(META), encoding="utf-8")
            (root / "seg" / "danmaku-segments-result.json").write_text(
                json.dumps(SEGMENTS), encoding="utf-8")
            args = m.argparse.Namespace(meta_dir=str(root / "meta"),
                                        segments_dir=str(root / "seg"),
                                        output_dir=str(root / "out"))
            m.run(args)
            result = json.loads((root / "out" / "bilibili-danmaku-union-result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["oid"], "123")
            self.assertEqual(result["regular_danmaku_read"], 1)
            self.assertEqual(result["command_danmaku_read"], 1)
            self.assertEqual(result["count_hint"], 377)
            self.assertFalse(result["complete"])
            self.assertEqual(len(result["input_receipts"]), 2)

    def test_oid_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            (root / "meta").mkdir(); (root / "seg").mkdir()
            bad = dict(SEGMENTS); bad["oid"] = "other"
            (root / "meta" / "bilibili-danmaku-meta-result.json").write_text(json.dumps(META), encoding="utf-8")
            (root / "seg" / "danmaku-segments-result.json").write_text(json.dumps(bad), encoding="utf-8")
            args = m.argparse.Namespace(meta_dir=str(root / "meta"),
                                        segments_dir=str(root / "seg"),
                                        output_dir=str(root / "out"))
            with self.assertRaises(SystemExit):
                m.run(args)


if __name__ == "__main__":
    unittest.main()
