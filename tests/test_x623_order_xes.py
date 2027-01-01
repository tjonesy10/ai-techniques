import unittest
from collections import Counter
from datetime import datetime
from tools.x623_order_xes import compare,xes_projection,audit

def fixture(extra=""):
    return (f'<log><trace><string key="concept:name" value="1"/>'
        '<event><string key="concept:name" value="pay"/>'
        '<date key="time:timestamp" value="2026-04-30T16:00:00+02:00"/>'
        f'{extra}</event></trace></log>').encode()

class OrderXesTest(unittest.TestCase):
    def test_clock(self):
        w,u,s=xes_projection(fixture())
        self.assertEqual(w[("1","pay",datetime(2026,4,30,16))],1)
        self.assertEqual(u[("1","pay",datetime(2026,4,30,14))],1)
        self.assertEqual(s["offsets"],{"120":1})
    def test_duplicate(self):
        with self.assertRaises(ValueError):
            xes_projection(fixture('<date key="time:timestamp" value="x"/>'))
    def test_dtd(self):
        with self.assertRaises(ValueError):
            xes_projection(b'<!DOCTYPE log>'+fixture())
    def test_multiset(self):
        self.assertEqual(compare(Counter(a=2),Counter(a=1))["csv_only"],1)
        self.assertFalse(compare(Counter(a=2),Counter(a=1))["exact"])
    def test_hold_even_match(self):
        c=b'case,activity,start time,end time\n1,pay,4/30/2026 15:00,4/30/2026 16:00\n'
        a=audit(c,fixture())
        self.assertTrue(a["comparisons"]["end_wall"]["exact"])
        self.assertEqual(a["admission"],"HOLD")
