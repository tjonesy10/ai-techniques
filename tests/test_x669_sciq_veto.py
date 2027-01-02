import unittest
from tools import x669_sciq_veto as x

class Guard(unittest.TestCase):
    def check(self,q,s,opts,expected):
        a=x.choices(q,s,opts)
        self.assertEqual(a,x.audit_choices(q,s,opts))
        self.assertEqual(a["combined"],expected)
        return a
    def test_plural_competitor(self):
        a=self.check("Why cycle?","Alternation of generations and reproduction.",["reproduction","alternation of generation","growth","sleep"],None)
        self.assertEqual(a["literal"],0)
        self.assertIsNone(a["expanded_veto"])
    def test_number_competitor(self):
        a=self.check("How many?","Two parts then 3 pieces.",["two","three","seven","ten"],None)
        self.assertEqual(a["literal"],0)
    def test_digit_competitor(self):
        self.check("How many chambers?","Four chambers, 1 valve.",["1","4","7","8"],None)
    def test_echo(self):
        a=self.check("An organism harms a host; which term?","The host is harmed.",["host","parasite","plant","predator"],None)
        self.assertEqual(a["literal"],0)
        self.assertEqual(a["expanded_veto"],0)
        self.assertIsNone(a["echo_veto"])
    def test_valid(self):
        self.check("What produces energy?","The sun produces energy.",["sun","water","rock","salt"],0)
    def test_no_promotion(self):
        a=self.check("Count?","Four chambers.",["4","7","8","9"],None)
        self.assertIsNone(a["literal"])
    def test_multiple_literals(self):
        self.check("Which?","Water and salt.",["water","salt","sun","rock"],None)
    def test_normalization(self):
        self.assertEqual(x.expanded("DOGS, thirty, class, radius, basis"),"dog 30 class radius basis")
if __name__=="__main__":unittest.main()
