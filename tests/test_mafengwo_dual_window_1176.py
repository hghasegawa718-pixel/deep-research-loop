import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import research_mafengwo_poi_comments as adapter

RECEIPT = ROOT / "assets/live-receipts-1.6.176/mafengwo-dual-window-1190/mafengwo-poi-comments-result.json"


class MafengwoDualWindow1176(unittest.TestCase):
    def test_default_types_are_disjoint_windows(self):
        self.assertEqual(adapter.DEFAULT_TYPES, "0,1")

    def test_live_receipt_is_bounded(self):
        data = json.loads(RECEIPT.read_text(encoding="utf-8"))
        windows = {row["type"]: row["new_unique"] for row in data["windows"]}
        self.assertGreater(windows[0], 0)
        self.assertGreater(windows[1], 0)
        self.assertGreaterEqual(data["unique_reviews"], 150)
        self.assertGreater(data["hinted_total"], data["unique_reviews"])
        self.assertFalse(data["complete"])
        self.assertFalse(data["cookies_read"])
        self.assertTrue(all(page.get("sha256") for page in data["pages"] if page.get("returned")))


if __name__ == "__main__":
    unittest.main()
