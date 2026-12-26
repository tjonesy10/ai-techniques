import unittest
from tools.active_world_model_repair import choose_probe, prior_distance

class ActiveRepairTests(unittest.TestCase):
    def test_disagreement(self):
        self.assertEqual(choose_probe("balance",[0,1,2],[],[1,2],[1],[0,1,2]),1)
        self.assertEqual(choose_probe("balance",[0,1,2],[1],[1,2],[1],[0,1,2]),2)
    def test_uniform_and_prior(self):
        self.assertEqual(choose_probe("uniform",[0,1,2],[2],[1,2],[1],[2,0,1]),0)
        self.assertEqual(prior_distance(3,[1,2]),1)
