import copy
import unittest
from tools import x681_eqasc_crowd as m
from tests.test_x680_eqasc_numeric import NumericLabels

class Crowd(unittest.TestCase):
    def setUp(self):
        fixture=NumericLabels()
        fixture.setUp()
        self.c=fixture.c
        self.r=m.n.adapt(fixture.row)
        self.chain=self.r["question"]["choices"][2]["chains"][0]
        self.chain[2]["turk_label"]["label"]="yes"
    def test_positive_reverse(self):
        r=m.matched(self.r,self.c,"C",1)
        self.assertEqual(r[0]["fact_order"],"reverse")
        self.assertEqual(m.group(r),"support")
    def test_reject_not_gold_override(self):
        self.chain[2]["turk_label"]["label"]="no"
        r=m.matched(self.r,self.c,"C",1)
        self.assertEqual(m.group(r),"reject")
        self.assertEqual(r[0]["author_gold_default"],"support")
    def test_unknown(self):
        for v in ("YES",True,1,[],{}):
            with self.assertRaises(ValueError):m.label({"label":v})
    def test_missing_schema(self):
        for v in (None,{},[], "yes"):
            with self.assertRaises(ValueError):m.label(v)
    def test_identity(self):
        with self.assertRaises(ValueError):m.matched(self.r,self.c,"D",1)
    def test_count(self):
        with self.assertRaises(ValueError):m.matched(self.r,self.c,"C",2)
    def test_fact_change(self):
        self.chain[0]["text"]="other"
        with self.assertRaises(ValueError):m.matched(self.r,self.c,"C",1)
    def test_duplicate_disagreement(self):
        second=copy.deepcopy(self.chain)
        second[2]["turk_label"]["label"]="no"
        self.r["question"]["choices"][2]["chains"].append(second)
        self.assertEqual(m.group(m.matched(self.r,self.c,"C",2)),"hold")
    def test_null_and_other(self):
        self.assertEqual(m.label({"label":None}),(None,"missing"))
        for v in m.KNOWN-{"yes","no"}:self.assertEqual(m.label({"label":v}),(v,"hold"))
