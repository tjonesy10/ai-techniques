import copy
import json
from pathlib import Path
import unittest
from tools import x445_g17_vintages as x

class G17VintageTests(unittest.TestCase):
    def test_fixed_keys_and_sources(self):
        self.assertEqual(len(x.KEYS), 40)
        self.assertEqual(len(set(x.KEYS)), 40)
        self.assertEqual(len(x.FILES), 3)
        self.assertEqual(len(x.MODES), 4)
        self.assertEqual(len(x.DEV_EXPECT), 2)

    def test_published_receipt_rejects_corruption(self):
        path = Path(__file__).resolve().parents[1] / "runs/X445-heldout-001/metrics.json"
        report = json.loads(path.read_text())
        run = report["first"]
        self.assertTrue(x.audit(run))
        self.assertEqual(report["changed"] + report["unchanged"], 40)
        self.assertEqual(report["sha256"], report["repeat"]["sha256"])
        for key in ("trace", "stale", "corrupt", "historical"):
            corrupt = copy.deepcopy(run)
            corrupt[key].pop()
            self.assertFalse(x.audit(corrupt))
