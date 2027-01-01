import tempfile, unittest
from pathlib import Path
from tools.x632_durable_obligations import init, append, audit
from tools.x631_obligation_ledger import Event, oracle

class TestDurable(unittest.TestCase):
    def test_revision_and_replay(self):
        with tempfile.TemporaryDirectory() as d:
            db=init(Path(d)/"test.db",{0:(0,1)})
            events=[Event("receipt",0,0,1),Event("revise",0,1,2),Event("receipt",0,0,1)]
            ref=oracle({0:(0,1)},events)
            for i,e in enumerate(events):self.assertEqual(append(db,str(i),e,"index")[0],ref[i+1])
            self.assertEqual(append(db,"0",events[0],"index"),(ref[1],0))
            with self.assertRaises(ValueError):append(db,"0",Event("receipt",0,0,2),"index")
            self.assertTrue(audit(db,ref,events,"index"));db.close()
    def test_bad_revision_rolls_back(self):
        with tempfile.TemporaryDirectory() as d:
            db=init(Path(d)/"test.db",{0:(0,1)})
            with self.assertRaises(ValueError):append(db,"0",Event("revise",0,2,2),"index")
            self.assertEqual(db.execute("SELECT COUNT(*) FROM journal").fetchone(),(0,))
            db.close()
