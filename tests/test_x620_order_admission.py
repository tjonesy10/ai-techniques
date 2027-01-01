import unittest
from tools.x620_order_admission import bind,census

class Admission(unittest.TestCase):
    def test_aliases(self):
        self.assertEqual(bind(["case","activity","start time","end time"]),dict(case=0,activity=1,start=2,end=3))
        with self.assertRaises(ValueError): bind(["case","caseid","activity","start","end"])
    def test_overlap_ties(self):
        a=census(b"case,activity,start,end,address\nA,place order,2026-01-01 00:00,2026-01-01 00:02,secret\nA,pay,2026-01-01 00:01,2026-01-01 00:02,secret\n")
        self.assertEqual((a["completion_tie_rows"],a["overlapping_starts"]),(2,1))
        self.assertNotIn("secret",repr(a))
    def test_bad_row(self):
        with self.assertRaises(ValueError): census(b"case,activity,start,end\nA,pay,2026-01-01 00:03\n")
    def test_reversed(self):
        with self.assertRaises(ValueError): census(b"case,activity,start,end\nA,pay,2026-01-01 00:03,2026-01-01 00:02\n")
