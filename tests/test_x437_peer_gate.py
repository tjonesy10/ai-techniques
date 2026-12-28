import json
from pathlib import Path
import unittest
from tools.x437_peer_gate import controls, certificate, stream_certificate, reference

class PeerGateTests(unittest.TestCase):
    def test_controls(self):
        self.assertEqual(controls(), 10)

    def test_reference_is_separate(self):
        task = {"task_type":"record_extraction","reference_items":[{"id":"A"},{"id":"A"},{"id":"B"}]}
        self.assertTrue(reference(task, '["B","A"," A "]'))
        self.assertFalse(reference(task, '["B","A"]'))
        self.assertFalse(reference(task, 'bad'))
        self.assertTrue(certificate("log", ["lo","g"]))
        self.assertTrue(stream_certificate("log", ["lo","g"]))

    def test_recorded_tradeoff(self):
        p=Path(__file__).resolve().parents[1]/"runs/X437-dev-001/metrics.json"
        m=json.loads(p.read_text())
        self.assertEqual(sum(m["gates"].values()),5)
        self.assertEqual(m["groups"]["main"]["strict"],0)
        self.assertEqual(m["groups"]["all"]["ref_match"],8160)
        self.assertEqual(m["groups"]["unconstrained"]["strict_wrong"],203)
        self.assertFalse(m["gates"]["coverage"])
