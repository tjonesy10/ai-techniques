import unittest
import numpy as np
from runtime.certified_loop_attention import certificate, exact, execute

class LoopAttentionTests(unittest.TestCase):
    def test_zero_drift_and_guard(self):
        rng = np.random.default_rng(1)
        k = rng.normal(size=(64, 4))
        v = np.eye(4)[np.arange(64) % 4]
        q = rng.normal(size=4)
        rows = execute(k, v, [q, q], "guarded")
        np.testing.assert_allclose(rows[1]["out"], exact(k,v,q), atol=1e-9)
        self.assertEqual(rows[1]["bound"], 0.)

    def test_certificate_nonzero_and_capped(self):
        self.assertEqual(certificate(np.array([1.]),0.,32),0.)
        self.assertGreater(certificate(np.array([1.]),.1,32),0.)
        self.assertLessEqual(certificate(np.array([20.]),100.,32),1.)
