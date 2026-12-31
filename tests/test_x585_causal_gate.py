import tempfile,unittest
from pathlib import Path
from tools import x584_causal_evidence as base
from tools import x585_causal_gate as gate
from tools import x585_verifier as v

class TestX585(unittest.TestCase):
    def test_controls(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(gate.controls(Path(d)/"test.db"),[True]*8)
    def test_analytic_agreement(self):
        for s in base.SETTINGS:
            for f in base.FUN:
                for flags,t in gate.table(s,f).items():
                    for q,pair in t.items():self.assertEqual(pair,v.expected(s,f,flags,q))
    def test_incomplete_and_missing(self):
        c=next(iter(base.cohort()))
        with tempfile.TemporaryDirectory() as d:
            g=gate.Gate(Path(d)/"test.db")
            self.assertIsNone(gate.solve(g,c,"incomplete","active")[2])
            self.assertIsNone(gate.solve(g,c,"missing","fixed")[2])
            g.db.close()
