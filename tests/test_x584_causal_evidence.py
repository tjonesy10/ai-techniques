import tempfile
import unittest
from pathlib import Path
from tools.x584_causal_evidence import Worker,cohort,receipt,distribution
from tools.audit_x584 import analytic

class CausalEvidenceTests(unittest.TestCase):
    def test_independent_distribution(self):
        for c in cohort():
            for q in ("X","Z","J"):
                self.assertEqual(distribution(c,c["flags"],q),analytic(c,c["flags"],q))
    def test_revision_and_replay(self):
        with tempfile.TemporaryDirectory() as d:
            w=Worker(Path(d)/"w.sqlite")
            a,b=next(iter(cohort())),list(cohort())[1]
            ctx=w.context(a)
            r=receipt(a,"X")
            self.assertTrue(w.admit(r));self.assertTrue(w.admit(r))
            self.assertEqual(len(w.evidence(ctx)),1)
            self.assertTrue(w.publish(ctx,{"label":1}))
            w.context(b)
            self.assertIsNone(w.current_decision(a["id"]))
            self.assertFalse(w.admit(r))
            self.assertFalse(w.publish(ctx,{"label":1}))
            w.db.close()
