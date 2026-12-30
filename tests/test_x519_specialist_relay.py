import unittest

import numpy as np

from tools.x519_specialist_relay import PAIRS, apply, fit, oracle, transition


class TestSpecialistRelay(unittest.TestCase):
    def test_oracle_and_distinct_swap(self):
        for s in range(64):
            for op in range(4):
                self.assertEqual(transition(op, s), oracle(op, s))
            self.assertEqual(len({oracle(b, oracle(a, s)) for a, b in PAIRS}), 4)

    def test_affine_fit_on_analytic_control(self):
        x = np.array([[0., 0.], [1., 0.], [0., 1.]])
        y = x @ np.array([[2., 3.], [-1., 1.]]) + 1
        np.testing.assert_allclose(apply(x, fit(x, y)), y, atol=1e-12)


if __name__ == "__main__":
    unittest.main()
