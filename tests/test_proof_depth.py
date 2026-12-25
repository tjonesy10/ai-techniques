import unittest
from src.proof_depth import profile
from benchmarks.proof_depth.fixtures import cases

class ProofDepthTests(unittest.TestCase):
    def test_gold_profiles(self):
        for c in cases():
            p=profile(c);g=c["gold"]
            self.assertEqual((p["depth"],p["size"],len(p["mandatory_rules"]),len(p["mandatory_facts"])),
                             (g["depth"],g["size"],g["mandatory_rule_count"],g["mandatory_fact_count"]))
    def test_parallel_long_not_mandatory(self):
        c=next(c for c in cases() if c["family"]=="parallel" and c["nominal"]==7)
        p=profile(c)
        self.assertEqual((p["depth"],p["size"],p["mandatory_rules"]),(7,7,[]))
