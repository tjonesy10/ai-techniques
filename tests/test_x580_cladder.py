import json
from pathlib import Path
import unittest
from tools.x580_cladder import norm, freeze, unique
from tools.audit_x580 import expected_cohort

class CausalSource(unittest.TestCase):
    def row(self,n,rung):
        return dict(id=n,model=n,story=str(n),rung=rung,graph="g",query="q",
                    prompt_sha256=str(n),normalized_sha256=str(n))
    def test_grouped_quota_and_two_implementations(self):
        rows=[self.row(i, i%3+1) for i in range(60)]
        rows+=[dict(rows[0],id=100),dict(rows[1],id=101,normalized_sha256="special")]
        chosen,excluded=freeze(rows)
        self.assertEqual(excluded,2)
        self.assertEqual(chosen,expected_cohort(rows))
        self.assertEqual(len(chosen),24)
        for field in ("model","story","normalized_sha256","id"):
            self.assertEqual(len({r[field] for r in chosen}),24)
    def test_strict_duplicate_member_and_unicode_normalization(self):
        with self.assertRaises(ValueError):unique([("a",1),("a",2)])
        self.assertEqual(norm(" A\u00a0B ß  "),"a b ss")
    def test_saved_cohort(self):
        root=Path(__file__).resolve().parents[1]
        receipt=json.loads((root/"runs/X580-dev-001/results.json").read_text())
        audit=json.loads((root/"runs/X580-dev-001/audit.json").read_text())
        self.assertEqual(len(receipt["cohort"]),24)
        self.assertEqual(audit["gates"],[True]*6)
        self.assertEqual(audit["mutants_rejected"],5)
        self.assertEqual(receipt["inventory"]["balanced"]["rows"],10112)
