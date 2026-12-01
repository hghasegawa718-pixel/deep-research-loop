import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
import research_bilibili_wbi_union as union


class BilibiliWbiUnion1516(unittest.TestCase):
    def test_merge_deduplicates_by_rpid(self):
        rows = [
            {"rpid": "1", "sort_mode": 3},
            {"rpid": "1", "sort_mode": 2},
            {"rpid": "2", "sort_mode": 2},
            {"rpid": None, "sort_mode": 3},
        ]
        self.assertEqual([row["rpid"] for row in union.merge(rows)], ["1", "2"])

    def test_read_mode_stops_on_failure_and_records_receipt(self):
        response = {"http_status": 412}
        with mock.patch.object(union, "read_root_page", return_value=(
                response, {"replies": [{"rpid_str": "9"}], "cursor": {"is_end": False}}, "http_412")):
            rows, receipts = union.read_mode("123", 3, 49, 3, "mixin", 10)
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0]["error"], "http_412")

    def test_read_mode_advances_offset_and_bounded_pages(self):
        responses = [
            ({"http_status": 200}, {"replies": [{"rpid_str": "1"}],
             "cursor": {"pagination_reply": {"next_offset": "abc"}}}, None),
            ({"http_status": 200}, {"replies": [{"rpid_str": "2"}], "cursor": {}}, None),
        ]
        with mock.patch.object(union, "read_root_page", side_effect=responses) as reader:
            rows, receipts = union.read_mode("123", 2, 49, 3, "mixin", 10)
        self.assertEqual([row["rpid"] for row in rows], ["1", "2"])
        self.assertEqual(reader.call_args_list[1].args[3], "abc")
        self.assertEqual(len(receipts), 2)


if __name__ == "__main__":
    unittest.main()
