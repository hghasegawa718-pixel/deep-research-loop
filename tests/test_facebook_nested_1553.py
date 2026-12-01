"""Offline guard: reply-id permalinks must not be reported as root ids."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_facebook_mobile_replies as fb  # noqa: E402


class NestedTargetTests(unittest.TestCase):
    def test_reply_id_resolves_to_parent_thread(self):
        targets = [{"id": "1016859561262372", "author": "A", "body": "root body"}]
        replies = [{"id": "1016859561262372", "parent_hint": "1032857456032245",
                    "author": "B", "body": "reply body"}]
        rows = fb.resolve_targets(targets, replies)
        self.assertTrue(rows[0]["requested_id_is_reply"])
        self.assertEqual(rows[0]["resolved_root_id"], "1032857456032245")

    def test_root_id_is_not_marked_as_reply(self):
        rows = fb.resolve_targets([{"id": "1"}], [{"id": "2", "parent_hint": "1"}])
        self.assertFalse(rows[0]["requested_id_is_reply"])
        self.assertEqual(rows[0]["resolved_root_id"], "1")


if __name__ == "__main__":
    unittest.main()
