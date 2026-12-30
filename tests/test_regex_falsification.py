import unittest
from tools.x532_regex_falsification import controls,balanced,challenge,replay,challenge_words
from tools.x530_regex_clarification import prepare

class TestFalsification(unittest.TestCase):
    def test_controls(self):
        self.assertTrue(all(controls()))
    def test_candidate_only(self):
        family,probes,*_=prepare([(0,0,'a*'),(1,0,'b*')])
        oracle=lambda w: all(c=='a' for c in w)
        initial=balanced(family,probes,oracle)
        for mode in ('pair','uniform','boundary'):
            ids,h=challenge(family,probes,initial,oracle,mode)
            self.assertEqual(ids,replay(family,h))
            self.assertEqual(ids,(0,))
            self.assertEqual(h[:len(initial[1])],initial[1])
            self.assertLessEqual(len(h),6)
    def test_deterministic(self):
        family,probes,*_=prepare([(0,0,'a{2}')])
        for mode in ('uniform','boundary'):
            self.assertEqual(challenge_words(family[0],probes,mode),challenge_words(family[0],probes,mode))
