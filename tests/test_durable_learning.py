import tempfile
import unittest
from pathlib import Path
from tests.optional_deps import require

require("numpy", "scipy", "sklearn")
from src.durable_learning import initialize, read, apply, restore
from src.reversible_nb import ReversibleNB

class DurableLearningTests(unittest.TestCase):
    def test_reopen_retry_and_collision(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"learning.sqlite"
            model=ReversibleNB(["red","red","blue","blue"],["a","a","b","b"],"s")
            initialize(db,model)
            self.assertEqual(read(db).checkpoint(),model.checkpoint())
            request=["id","s","0",0,"b"]
            self.assertEqual(apply(db,request),"applied")
            before=read(db).checkpoint()
            self.assertEqual(apply(db,request),"retry")
            for bad in (["id","s","0",0,None],["stale","s","0",0,"a"],["other","x","1",0,"b"]):
                with self.assertRaises(ValueError):apply(db,bad)
            self.assertEqual(read(db).checkpoint(),before)
            self.assertEqual(restore(before).checkpoint(),before)
