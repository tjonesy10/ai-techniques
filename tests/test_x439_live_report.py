import json
from pathlib import Path
import unittest
from benchmarks.persistent_worker.week_fixture import week
from tools.x439_live_report_audit import Oracle,report_key,report_hash

class LiveReportTests(unittest.TestCase):
    def test_oracle_current_requirements(self):
        oracle=Oracle()
        outputs=[oracle.day(events) for events in week(9337)]
        self.assertEqual(sum(len(x) for x in outputs),21)
        self.assertEqual(next(x for x in outputs[2] if x["task"]=="volume")["reason"],"conflict")
        self.assertEqual(next(x for x in outputs[5] if x["task"]=="orders")["reason"],"missing_scope")
        current=[x for x in outputs[0] if x["decision"]=="publish"]
        self.assertTrue(all(x["receipt"]==report_hash(x) for x in current))
        self.assertNotEqual(report_key(current[0]),report_key(next(x for x in outputs[1] if x["task"]==current[0]["task"])))

    def test_measured_census(self):
        path=Path(__file__).resolve().parents[1]/"runs/X439-dev-001/metrics.json"
        m=json.loads(path.read_text());c=m["counts"]
        self.assertEqual(sum(m["gates"].values()),6)
        self.assertEqual(c["first"],96)
        self.assertEqual(c["stale"],264)
        self.assertEqual(c["stale_equal_value"],40)
        self.assertEqual(c["worker_crashes"]+c["receipt_crashes"],12)
        self.assertEqual(c["tampered"]+c["wrong_stored"]+c["duplicate"]+c["source_corrupt"],384)
