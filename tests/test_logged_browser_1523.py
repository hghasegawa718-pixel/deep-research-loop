"""Offline checks for authorized persistent-browser adapters."""
import subprocess
import sys
import unittest
from pathlib import Path

P = Path(__file__).resolve().parents[1] / "scripts"


class LoggedBrowserTests(unittest.TestCase):
    def test_generic_adapter_never_persists_credential_values(self):
        src = (_paths.find_script(P, "research_logged_browser.py")).read_text(encoding="utf-8")
        self.assertIn('"cookies_read": False', src)
        self.assertIn('"credential_values_persisted": False', src)
        self.assertIn("--profile-dir", src)

    def test_xhs_browser_supports_authorized_persistent_profile(self):
        out = subprocess.run([sys.executable, str(_paths.find_script(P, "research_xhs_browser.py")), "--help"],
                             capture_output=True, text=True).stdout
        self.assertIn("--persist", out)


if __name__ == "__main__":
    unittest.main()
