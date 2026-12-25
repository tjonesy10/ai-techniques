"""Findings scoreboard freshness and negative-result coverage."""
import unittest
from pathlib import Path

from tools.build_findings import render

ROOT = Path(__file__).resolve().parents[1]


class FindingsTests(unittest.TestCase):
    def test_checked_in_scoreboard_matches_ledgers(self):
        expected = render(ROOT)
        actual = (ROOT / "docs" / "findings.md").read_text(encoding="utf-8")
        self.assertEqual(actual, expected)

    def test_negative_examples_are_listed(self):
        text = (ROOT / "docs" / "findings.md").read_text(encoding="utf-8")
        self.assertIn("| X70 |", text)
        self.assertIn("| X73 |", text)
        self.assertIn("| X49 |", text)
        self.assertIn("20.9x slower", text)
        self.assertIn("0/120", text)
        self.assertIn("1/120", text)
