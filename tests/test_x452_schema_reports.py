import tempfile
import unittest
from pathlib import Path
from runtime import schema_reports as g
from tools.x452_schema_reports import packet, submit

class SchemaReports(unittest.TestCase):
    def test_exact_types_and_catalog(self):
        s={"table":"t","columns":[["a","int"],["b","text"]]}
        self.assertFalse(g.rows_ok(s,[[True,"true"]]))
        self.assertFalse(g.plan_ok(s,dict(filter="a",value=True,agg="count",measure=None)))
        self.assertFalse(g.plan_ok(s,dict(filter="b",value="x",agg="sum",measure="b")))
        self.assertEqual(len(list(g.catalog(s,[[1,"x"],[1,None]]))),4)
    def test_empty_and_null_sum(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"x.db"
            s={"table":"quoted table;","columns":[["x'","text"],["value","int"]]}
            g.install(db,1,s,[["a",None]])
            for task,agg,measure,expected in [("count","count",None,0),("sum","sum","value",None)]:
                p=dict(filter="x'",value="absent",agg=agg,measure=measure)
                d=g.open_offer(db,task,1,"q",[p])["digest"]
                self.assertEqual(g.generate(db,task),{"status":"held"})
                g.set_grant(db,task,True)
                self.assertEqual(submit(db,packet(task,1,d,1,"select",p)),{"status":"accepted"})
                result=g.generate(db,task)["report"]
                self.assertEqual(result["value"],expected)
                self.assertTrue(g.read(db,task,result))
    def test_offer_conflict_blocks_current(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"x.db";s={"table":"t","columns":[["x","int"]]}
            g.install(db,1,s,[[1],[2]])
            p=dict(filter="x",value=1,agg="count",measure=None)
            d=g.open_offer(db,"a",1,"q",[p])["digest"];g.set_grant(db,"a",True)
            self.assertEqual(submit(db,packet("a",1,d,1,"select",p)),{"status":"accepted"})
            r=g.generate(db,"a")["report"]
            self.assertEqual(g.open_offer(db,"a",1,"changed",[p])["status"],"conflict")
            self.assertFalse(g.read(db,"a",r))
            self.assertEqual(g.generate(db,"a"),{"status":"held"})
