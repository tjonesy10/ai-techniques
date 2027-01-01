import unittest
from tools.x625_order_chronology import audit, aware
from tools.x620_order_admission import ACTIVITIES
A = sorted(ACTIVITIES)[0]
def event(s,e):
    return f'<event><string key="concept:name" value="{A}"/><string key="lifecycle:transition" value="complete"/><date key="start time" value="2026-01-01T00:{s}:00Z"/><date key="time:timestamp" value="2026-01-01T00:{e}:00Z"/></event>'
def log(*events):
    return ('<log><trace><string key="concept:name" value="x"/>'+''.join(events)+'</trace></log>').encode()
class TestChronology(unittest.TestCase):
    def test_ties_and_duplicates(self):
        r=audit(log(event("01","04"),event("01","04")))
        self.assertEqual((r["tie_excess"],r["duplicate_intervals"],r["eligible_events"]),(1,1,0))
    def test_order_overlap_touch(self):
        r=audit(log(event("03","05"),event("01","04"),event("05","06"),event("04","04")))
        self.assertEqual((r["file_order_decreases"],r["overlap_pairs"],r["zero_duration"]),(2,1,1))
    def test_tie_free(self):
        r=audit(log(event("01","02"),event("02","03")))
        self.assertEqual((r["eligible_cases"],r["eligible_events"],r["overlap_pairs"]),(1,2,0))
    def test_bad_dates(self):
        for pair in [("date","2026-01-01T00:00:00"),("date","2026-02-30T00:00:00Z"),("string","2026-01-01T00:00:00Z")]:
            with self.assertRaises(ValueError): aware(pair)
    def test_reversed_empty(self):
        for raw in (log(event("05","01")),log(),log(event("01","02").replace('key="start time"','key="time:timestamp"'))):
            with self.assertRaises(ValueError): audit(raw)
    def test_unsafe(self):
        for raw in (b'<!DOCTYPE log><log/>',b'<log><event/></log>'):
            with self.assertRaises(ValueError): audit(raw)
