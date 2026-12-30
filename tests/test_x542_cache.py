import tempfile
import unittest
from pathlib import Path

from runtime import source_bound_dag as s, schema_reports as base
from tools.x542_interleaved_cache import BoundedSnapshot,BUDGET

class TestBoundedSnapshot(unittest.TestCase):
    def test_eviction_and_cold_reconstruction(self):
        with tempfile.TemporaryDirectory() as root:
            cache=BoundedSnapshot(2)
            paths=[Path(root)/f"{n}.db" for n in range(3)]
            for n,path in enumerate(paths):
                doc={"table":[["name","amount"],["one",str(n+1)]],"pre_text":[],"post_text":[]}
                s.install(path,1,doc,[["table",1,1,0]])
            for i in (0,1,0,2,1):
                with base.transaction(paths[i]) as c:
                    self.assertEqual(cache(c),s.snapshot(c))
            self.assertEqual((cache.hits,cache.misses,cache.evictions),(1,4,2))
            self.assertLessEqual(cache.peak,BUDGET)
            cache.clear()
            self.assertEqual((len(cache.entries),cache.size),(0,0))
            with base.transaction(paths[0]) as c:
                self.assertEqual(cache(c),s.snapshot(c))
                self.assertEqual(cache.misses,5)
