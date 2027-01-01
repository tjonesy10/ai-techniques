import unittest
from datetime import datetime, timezone, timedelta
from tools.x626_order_cohorts import Case, cuts, classify, reference, partition, parse
from tests.test_x625_order_chronology import log, event
T=datetime(2026,1,1,tzinfo=timezone.utc)
def c(lo,hi,tied=False):
    return Case(T+timedelta(seconds=lo),T+timedelta(seconds=hi),2,tied)
class TestCohorts(unittest.TestCase):
    def test_bounds(self):
        for g,n in [(c(0,9),"fit"),(c(10,19),"repair"),(c(20,30),"assessment"),(c(0,10),"crossing_hold"),(c(10,20),"crossing_hold"),(c(0,30),"crossing_hold"),(c(0,30,True),"tie_hold")]:
            a,b=c(10,20).lo,c(10,20).hi
            self.assertEqual(classify(g,a,b),n)
            self.assertEqual(reference(g,a,b),n)
    def test_partition(self):
        d={i.to_bytes(32,"big"):c(i,i) for i in range(10)}
        p=partition(d)
        self.assertEqual([p["cohorts"][n]["cases"] for n in ("fit","repair","assessment")],[6,2,2])
        self.assertTrue(p["conserved"] and p["strictly_separated"] and p["classification_agreement"])
        self.assertEqual(p,partition(dict(reversed(list(d.items())))))
    def test_degenerate(self):
        with self.assertRaises(ValueError): cuts({b"a":c(0,0)})
        with self.assertRaises(ValueError): cuts({b"a":c(0,0,True)})
    def test_parse(self):
        raw=log(event("01","02"),event("02","03"))
        self.assertEqual(next(iter(parse(raw).values())).count,2)
        self.assertTrue(next(iter(parse(log(event("01","02"),event("01","02"))).values())).tied)
        with self.assertRaises(ValueError): parse(raw.replace(b"</log>",raw[5:]))
