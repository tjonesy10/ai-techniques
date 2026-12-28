import unittest
from tools.x434_receipt_audit import fmt,oracle
class ReceiptTest(unittest.TestCase):
    def test_bits(self):
        self.assertEqual([oracle(0,m) for m in range(4)],["first","replay","conflict","conflict"])
        for b in (0,1,2,3,4,11):self.assertEqual(oracle(1<<b,1),"hold_read")
        for b in (5,6,7,8,9,10):self.assertEqual(oracle(1<<b,1),"invalid_evidence")
    def test_envelope(self):
        x=fmt(0,0).split("\t");self.assertEqual(len(x),18);self.assertEqual(len(x[3]),64);self.assertEqual(x[-1],"-")
        y=fmt(1024,2).split("\t");self.assertEqual(y[15],"0");self.assertEqual(y[-1].split(":")[-1],"1")
