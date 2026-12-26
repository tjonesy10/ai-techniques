import unittest
from tools.tabular_context_cpu_audit import metrics

class TabularAuditTest(unittest.TestCase):
    def test_auc_ties(self):
        self.assertAlmostEqual(metrics([0,0,1,1],[.1,.5,.5,.9])["auc"],.875)
    def test_bad_prob(self):
        with self.assertRaises(ValueError):metrics([0,1],[.2,1.5])
