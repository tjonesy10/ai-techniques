import unittest
from tools.x453_squall_schema import schema,project,raw_expected,rank,audit

class TestSchemaTransfer(unittest.TestCase):
    def test_mixed_cell_failure_reproduced(self):
        rows=[["1","3"],["total","3"],["2","4"]]
        s,_=schema("example",rows)
        self.assertEqual(s["columns"],[["c1","text"],["c2","int"]])
        self.assertEqual(project(s,rows)[1],["total",3])
        self.assertEqual(raw_expected(rows,0,1,True,"sum",1),3)
    def test_lexical_and_audit(self):
        a=dict(filter="c1",value=2,agg="count",measure=None)
        b=dict(a,value=3)
        self.assertGreater(rank("how many rank 2?",["rank"],a),rank("how many rank 2?",["rank"],b))
        r=dict(supported=True,gold="a",actual="a",target=2,value=2,revised=2,none_held=True,tamper_held=True,stale_held=True,replayed=True)
        audit(r)
        with self.assertRaises(AssertionError):audit(dict(r,actual="b"))
