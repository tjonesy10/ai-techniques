import unittest
from datetime import datetime, timezone, timedelta
from tools.x627_order_prefixes import examples, read_selected, summarize, Observation
from tools.x626_order_cohorts import parse
from tests.test_x625_order_chronology import log, event
T=datetime(2027,1,1,tzinfo=timezone.utc)
def seq(*labels):
    return [(a,T+timedelta(seconds=i*i)) for i,a in enumerate(labels)]
class TestPrefixes(unittest.TestCase):
    def test_asof(self):
        events=seq("place order","pay","confirm payment")
        self.assertEqual(list(examples(events)),[
            (Observation(("place order",),0,0),"pay"),
            (Observation(("place order","pay"),1000000,1000000),"confirm payment")])
        changed=events[:2]+[("cancel order",T+timedelta(days=3))]
        self.assertEqual([o for o,_ in examples(events)],[o for o,_ in examples(changed)])
        self.assertEqual(list(examples(events[:2])),list(examples(events))[:1])
    def test_reject(self):
        with self.assertRaises(ValueError):
            list(examples([("pay",T),("confirm payment",T)]))
        with self.assertRaises(ValueError):
            list(examples(seq("unrecognized")))
    def test_exclusion(self):
        raw=log(event("01","02"),event("02","03"))
        cases=parse(raw)
        self.assertEqual(list(read_selected(raw,cases,{})),[])
        bad=raw.replace(b"cancel order",b"invalid label")
        self.assertEqual(list(read_selected(bad,cases,{})),[])
        k=next(iter(cases))
        selected=list(read_selected(raw,cases,{k:"fit"}))
        self.assertEqual(len(selected),1)
        self.assertEqual(selected[0][0],k)
    def test_aggregate(self):
        r=[(b"a"*32,"fit",seq("place order","pay","confirm payment")),
           (b"b"*32,"repair",seq("place order","cancel order"))]
        c,ok=summarize(r)
        self.assertTrue(ok)
        self.assertEqual(c["fit"]["labels"],2)
        self.assertEqual(c["repair"]["labels"],1)
        self.assertEqual(c["fit"]["suffix2"],1)
        self.assertEqual((c,ok),summarize(r))
        with self.assertRaises(ValueError): summarize(r+[r[0]])
        with self.assertRaises(ValueError): summarize([(b"c","assessment",r[0][2])])
