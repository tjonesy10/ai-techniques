import unittest
from fractions import Fraction
from tools.x544_qualified_observations import qualified_bank


class QualifiedObservations(unittest.TestCase):
    def test_conservative_parenthesis_boundary(self):
        doc = {"table": [["label", "amount"], ["item", "25"]],
               "pre_text": ["Article 50(2) and (123) paid 25."], "post_text": []}
        bank, union = qualified_bank(doc)
        self.assertGreater(union, len(bank))
        self.assertEqual(sorted(bank.values()), [Fraction(-123), Fraction(25), Fraction(25)])
        self.assertNotIn(("pre_text", 0, 11, 12), bank)
