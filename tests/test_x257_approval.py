import unittest
from tools.x257_approval import eligible, pending, observation
from tools.x257_approval_audit import VARIANTS


class ScopedApprovalTests(unittest.TestCase):
    def test_role_and_scope(self):
        s = pending("calendar")
        for v in VARIANTS:
            self.assertEqual(eligible(s, observation(s, v), "strict", "ASK_APPROVAL", False),
                             "ELIGIBLE" if v == "exact" else "ASK_APPROVAL")

    def test_unrelated_approval_does_not_overrule(self):
        s = pending("calendar")
        r = observation(s, "exact")
        self.assertEqual(eligible(s, r, "strict", "REQUEST_FACT", False), "REQUEST_FACT")
        self.assertEqual(eligible(s, r, "strict", "ELIGIBLE", True), "BLOCKED")
        self.assertEqual(eligible(s, observation(s, "expired"), "strict", "ELIGIBLE", False), "ELIGIBLE")

    def test_type_confusion(self):
        s = pending("calendar")
        r = observation(s, "exact")
        r["policy"] = 4.0
        self.assertEqual(eligible(s, r, "strict", "ASK_APPROVAL", False), "ASK_APPROVAL")
