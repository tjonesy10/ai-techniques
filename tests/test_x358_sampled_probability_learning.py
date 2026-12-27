import unittest
from tools.x358_sampled_probability_learning import *
class SampledDecision(unittest.TestCase):
    def test_features(self):
        self.assertEqual(len(features(ACTIVE["full"],True)),351)
        self.assertEqual(len(features(ACTIVE["hidden"],False)),21)
    def test_scalar(self):
        self.assertEqual(scalar_logistic([0]*9,{"bias":0.,"coef":[0.]*27},ACTIVE["full"],False),.5)
    def test_marginal(self):
        import numpy as np
        c=fit_counts(np.zeros((2,9),dtype=int),np.asarray([0,1]))
        self.assertAlmostEqual(scalar_marginal([0,None,0,None,0,0,0,0,0],c,{"bias":0.,"coef":[0.]*27},False),.5)
    def test_counts(self):
        import numpy as np
        x=np.asarray([[0,2,0,1,2,0,2,0,0],[0,1,0,2,2,0,2,0,0]])
        c=fit_counts(x,np.asarray([0,1]));self.assertEqual(c["nov"][0],[1,2,2]);self.assertEqual(c["val"][2][2][0],[1,2,2]);self.assertEqual(c["label"],[2,2])
