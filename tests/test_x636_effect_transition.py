import unittest
from tools.x636_effect_transition import decide, explore
class EffectTransitionTests(unittest.TestCase):
    def test_absence_is_not_abort(self):
        self.assertEqual(decide("pending",1,True,True,True,"missing",True,True),"hold")
    def test_historical_read_is_not_write(self):
        self.assertEqual(decide("pending",1,True,True,False,"committed",True,True),"release")
        self.assertEqual(decide("pending",1,True,True,False,"aborted",True,True),"hold")
    def test_revision_and_evidence(self):
        for rev,bound,auth in ((False,True,True),(True,False,True),(True,True,False)):
            self.assertEqual(decide("pending",1,rev,True,True,"committed",bound,auth),"hold")
    def test_reference_and_mutants(self):
        self.assertFalse(explore()["violations"])
        self.assertIn("unsafe_retry",explore("absence")["violations"])
        self.assertIn("late_commit",explore("no_fence")["violations"])
        self.assertIn("invalid_release",explore("no_read")["violations"])
        self.assertIn("invalid_release",explore("no_auth")["violations"])
