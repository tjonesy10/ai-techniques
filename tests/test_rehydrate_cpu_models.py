import hashlib
import tempfile
import unittest
from pathlib import Path
from tools.rehydrate_cpu_models import checked_weight, plan, storage_preflight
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

    def test_missing_model_fails_before_download(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace=Path(directory)
            with self.assertRaisesRegex(ValueError,"Insufficient storage"):
                storage_preflight(workspace,("inkling",),free_bytes=4*1024**3)
            r=storage_preflight(workspace,("inkling",),free_bytes=10*1024**3)
            self.assertEqual(r["pending_model_bytes"],plan("inkling")["bytes"])
            self.assertEqual(list(workspace.iterdir()),[])
    def test_partial_resume_accounted(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace=Path(directory)
            d=workspace/"dory";d.mkdir()
            p=d/(plan("dory")["filename"]+".part");p.write_bytes(b"abc")
            r=storage_preflight(workspace,("dory","inkling"),free_bytes=12*1024**3)
            self.assertEqual(r["pending_model_bytes"],sum(plan(f)["bytes"] for f in ("dory","inkling"))-3)
    def test_wrong_size_existing_is_not_replaced(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace=Path(directory)
            d=workspace/"dory";d.mkdir()
            p=d/plan("dory")["filename"];p.write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError,"wrong size"):
                storage_preflight(workspace,("dory",),free_bytes=20*1024**3)
            self.assertEqual(p.read_bytes(),b"bad")
