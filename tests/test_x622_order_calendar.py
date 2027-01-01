import unittest
from tools.x622_order_calendar import interpret,audit

HEADER=b"case,activity,start time,end time,address\n"
class Calendar(unittest.TestCase):
    def test_grammar(self):
        for v, expected in [("1/2/2026 1:00","both_different"),("2.2.2026T01:00:34.1","both_coincident"),
                            ("29/2/2024 1:00","day_only"),("2-29-2024 1:00","month_only"),
                            ("29/2/2025 1:00","neither_calendar"),("1/2-2026 1:00","unsupported_syntax"),
                            ("1/2/26 1:00","unsupported_syntax"),("1/2/2026 1:00Z","unsupported_syntax"),
                            ("1/2/2026 25:00","neither_calendar")]:
            self.assertEqual(interpret(v)[0],expected)
    def test_unique_and_private(self):
        a=audit(HEADER+b"private,pay,13/2/2026 1:00,13/2/2026 2:00,secret\n")
        self.assertEqual(a["candidate"],"day_first")
        self.assertEqual(a["admission"],"HOLD")
        self.assertTrue(a["counts_consistent"])
        self.assertNotIn("secret",repr(a))
        self.assertNotIn("private",repr(a))
    def test_ambiguous_and_mixed(self):
        a=audit(HEADER+b"A,pay,1/2/2026 1:00,1/2/2026 2:00,z\n")
        self.assertIsNone(a["candidate"])
        a=audit(HEADER+b"A,pay,13/2/2026 1:00,2/13/2026 2:00,z\n")
        self.assertIsNone(a["candidate"])
    def test_reverse(self):
        a=audit(HEADER+b"A,pay,13/2/2026 2:00,13/2/2026 1:00,z\n")
        self.assertEqual(a["conventions"]["day_first"]["reversed"],1)
        self.assertIsNone(a["candidate"])
    def test_bad_shape(self):
        self.assertFalse(audit(HEADER+b"A,pay\n")["complete"])
