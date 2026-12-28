import json, unittest
from pathlib import Path
from tools.x436_decision_domain_risk import action, independent_action, controls, calibrate
class DomainRiskTests(unittest.TestCase):
    def test_controls(self):
        self.assertEqual(controls(),10)
    def test_consensus_not_authority(self):
        seq=[("b",.95)]*4
        self.assertEqual(action(seq,"four",(.9,)),("b",4))
        self.assertEqual(independent_action(seq,"four",(.9,)),("b",4))
        # Correctness is evaluated separately; confidence cannot transform b into gold a.
        self.assertNotEqual(action(seq,"four",(.9,))[0],"a")
        thresholds,summary=calibrate([(seq,"a")]*60,"four")
        self.assertEqual(thresholds,(1.01,))
        self.assertIsNone(summary)
    def test_recorded_failure(self):
        p=Path(__file__).resolve().parents[1]/"runs/X436-dev-001"
        m=json.loads((p/"metrics.json").read_text())
        self.assertEqual(m["scored_policies"],1814*7*5)
        self.assertEqual(sum(m["gates"].values()),3)
        self.assertEqual(m["aggregate"]["four"]["wrong"],292)
        self.assertFalse(m["gates"]["transfer_risk"])
