import unittest
from fractions import Fraction as F
from tools.x581_causal import SCM, classify, rounded_interval, term
from tools.audit_x581 import distribution, probability

class TestCausalQualification(unittest.TestCase):
    def test_observational_not_interventional(self):
        model={"structure":"H->X,H->Y,X->Y","params":{
            "p(H)":F(1,2),"p(X | H)":[F(1,10),F(9,10)],
            "p(Y | H, X)":[[F(3,10),F(1,10)],[F(9,10),F(7,10)]]}}
        s=SCM(model)
        self.assertEqual(s.ate(),F(-1,5))
        self.assertGreater(s.p("Y",{"X":1})-s.p("Y",{"X":0}),0)
        self.assertEqual(term(s,"P(X=1)"),[F(1,2)])
        for x in (0,1):
            self.assertAlmostEqual(probability(distribution(model,{"X":x}),{"Y":1}),float(s.p("Y",do={"X":x})))
    def test_conservative_bounds(self):
        lo,hi=rounded_interval([1,34,1],lambda p,a,b:b*(1-p)-a*p)
        self.assertLess(lo,0);self.assertGreater(hi,0)
        self.assertEqual(classify(F(7,100),1,lo,hi),"hold")
        lo,hi=rounded_interval([64,65],lambda a,b:b-a)
        self.assertEqual(lo,0)
        self.assertEqual(classify(F(1,100),1,lo,hi),"hold")
        with self.assertRaises(ValueError):classify(F(-1,2),1,F(1,3),F(2,3))
    def test_collider_and_invalid_cpt(self):
        model={"structure":"X->C,Y->C","params":{"p(X)":F(1,2),"p(Y)":F(1,2),"p(C | X, Y)":[[F(1,10),F(1,2)],[F(1,2),F(9,10)]]}}
        s=SCM(model)
        self.assertFalse(s.reach("X","Y"))
        self.assertEqual(s.ate(),0)
        self.assertEqual(classify(F(0),0,F(0),F(0)),"yes")
        model["params"]["p(X)"]=F(11,10)
        with self.assertRaisesRegex(ValueError,"probability"):SCM(model)
        with self.assertRaises(ValueError):distribution(model)
