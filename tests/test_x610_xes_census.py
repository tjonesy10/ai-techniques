import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from x610_xes_census import parse, Rejected


def event(stamp):
    return f'<event><string key="concept:name" value="DEMO_ACTIVITY"/><date key="time:timestamp" value="{stamp}"/></event>'


class CensusTest(unittest.TestCase):
    def parse(self, text):
        return parse(io.BytesIO(text.encode()), 100000)[0]

    def test_metadata_only(self):
        a = event("2020-01-01T01:00:00+00:00")
        b = event("2020-01-01T02:00:00+01:00")
        c = event("2019-01-01T01:00:00Z")
        summary = self.parse('<log xmlns="http://www.xes-standard.org/"><trace><string key="concept:name" value="SECRET_ID"/><string key="Purchasing Document" value="SECRET_PO"/>' + a+b+c+'</trace></log>')
        self.assertEqual(summary["counts"]["event"], 3)
        self.assertEqual(summary["activity_distinct"], 1)
        self.assertEqual(summary["document_distinct"], 1)
        self.assertEqual(summary["counts"]["repeated_timestamp_events"], 1)
        self.assertEqual(summary["counts"]["adjacent_time_decreases"], 1)
        self.assertNotIn("SECRET", str(summary))
        self.assertNotIn("DEMO_ACTIVITY", str(summary))

    def test_reject_bad_structure_and_entity(self):
        for text in ('<!DOCTYPE log [<!ENTITY x "secret">]><log/>',
                     '<log><event/></log>', '<log><trace><string key="x" value="a"/><string key="x" value="b"/></trace></log>',
                     '<log xmlns="urn:other"/>', '<?test data?><log/>'):
            with self.subTest(text=text), self.assertRaises(Rejected):
                self.parse(text)

    def test_bad_timestamp_and_missing_document(self):
        s = self.parse('<log><trace>'+event("2020-01-01T01:00:00")+'</trace></log>')
        self.assertEqual(s["counts"].get("event_timestamp_valid", 0), 0)
        self.assertEqual(s["document_distinct"], 0)
        self.assertEqual(s["trace_distinct"], 0)

    def test_cap(self):
        with self.assertRaises(Rejected):
            parse(io.BytesIO(b"<log/>"), 4)
