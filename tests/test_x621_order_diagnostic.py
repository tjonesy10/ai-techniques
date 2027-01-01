import unittest
from tools.x621_order_diagnostic import time_class,diagnose

HEADER=b"case,activity,start time,end time,address\n"
class Diagnostic(unittest.TestCase):
    def test_shapes(self):
        for val,expected in [("2026-01-01 01:00","valid_naive"),(" 2026-01-01 01:00","stripped_iso_accepted"),("2026-13-01 01:00","iso_like_rejected"),("1/2/2026 1:00","day_or_month_first_time"),("2026/1/2 1:00","year_first_time"),("43523.1","numeric")]:
            self.assertEqual(time_class(val)[0],expected)
    def test_bad_row(self):
        d=diagnose(HEADER+b"A,Pay,1/2/2026 1:00,1/2/2026 2:00,private\nB,pay\n")
        self.assertEqual(d["errors"],{"unknown_activity":1,"start_timestamp":1,"end_timestamp":1,"row_width":1})
        self.assertEqual(d["unknown_activity_normalized_match"],1)
        self.assertEqual(d["rejected_rows"],2)
        self.assertNotIn("private",repr(d))
    def test_awareness(self):
        d=diagnose(HEADER+b"private,pay,2026-01-01 02:00,2026-01-01 01:00,secret\nprivate,pay,2026-01-01 02:00Z,2026-01-01 03:00,secret\n")
        self.assertEqual(d["errors"],{"reversed_interval":1,"mixed_row_awareness":1,"mixed_global_awareness":1})
        self.assertEqual(d["first_rejection"],{"row_ordinal":1,"category":"reversed_interval"})
    def test_malformed(self):
        self.assertFalse(diagnose(HEADER+b'"unclosed')["complete"])
        self.assertFalse(diagnose(b"\xff")["complete"])
