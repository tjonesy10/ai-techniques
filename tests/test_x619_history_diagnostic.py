import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from x619_history_diagnostic import *
class TestHistory(unittest.TestCase):
    def row(self,p,y):
        return p[-1:],p[-2:],state_keys(p,Counter(p)),y
    def test_order_and_count(self):
        a=tuple(b'ABCABC');b=tuple(b'BACABC')
        self.assertEqual(state_keys(a,Counter(a))[3],state_keys(b,Counter(b))[3])
        self.assertNotEqual(state_keys(a,Counter(a))[2],state_keys(b,Counter(b))[2])
    def test_label_excluded(self):
        a=self.row(tuple(b'ABC'),b'X');b=self.row(tuple(b'ABC'),b'Y')
        self.assertEqual(a[:-1],b[:-1])
    def test_fallback(self):
        rows=[self.row(tuple(b'ABC'),b'X')]*5
        result=prediction(fit(rows),self.row(tuple(b'ZABC'),b'Y'),2)
        self.assertEqual(result,(b'X',False))
    def test_mixed_ceiling(self):
        rows=[self.row(tuple(b'ABC'),b'X'),self.row(tuple(b'ABC'),b'Y'),self.row(tuple(b'ZABC'),b'X')]
        c=ceiling(rows,2);self.assertEqual(c['minimum_conflicts'],1)
        self.assertEqual(c['singleton_positions'],1)
        self.assertEqual(c['mixed_positions'],2)
