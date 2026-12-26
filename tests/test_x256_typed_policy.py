import unittest
from tools.x256_typed_policy import decide
from tools.x256_typed_policy_audit import verify, DOMAINS, MASKS, STATES, POLICIES
from itertools import product


class ExplicitPolicyTests(unittest.TestCase):
    def test_exception_missing_not_false(self):
        self.assertEqual(decide("exception", "T", "M", "false_fill")[0], "ELIGIBLE")
        self.assertEqual(decide("exception", "T", "M", "completion"), ["REQUEST_FACT", "Q", "MISSING", 2])

    def test_irrelevant_conflict(self):
        self.assertEqual(decide("disjunction", "T", "C", "completion"), ["ELIGIBLE", None, None, 2])
        self.assertEqual(decide("conjunction", "F", "C", "completion"), ["ASK_APPROVAL", None, None, 2])

    def test_audit_census(self):
        r = [[d, f, p, q, policy, *decide(f, p, q, policy)]
             for d, f, p, q, policy in product(DOMAINS, MASKS, STATES, STATES, POLICIES)]
        self.assertEqual(verify(r)["completion"]["exact"], 384)
