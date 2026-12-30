import unittest
from runtime import calculation_dag as d

class DagTest(unittest.TestCase):
    def test_fraction_division(self):
        c={"a":[3,2,"currency"],"b":[2,1,"currency"]}
        p=[["divide",["cell","a"],["cell","b"]],["multiply",["ref",0],["const",100]]]
        self.assertEqual(d.run(p,c),[[3,4,"scalar"],[75,1,"scalar"]])
        r=d.receipt(p,c,1)
        self.assertTrue(d.accept(p,c,1,r))
        self.assertFalse(d.accept(p,c,2,r))
        self.assertFalse(d.accept(p,c,1,dict(r,revision=True)))
        self.assertFalse(d.accept(p,c,1,dict(r,revision=1.0)))
    def test_boundary(self):
        for p,c in [
            ([["divide",["cell","a"],["cell","b"]]],{"a":[1,1,"untyped"],"b":[0,1,"untyped"]}),
            ([["add",["cell","a"],["const",1]]],{"a":[1,1,"currency"]}),
            ([["add",["ref",0],["const",1]]],{}),
            ([["multiply",["cell","a"],["cell","a"]]],{"a":[1,1,"currency"]}),
            ([["multiply",["cell","a"],["const",2]],["multiply",["cell","a"],["const",2]]],{"a":[1,1,"untyped"]})]:
            with self.assertRaises(d.Hold):d.run(p,c)
    def test_surface(self):
        self.assertEqual(d.surface("($ 1,234.50)"),(d.Fraction(-2469,2),"currency"))
        with self.assertRaises(d.Hold):d.surface("10%")
