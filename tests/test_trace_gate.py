import unittest
from src.trace_gate import audit
from benchmarks.trace_audit.fixtures import cases

class TraceTests(unittest.TestCase):
    def test_trace_gold(self):
        for case in cases():
            self.assertEqual(audit(case)["verdicts"],case["gold"])
    def test_jump_does_not_become_citable(self):
        c=next(c for c in cases() if c["id"].startswith("rejected_prior-"))
        self.assertEqual(audit(c)["verdicts"],["jump","invalid_reference"])
        self.assertEqual(audit(c,global_only=True)["verdicts"],["accepted","accepted"])
