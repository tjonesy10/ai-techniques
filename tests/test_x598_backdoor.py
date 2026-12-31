import unittest
from tools.x598_backdoor import solve
from tools.x598_oracle import verify
from tools.x598_fixtures import EXAMPLES,exhaustive,prior_cases
class Backdoor(unittest.TestCase):
    def test_cases(self):
        for name,(c,expected) in EXAMPLES.items():
            with self.subTest(name=name):
                r=solve(c)
                self.assertEqual(r["all_sets"],expected)
                self.assertTrue(verify(c,r))
                self.assertEqual(r["operational"],"HOLD")
    def test_exhaustive_membership(self):
        self.assertEqual(sum(1 for _ in exhaustive()),32768)
    def test_development(self):
        for sid,c,ref,operational,has_query in prior_cases():
            r=solve(c)
            self.assertTrue(verify(c,r))
            self.assertEqual(r["skeleton"],sorted([sorted(e) for e in ref["edges"]]))
            if has_query:
                self.assertEqual(r["all_sets"],sorted((sorted(s) for s in ref["valid_sets"]),key=lambda x:(len(x),x)))
    def test_unknown(self):
        c,_=EXAMPLES["latent_confounder"]
        self.assertEqual(solve(c)["status"],"NO_VALID_BACKDOOR")
        bad={**c,"edges":c["edges"]+[["Y","X"]]}
        with self.assertRaises(ValueError): solve(bad)
        self.assertFalse(verify(bad,solve(c)))
