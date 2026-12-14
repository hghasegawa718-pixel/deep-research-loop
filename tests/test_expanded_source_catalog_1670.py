"""Offline checks for the expanded source catalog."""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))


class ExpandedSourceCatalog1670(unittest.TestCase):
    def test_catalog_counts_and_adapters(self):
        data = json.loads((HERE.parent / "assets/expanded-source-catalog-1.6.70.json").read_text(encoding="utf-8"))
        self.assertEqual(data["base_social_platforms"], 12)
        self.assertEqual(data["added_source_categories"], 16)
        self.assertEqual(len(data["categories"]), 16)
        self.assertEqual(data["awr_channels"], 94)
        self.assertEqual(data["awr_adapter_scripts"], 90)
        self.assertFalse(data["all_samples_complete"])
        for row in data["categories"]:
            self.assertFalse(row["complete"])
            for adapter in row["adapters"]:
                self.assertTrue(_paths.find_script(SCRIPTS, adapter).is_file(), adapter)

    def test_social_routes_links_expanded_catalog(self):
        data = json.loads((HERE.parent / "assets/social-routes.json").read_text(encoding="utf-8"))
        expanded = data["expanded_source_coverage"]
        self.assertEqual(expanded["base_social_platforms"], 12)
        self.assertEqual(expanded["added_source_categories"], 16)
        self.assertTrue((HERE.parent / expanded["catalog"]).is_file())


if __name__ == "__main__":
    unittest.main()
