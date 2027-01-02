"""Structural regression checks for the retrospective annotations."""
import json
import unittest
from pathlib import Path
from tools import audit_x670_failures as a

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "runs/X670-dev-001"

class AuditReceiptTests(unittest.TestCase):
    def setUp(self):
        self.report = json.loads((RUN / "diagnostics/error-analysis.json").read_text())

    def test_frozen_source(self):
        self.assertEqual(a.b.digest(RUN / "manifest.json"), a.MANIFEST_SHA)
        self.assertEqual(self.report["manifest_sha256"], a.MANIFEST_SHA)
        self.assertEqual(self.report["source_sha256"], a.x.SHA)

    def test_exact_error_partition(self):
        counts = self.report["categories"]
        self.assertEqual(sum(x["escaped"] for x in counts.values()), 18)
        self.assertEqual(sum(x["vetoed"] for x in counts.values()), 14)
        self.assertEqual(len({x["row"] for x in self.report["errors"]}), 32)
        self.assertEqual({x["row"] for x in self.report["errors"]}, {r for group in a.TAGS.values() for r in group})

    def test_positive_counterparts(self):
        self.assertEqual({x["row"] for x in self.report["valid_counterparts"]}, set(a.CONTROL_NOTES))
        self.assertEqual(sum(self.report["correct_withheld"].values()), 153)

    def test_annotation_count_and_scope(self):
        self.assertEqual(self.report["target_expanded_match"], sum(x["target_expanded_match"] for x in self.report["errors"]))
        self.assertIn("posthoc", self.report["scope"])

    def test_incomplete_roster_rejected(self):
        with self.assertRaisesRegex(ValueError, "roster shape"):
            a.audit([], {"records": [], "arms": list(a.v.ARMS)})

if __name__ == "__main__":
    unittest.main()
