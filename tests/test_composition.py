import unittest
from src.composition import Scorer,search
class CompositionTests(unittest.TestCase):
    def test_budget_and_overlap(self):
        task={"components":[{"cost":2,"covers":[0]},{"cost":2,"covers":[0,1]},{"cost":5,"covers":[1]}],"weights":[3,5],"budget":4,"conflicts":[[0,2]],"seed":100}
        s=Scorer(task,2)
        self.assertEqual(s.score(3),(8,-4))
        self.assertIsNone(s.score(5))
        with self.assertRaises(RuntimeError):s.score(0)
        self.assertEqual(search(task,"greedy",20)["score"],[8,-2])
