import copy
import unittest
from tools.x672_qasc_cohorts import components, make, prompt, literal,verify

def row(i,q,f1,f2):
    return dict(id=i,question=q,fact1=f1,fact2=f2,choices={"label":list("ABCDEFGH"),
        "text":["able","bake","cane","dune","east","fate","gate","haze"]})

class TestCohorts(unittest.TestCase):
    def test_transitive(self):
        keys={"a":{"x","y"},"b":{"y","z"},"c":{"z","k"},"d":{"m"}}
        self.assertEqual(components(keys),[("a","b","c"),("d",)])
    def test_swapped_fields(self):
        rows={"a":row("a","q1","f1","f2"),"b":row("b","q2","f3","f1"),"c":row("c","q3","f4","f5")}
        m=make(rows,1,1)
        self.assertEqual(len(m["selected"]),2)
        self.assertEqual(m["group_sizes"],{1:1,2:1})
        self.assertEqual(m,make(dict(reversed(list(rows.items()))),1,1))
    def test_reverse_order(self):
        r=row("a","q","f1","f2");_,a=prompt(r,"both",False);_,b=prompt(r,"both",True)
        self.assertEqual(a,b[::-1])
        old=prompt(r,"none",False);r["fact1"]="changed"
        self.assertEqual(old,prompt(r,"none",False))
    def test_literal_boundary(self):
        r=row("a","q","unbreakable","bake is here")
        self.assertEqual(literal(r),1)
        r["fact1"]="able"
        self.assertIsNone(literal(r))
    def test_mutation(self):
        rows={"a":row("a","q1","f1","f2"),"b":row("b","q2","f3","f4")}
        m=make(rows,1,1);self.assertTrue(verify(m,rows,1,1))
        bad=copy.deepcopy(m);bad["selected"][0]["views"][0]["prompt_sha256"]="0"*64
        with self.assertRaises(ValueError):verify(bad,rows,1,1)
    def test_insufficient(self):
        with self.assertRaises(ValueError):make({"a":row("a","q","f1","f2")},1,1)
