"""Integrity and completeness tests for the India Civilization Hex Map datasets and HTML bundle."""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP_PATH = ROOT / "output" / "india_civ_map.json"
COMPACT_PATH = ROOT / "output" / "india_civ_compact.json"
INDEX_HTML = ROOT / "index.html"


class TestIndiaCivMap(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.full = json.loads(MAP_PATH.read_text(encoding="utf-8"))
        cls.compact = json.loads(COMPACT_PATH.read_text(encoding="utf-8"))

    def test_full_grid_and_survey_of_india_coverage(self) -> None:
        s = self.full["metadata"]["summary"]
        self.assertEqual(s["cols"], 84)
        self.assertEqual(s["rows"], 104)
        self.assertEqual(len(self.full["tiles"]), 84 * 104)
        india_tiles = [t for t in self.full["tiles"] if t["territory"] == "india"]
        self.assertGreaterEqual(len(india_tiles), 2600)

        # Verify uncut northern, eastern, western, southern Survey of India extent
        lats = [t["lat"] for t in india_tiles]
        lons = [t["lon"] for t in india_tiles]
        self.assertGreater(max(lats), 36.5)  # Northern Ladakh/J&K
        self.assertLess(min(lats), 7.5)      # Southern Nicobar/Tamil Nadu
        self.assertLess(min(lons), 69.0)     # Western Gujarat (Kutch)
        self.assertGreater(max(lons), 96.5)  # Eastern Arunachal Pradesh

    def test_entities_counts(self) -> None:
        self.assertEqual(len(self.full["cities"]), 50)
        self.assertEqual(len(self.full["resources"]), 55)
        self.assertEqual(len(self.full["natural_wonders"]), 8)
        self.assertEqual(len(self.full["cultural_wonders"]), 5)
        self.assertEqual(len(self.full["infrastructure"]), 41)
        self.assertEqual(len(self.full["trade_corridors"]), 8)
        self.assertGreaterEqual(len(self.full["districts_civ"]), 40)

    def test_compact_rle_and_html_parity(self) -> None:
        total = 0
        for part in self.compact["tile_rle"].split(";"):
            total += int(part.split("*")[0]) if "*" in part else 1
        self.assertEqual(total, 84 * 104)

        html = INDEX_HTML.read_text(encoding="utf-8")
        m = re.search(r"const COMPACT = (\{.*?\});\s*\n", html, flags=re.DOTALL)
        self.assertIsNotNone(m)
        embedded = json.loads(m.group(1))
        self.assertEqual(embedded, self.compact)


if __name__ == "__main__":
    unittest.main()
