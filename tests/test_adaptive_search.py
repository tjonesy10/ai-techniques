import unittest
from src.adaptive_search import solve

class AdaptiveSearchTests(unittest.TestCase):
    def test_exact_and_approximation(self):
        task={"seed":0,"weights":[3,4,5],"components":[{"cost":3,"covers":[0,1]},{"cost":2,"covers":[2]},
             {"cost":1,"covers":[0]},{"cost":1,"covers":[1]}],"budget":3,"conflicts":[[1,3]]}
        for mode in ("union","fractional"):
            a=solve(task,mode)
            self.assertEqual(a["score"],[8,-3]);self.assertEqual(a["upper"],a["score"])
            self.assertEqual(a["reason"],"exact")
        a=solve(task,"fractional",0,2)
        self.assertLessEqual(a["score"][0],8)
        self.assertGreaterEqual(a["upper"][0],8)
        if a["reason"]=="coverage_gap":self.assertLessEqual(a["upper"][0]-a["score"][0],2)
