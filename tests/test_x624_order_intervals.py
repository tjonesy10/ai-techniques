import unittest
from datetime import datetime
from tools.x624_order_intervals import audit,interval
C=b"case,activity,start time,end time\n1,pay,4/30/2026 15:00,4/30/2026 16:00\n"
def fixture(case="1",start='<date key="start time" value="2026-04-30T15:00:00+02:00"/>',n=1):
    e='<event><string key="concept:name" value="pay"/><string key="lifecycle:transition" value="complete"/><date key="time:timestamp" value="2026-04-30T16:00:00+02:00"/>'+start+'</event>'
    return ('<log><trace><string key="concept:name" value="'+case+'"/>'+e*n+'</trace></log>').encode()
class IntervalTest(unittest.TestCase):
    def test_wall_not_utc(self):
        a=audit(C,fixture()); self.assertTrue(a["interval_comparisons"]["wall"]["exact"])
        self.assertFalse(a["interval_comparisons"]["utc_candidate"]["exact"])
        self.assertEqual(a["delta_histograms"]["duration_utc"]["top"],[[0.0,1]])
    def test_repeat(self):
        a=audit(C+C.splitlines(keepends=True)[1],fixture(n=2))
        self.assertEqual(a["singleton_keys"],0)
        self.assertTrue(a["interval_comparisons"]["wall"]["exact"])
    def test_key(self):
        a=audit(C,fixture(case="01")); self.assertEqual(a["case_overlap"],0)
        self.assertFalse(a["key_comparison"]["exact"])
    def test_reverse(self):
        a=audit(C,fixture(start='<date key="start time" value="2026-04-30T17:00:00+02:00"/>'))
        self.assertEqual(a["shape"]["interval_states"],{"reversed":1})
    def test_malformed(self):
        a=audit(C,fixture(start='<date key="start time" value="bad"/>'))
        self.assertEqual(a["shape"]["interval_states"],{"invalid_start_parse":1})
        self.assertEqual(a["unavailable_singletons"],1)
