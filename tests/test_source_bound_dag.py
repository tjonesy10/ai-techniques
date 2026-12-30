import tempfile
import unittest
from pathlib import Path
from runtime import source_bound_dag as s, durable_dag as d, schema_reports as base
from runtime.calculation_dag import Hold

class TestSourceBound(unittest.TestCase):
    def setUp(self):
        self.doc={"table":[["name","value"],["a","12"]],"pre_text":["Other result: 12."],"post_text":[]}
        self.a=[["table",1,1,0],["pre_text",0,14,16]]
    def test_identical_values_distinct_bindings(self):
        b,c=s.materialize(1,self.doc,self.a)
        self.assertEqual(len(b),2)
        self.assertEqual(len(set(tuple(v[:2]) for v in c.values())),1)
        self.assertNotEqual(set(b),set(s.materialize(2,self.doc,self.a)[0]))
    def test_invalid_spans(self):
        for a in (["pre_text",0,14,15],["pre_text",0,True,16],["table",0,1,0],["table",1,1,1]):
            with self.assertRaises(Hold):s.materialize(1,self.doc,[a])
    def test_legacy_snapshot_not_source_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"a.db"
            d.install(path,1,{"a":d.quantity(12*__import__("fractions").Fraction(1),d.ZERO)})
            with base.transaction(path) as c:
                s.setup(c)
                self.assertIsNone(s.snapshot(c))
