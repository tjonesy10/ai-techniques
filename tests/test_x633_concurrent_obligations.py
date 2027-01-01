import tempfile, unittest
from pathlib import Path
from tools.x633_concurrent_obligations import full_audit,make,mutations
from tools.x632_durable_obligations import init,append
from tools.x631_obligation_ledger import Event

class TestAudit(unittest.TestCase):
    def test_complete_authority(self):
        with tempfile.TemporaryDirectory() as d:
            m={0:(0,7)}
            e=Event("revise",0,1,8)
            db=init(Path(d)/"test.db",m)
            append(db,"r",e,"index")
            self.assertIsNotNone(full_audit(db,m,{"r":{e}}))
            db.execute("UPDATE state SET value=7")
            self.assertIsNone(full_audit(db,m,{"r":{e}}))
            db.close()
    def test_scope(self):
        with tempfile.TemporaryDirectory() as d:
            db=init(Path(d)/"test.db",{0:(0,7)})
            append(db,"r",Event("receipt",0,0,7),"index")
            self.assertIsNone(full_audit(db,{0:(0,7)},{}));db.close()
