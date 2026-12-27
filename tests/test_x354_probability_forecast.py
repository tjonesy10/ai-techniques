import unittest
from tools.x354_probability_forecast import restricted_prob,score_prob,aggregate
class TestForecast(unittest.TestCase):
    def test_label_mapping(self):
        self.assertAlmostEqual(restricted_prob(1000,999)+restricted_prob(999,1000),1)
        self.assertEqual(restricted_prob(0,0),.5)
    def test_oracle_regret(self):
        for p in (0.,.1,.25,.5,.75,.9,1.):
            row=score_prob(p,p,"accept")
            self.assertEqual(row["mse"],0)
            for r in row["regret"].values():self.assertAlmostEqual(r,0)
    def test_wrong_confidence_penalty(self):
        a=score_prob(.95,.01,"accept")
        self.assertGreater(a["mse"],.8)
        self.assertGreater(a["kl"],3)
        self.assertGreater(a["regret"]["1/1"],.8)
    def test_aggregate_count(self):
        a=aggregate([(.5,.5,"accept"),(.7,.7,"reject")])
        self.assertEqual(a["n"],2);self.assertAlmostEqual(a["mse"],0)
