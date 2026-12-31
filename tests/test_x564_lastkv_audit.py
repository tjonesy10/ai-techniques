import unittest
from tools.audit_x564 import key_and_answer, reconstruct
class LastKVAssociativeRecallAudit(unittest.TestCase):
    def test_oracle_rebuild(self):
        for n in (32,64):
            rows=reconstruct(56401,n,16)
            self.assertEqual([key_and_answer(r.hex())[1] for r in rows],list(range(4))*4)
    def test_altered_target(self):
        row=bytearray(reconstruct(56402,32,1)[0]); row[-1]=127
        with self.assertRaises(AssertionError): key_and_answer(row.hex())
    def test_wrong_key(self):
        row=bytearray(reconstruct(56403,64,1)[0]); row[8]=row[0]
        with self.assertRaises(AssertionError): key_and_answer(row.hex())
    def test_wrong_filler(self):
        row=bytearray(reconstruct(56401,32,1)[0]); row[9+1]=0
        with self.assertRaises(AssertionError): key_and_answer(row.hex())
