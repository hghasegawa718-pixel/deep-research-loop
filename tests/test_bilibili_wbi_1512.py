"""Offline tests for the public WBI-signed Bilibili root-comment adapter."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_bilibili_wbi_comments as bw  # noqa: E402


class BilibiliWbiTests(unittest.TestCase):
    def test_mixin_key_from_public_nav(self):
        nav = {"data": {"wbi_img": {
            "img_url": "https://i0.hdslb.com/bfs/wbi/" + "a" * 32 + ".png",
            "sub_url": "https://i0.hdslb.com/bfs/wbi/" + "b" * 32 + ".png",
        }}}
        expected = "".join(("a" * 32 + "b" * 32)[i] for i in bw.MIXIN_KEY_TABLE )[:32]
        self.assertEqual(bw.wbi_mixin_key(nav), expected)
        self.assertEqual(len(bw.wbi_mixin_key(nav)), 32)
        self.assertIsNone(bw.wbi_mixin_key({}))

    def test_signature_is_deterministic_and_filters_special_characters(self):
        with mock.patch.object(bw.time, "time", return_value=1700000000):
            first = bw.wbi_sign({"oid": "1", "q": "a!'()*b"}, "k" * 32)
            second = bw.wbi_sign({"oid": "1", "q": "ab"}, "k" * 32)
        self.assertEqual(first["w_rid"], second["w_rid"])
        self.assertEqual(first["wts"], 1700000000)

    def test_paging_stops_on_next_offset(self):
        first = {"replies": [{"rpid": 1, "content": {"message": "a"}, "member": {"uname": "A"}}],
                 "cursor": {"is_end": False, "pagination_reply": {"next_offset": "off1"}}}
        second = {"replies": [{"rpid": 2, "content": {"message": "b"}, "member": {"uname": "B"}}],
                  "cursor": {"is_end": True, "pagination_reply": {"next_offset": None}}}
        responses = [
            ({"http_status": 200}, first, None),
            ({"http_status": 200}, second, None),
        ]
        with mock.patch.object(bw, "read_root_page", side_effect=responses) as reader:
            with tempfile.TemporaryDirectory() as td:
                with mock.patch.object(bw, "api_get", side_effect=[
                    {"http_status": 200, "json": {"data": {"aid": 9, "bvid": "BV1izsg6XELY", "stat": {"reply": 2}}}},
                    {"http_status": 200, "json": {"data": {"wbi_img": {
                        "img_url": "https://x/" + "a" * 32 + ".png",
                        "sub_url": "https://x/" + "b" * 32 + ".png"}}}},
                ]), mock.patch.object(bw, "file_sha256", return_value="x"):
                    code = bw.main(["--input", "BV1izsg6XELY", "--output-dir", td, "--pages", "3"])
                result = json.loads((Path(td) / "bilibili-wbi-result.json").read_text(encoding="utf-8"))
        self.assertEqual(code, 0)
        self.assertEqual(result["roots_returned"], 2)
        self.assertEqual(result["pages_read"], 2)
        self.assertFalse(result["complete"])
        self.assertFalse(result["cookies_read"])
        self.assertEqual(reader.call_args_list[1].args[3], "off1")

    def test_failed_page_keeps_partial_evidence_and_fails(self):
        with mock.patch.object(bw, "read_root_page", return_value=(
            {"http_status": 412}, None, {"code": "PLATFORM_BLOCKED"}
        )):
            with tempfile.TemporaryDirectory() as td:
                with mock.patch.object(bw, "api_get", side_effect=[
                    {"http_status": 200, "json": {"data": {"aid": 9, "bvid": "BV1izsg6XELY", "stat": {"reply": 2}}}},
                    {"http_status": 200, "json": {"data": {"wbi_img": {
                        "img_url": "https://x/" + "a" * 32 + ".png",
                        "sub_url": "https://x/" + "b" * 32 + ".png"}}}},
                ]), mock.patch.object(bw, "file_sha256", return_value="x"):
                    code = bw.main(["--input", "BV1izsg6XELY", "--output-dir", td])
                result = json.loads((Path(td) / "bilibili-wbi-result.json").read_text(encoding="utf-8"))
        self.assertEqual(code, 2)
        self.assertEqual(result["error"]["code"], "PLATFORM_BLOCKED")
        self.assertEqual(result["roots_returned"], 0)


if __name__ == "__main__":
    unittest.main()

