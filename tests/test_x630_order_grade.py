from unittest import TestCase
from tools.x630_order_grade import *
from tests.test_x629_order_assessment import seq

class Tests(TestCase):
    def setUp(self):
        p=(.93,)+(.01,)*7
        self.rows=[(b"a",1,0,p),(b"a",2,0,p)]
        self.expected={(b"a",1),(b"a",2)}
        self.commit=prediction_commitment(self.rows)

    def test_commitment_and_corruptions(self):
        validate(self.rows,self.expected,self.commit)
        a,b=corruptions(self.rows,self.expected,self.commit)
        self.assertEqual(a,b)
        self.assertGreaterEqual(a,6)

    def test_target_address(self):
        self.assertEqual(labels([(b"a",N,seq([2,0,1]))]),{(b"a",1):0,(b"a",2):1})
        with self.assertRaises(ValueError): labels([(b"a","repair",seq([0,1]))])

    def test_pairing_and_confidence(self):
        m,ok=score(self.rows,{(b"a",1):0,(b"a",2):1},{(b"a",1):1,(b"a",2):1})
        self.assertTrue(ok)
        self.assertEqual((m["correct"],m["high_confidence_errors"],m["wins"],m["losses"]),(1,1,1,1))

    def test_changed_but_valid(self):
        p=(.86,)+(.02,)*7
        with self.assertRaises(ValueError):
            validate([(b"a",1,0,p),self.rows[1]],self.expected,self.commit)
