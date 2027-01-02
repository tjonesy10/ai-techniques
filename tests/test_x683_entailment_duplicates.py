import hashlib
import unittest
from tools.x683_entailment_duplicates import read, assess

def pin(b):
    return len(b),hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()

class Duplicate(unittest.TestCase):
    def test_duplicate_preserved(self):
        b=b'{"id":"a","question":"Q"}\n'*2
        self.assertEqual(read(b,pin(b)),[("a","q")]*2)
    def test_duplicate_key(self):
        b=b'{"id":"a","id":"b","question":"Q"}\n'
        with self.assertRaises(ValueError): read(b,pin(b))
    def test_pin(self):
        b=b'{"id":"a","question":"Q"}\n'
        with self.assertRaises(ValueError): read(b,pin(b+b"x"))
    def test_variation(self):
        result=assess({"train":[("x","u"),("x","v"),("y","w"),("y","w")],
                       "test":[],"dev":[]},set())
        self.assertEqual(result["census"]["train"]["duplicate_same_question"],1)
        self.assertEqual(result["census"]["train"]["duplicate_different_question"],1)
    def test_quarantine(self):
        r=assess({"train":[("x","a")],"test":[("z","b")],
                  "dev":[("x","c"),("j","b"),("k","d"),("k","e"),
                         ("l","e"),("m","f"),("n","g")]},{"f"})
        self.assertEqual(r["provisional_dev_eligible"],1)
        self.assertEqual(r["quarantined_dev_rows"],6)
        self.assertEqual(r["cohort_admission"],"HOLD")
    def test_cross_split(self):
        r=assess({"train":[("x","a")],"test":[("x","b")],
                  "dev":[("z","a")]},set())
        self.assertEqual(r["overlap"]["train_test"],{"ids":1,"questions":0})
        self.assertEqual(r["overlap"]["train_dev"],{"ids":0,"questions":1})
