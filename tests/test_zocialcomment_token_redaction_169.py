import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import research_zocialcomment_comments as z


class ZocialTokenRedaction169(unittest.TestCase):
    def test_transient_token_is_removed_from_raw_text(self):
        text = '{"downloadToken":"abc-123","ids":["abc-123"]}'
        self.assertNotIn("abc-123", z.redact_transient_token(text, "abc-123"))
        self.assertIn("<redacted>", z.redact_transient_token(text, "abc-123"))


if __name__ == "__main__":
    unittest.main()
