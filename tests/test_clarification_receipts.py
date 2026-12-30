from pathlib import Path
import tempfile
import unittest

from runtime.clarification_ledger import sign
from runtime.clarification_receipts import ReceiptLedger


class ReceiptTests(unittest.TestCase):
    def test_snapshot_identity(self):
        with tempfile.TemporaryDirectory() as d:
            db=ReceiptLedger(Path(d)/"test.db",b"fixture")
            self.assertTrue(db.advance("s",0,1))
            self.assertTrue(db.publish_bank("s",1,0,["a*","a+"]))
            self.assertEqual(db.record("s",1,"",True,sign(b"fixture","s",1,"",True)),"stored")
            receipt=dict(db.snapshot("s",1)[0],survivors=["a*"])
            self.assertEqual(db.submit("s",1,receipt),"stored")
            self.assertEqual(db.current_receipt("s",1),receipt)
            self.assertEqual(db.record("s",1,"a",True,sign(b"fixture","s",1,"a",True)),"stored")
            self.assertIsNone(db.current_receipt("s",1))
            self.assertEqual(db.submit("s",1,receipt),"held")
            self.assertTrue(db.publish_bank("s",1,1,["a*"]))
            self.assertFalse(db.publish_bank("s",1,1,["a*","a+"]))
            self.assertTrue(db.advance("s",1,2))
            self.assertIsNone(db.snapshot("s",2))
            self.assertIsNone(db.snapshot("s",1))
            db.close()

    def test_untrusted_survivors(self):
        with tempfile.TemporaryDirectory() as d:
            db=ReceiptLedger(Path(d)/"test.db",b"fixture")
            db.advance("s",0,1)
            db.publish_bank("s",1,0,["a*","a+"])
            db.record("s",1,"a",True,sign(b"fixture","s",1,"a",True))
            identity=db.snapshot("s",1)[0]
            self.assertEqual(db.submit("s",1,dict(identity,survivors=["a*"])),"held")
            self.assertEqual(db.submit("s",1,dict(identity,survivors=["a*","a+"])),"stored")
            db.close()
