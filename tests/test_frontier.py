"""Pareto frontier dominance and generated artifacts."""
import unittest
from pathlib import Path

from tools.build_frontier import dominates, mark_frontier, render

ROOT = Path(__file__).resolve().parents[1]


class FrontierTests(unittest.TestCase):
    def test_dominance(self):
        better = {
            "id": "a",
                "family": "demo", "quality_metric": "accuracy", "cost_metric": "elapsed", "cost_unit": "seconds", "boundary": "toy same workload",
            "quality_value": 0.9,
            "quality_direction": "higher",
            "cost_value": 1.0,
            "cost_kind": "measured",
        }
        worse = {
            "id": "b",
                "family": "demo", "quality_metric": "accuracy", "cost_metric": "elapsed", "cost_unit": "seconds", "boundary": "toy same workload",
            "quality_value": 0.8,
            "quality_direction": "higher",
            "cost_value": 2.0,
            "cost_kind": "measured",
        }
        self.assertTrue(dominates(better, worse))
        self.assertFalse(dominates(worse, better))

    def test_unknown_cost_cannot_dominate(self):
        a = {
            "id": "a",
                "family": "demo", "quality_metric": "accuracy", "cost_metric": "elapsed", "cost_unit": "seconds", "boundary": "toy same workload",
            "quality_value": 0.9,
            "quality_direction": "higher",
            "cost_value": None,
            "cost_kind": "unknown",
        }
        b = {
            "id": "b",
                "family": "demo", "quality_metric": "accuracy", "cost_metric": "elapsed", "cost_unit": "seconds", "boundary": "toy same workload",
            "quality_value": 0.8,
            "quality_direction": "higher",
            "cost_value": 2.0,
            "cost_kind": "measured",
        }
        self.assertFalse(dominates(a, b))

    def test_mark_frontier(self):
        points = [
            {
                "id": "a",
                "family": "demo", "quality_metric": "accuracy", "cost_metric": "elapsed", "cost_unit": "seconds", "boundary": "toy same workload",
                "quality_value": 0.9,
                "quality_direction": "higher",
                "cost_value": 1.0,
                "cost_kind": "measured",
            },
            {
                "id": "b",
                "family": "demo", "quality_metric": "accuracy", "cost_metric": "elapsed", "cost_unit": "seconds", "boundary": "toy same workload",
                "quality_value": 0.8,
                "quality_direction": "higher",
                "cost_value": 2.0,
                "cost_kind": "measured",
            },
        ]
        marked = {row["id"]: row for row in mark_frontier(points)}
        self.assertTrue(marked["a"]["on_frontier"])
        self.assertFalse(marked["b"]["on_frontier"])

    def test_checked_in_frontier_matches_ledger(self):
        markdown, charts = render(ROOT)
        self.assertEqual((ROOT / "docs" / "frontier.md").read_text(encoding="utf-8"), markdown)
        for family, svg in charts.items():
            self.assertEqual((ROOT / "docs" / "frontier" / f"{family}.svg").read_text(encoding="utf-8"), svg)
