import tempfile
from pathlib import Path
import unittest
from src.versioned_action import ReviewCoordinator
from benchmarks.versioned_actions.fixtures import case

class VersionedActionTests(unittest.TestCase):
    def test_registration_epoch_and_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            e=ReviewCoordinator(Path(d)/"db")
            job,initial,trace,_,_=case(0,"fresh")
            e.append(initial);old=e.register("one",job,"A",trace)
            self.assertTrue(e.advance(1))
            self.assertFalse(e.advance(1))
            self.assertEqual(e.register("one",job,"A",trace),old)
            self.assertEqual(e.execute("one",old),"stale_epoch")
            self.assertEqual(e.execute("unknown",old),"unregistered")
            new=e.register("two",job,"A",trace)
            self.assertEqual(e.execute("two",new),"applied")
            self.assertTrue(e.advance(2,True))
            self.assertEqual(e.execute("two",new),"already_applied")
            self.assertEqual(e.execute("two",old),"collision")
            self.assertEqual(e.inspect()["receipts"],[("two","A")])
