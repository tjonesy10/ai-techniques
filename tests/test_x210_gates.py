import unittest
try:
    from tools.x210_audit import invariant
except ImportError:
    invariant=None

@unittest.skipIf(invariant is None,'optional inference dependencies unavailable')
class GateTests(unittest.TestCase):
    def test_invariance_rejects_small_decision_flip_and_large_drift(self):
        self.assertTrue(invariant(dict(max_abs_logit=1e-4,decision_flips=0)))
        self.assertFalse(invariant(dict(max_abs_logit=0,decision_flips=1)))
        self.assertFalse(invariant(dict(max_abs_logit=1.1e-4,decision_flips=0)))
