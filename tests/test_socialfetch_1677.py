"""Offline checks for the bundled socialfetch adapter."""
import sys, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'scripts'))
import research_socialfetch as m  # noqa: E402

class Socialfetch1677(unittest.TestCase):
    def test_cli_bundled(self):
        self.assertTrue(m.CLI.is_file())
        self.assertTrue(m.CLI.read_bytes().startswith(b'#!/usr/bin/env python3'))

    def test_result_shape(self):
        self.assertEqual(m.SCHEMA,'research-socialfetch-v1')


if __name__=='__main__':
    unittest.main()
