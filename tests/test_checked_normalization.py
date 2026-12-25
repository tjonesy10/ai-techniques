import unittest
from src.checked_normalization import normalize,verify_normalization
from src.logic_grounding import compile_rule_context
from src.external_logic import classification,solve

class CheckedNormalizationTest(unittest.TestCase):
    def test_postfix(self):
        s="Bob isn't cold. Bob is red, if Bob is not cold $query$ Bob is red."
        target,receipt=normalize(s)
        self.assertTrue(verify_normalization(s,target,receipt))
        n,c,q=compile_rule_context(target)
        self.assertEqual(classification(tuple(solve(n,c+((v,),))[0] for v in (-q,q))),"true")
        self.assertFalse(verify_normalization(s,target+" Bob is blue.",receipt))

    def test_guard(self):
        for s in ("Some people are blue $query$ Bob is blue.","Bob is red $query$ Probably, Bob is red."):
            with self.assertRaises(ValueError):normalize(s)
