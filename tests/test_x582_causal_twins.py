import unittest
from fractions import Fraction
from tools.x582_causal_twins import generate, observed, contrast
from tools.audit_x582_causal_twins import audit, mutants


class CausalTwinsTest(unittest.TestCase):
    def test_independent_fixture(self):
        result = audit(generate())
        self.assertEqual(result["rows"], 288)
        self.assertEqual(result["labels"]["HOLD"], 96)
        self.assertEqual(result["obs_twin_pairs"], 72)

    def test_mutations(self):
        self.assertEqual(len(mutants(generate())), 6)

    def test_coupled_counterfactual_is_not_new_draw(self):
        p, q = Fraction(1, 4), Fraction(7, 8)
        self.assertEqual(observed(p, q, "direct"), observed(p, q, "confounded"))
        self.assertEqual(contrast(p, q, "direct", "counterfactual", 0), 1)
        self.assertEqual(contrast(p, q, "confounded", "counterfactual", 0), 0)
        self.assertEqual(contrast(p, q, "direct", "intervention", 0), Fraction(-3, 4))


if __name__ == "__main__":
    unittest.main()
