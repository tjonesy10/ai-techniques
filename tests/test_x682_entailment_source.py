import hashlib
import json
import unittest
from tools.x682_entailment_source import assess, read_source

def pin(b): return len(b),hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
class Source(unittest.TestCase):
    def test_good(self):
        b=b'{"id":"i","question":"Is it A?","proof":null}\n'
        self.assertEqual(read_source(b,pin(b)),[("i","is it a")])
    def test_bad_pin(self):
        b=b'{"id":"i","question":"q"}\n'
        with self.assertRaises(ValueError):read_source(b,pin(b+b'x'))
    def test_duplicate_key(self):
        b=b'{"id":"i","id":"j","question":"q"}\n'
        with self.assertRaises(ValueError):read_source(b,pin(b))
    def test_missing_question(self):
        b=b'{"id":"i"}\n'
        with self.assertRaises(ValueError):read_source(b,pin(b))
    def test_duplicate_id(self):
        b=b'{"id":"i","question":"q"}\n'*2
        with self.assertRaises(ValueError):read_source(b,pin(b))
    def test_overlap(self):
        a=assess({"dev":[("a","q"),("b","r"),("c","s"),("d","s"),("e","t"),("f","u")],
                  "train":[("a","v")],"test":[("z","r")]},{"t"})
        self.assertEqual(a["eligible"],1)
        self.assertEqual(a["exclusions"],{"split_id":1,"split_question":1,"prior_question":1,"dev_duplicate":2})
