import hashlib
import tempfile
import unittest
from pathlib import Path
from tools.rehydrate_cpu_models import checked_weight, plan
from tools.x271_model_probe import STATES

class RehydrateTests(unittest.TestCase):
    def test_pinned_inputs(self):
        for family,key in (("dory","dory1"),("inkling","inkling3")):
            p=plan(family)
            self.assertEqual(p["sha256"],STATES[key][3])
            self.assertEqual(p["runtime_revision"],STATES[key][2])
            self.assertEqual(p["filename"],STATES[key][1])
            self.assertGreater(p["bytes"],1_000_000_000)
    def test_weight_verification(self):
        d=b"not a checkpoint"
        h=hashlib.sha256(d).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/"test"
            self.assertFalse(checked_weight(p,len(d),h))
            p.write_bytes(d)
            self.assertTrue(checked_weight(p,len(d),h))
            self.assertFalse(checked_weight(p,len(d)+1,h))
            p.write_bytes(b"x"*len(d))
            self.assertFalse(checked_weight(p,len(d),h))
