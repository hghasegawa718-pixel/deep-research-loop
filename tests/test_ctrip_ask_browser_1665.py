import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import research_ctrip_ask_browser as cb


class CtripAskBrowserTests(unittest.TestCase):
    def test_url_gate(self):
        self.assertTrue(cb.URL_RE.match("https://you.ctrip.com/asks/detail?askId=16826114"))
        self.assertFalse(cb.URL_RE.match("https://you.ctrip.com/asks/detail?askId=abc"))

    def test_project(self):
        page = {"title": "Q", "answer_count_hint": 2,
                "answers": [{"body": "a"}, {"body": "b"}],
                "related_questions": [], "body_text": "Q a b"}
        out = cb.project(page)
        self.assertEqual(out["answers_read"], 2)
        self.assertEqual(out["title"], "Q")
        self.assertEqual(cb.project(None)["answers_read"], 0)


if __name__ == "__main__":
    unittest.main()
