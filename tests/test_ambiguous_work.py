import tempfile
import unittest
from pathlib import Path
from src.ambiguous_work import Journal,work
from benchmarks.ambiguity.endpoint import Endpoint

class AmbiguousTest(unittest.TestCase):
    def test_wait_until_authoritative_resolution(self):
        with tempfile.TemporaryDirectory() as d:
            j=Journal(Path(d)/"j");e=Endpoint(Path(d)/"e")
            j.begin("op","p")
            self.assertEqual(work(j,"op","p",e.send,e.lookup,"reconcile"),"wait")
            self.assertEqual(e.count(),0)
            e.lookup_kind="authoritative"
            self.assertEqual(work(j,"op","p",e.send,e.lookup,"reconcile"),"complete")
            self.assertEqual(work(j,"op","p",e.send,e.lookup,"reconcile"),"complete")
            self.assertEqual(e.count(),1)
    def test_collision_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            j=Journal(Path(d)/"j");j.begin("op","p")
            with self.assertRaises(ValueError):j.begin("op","different")
