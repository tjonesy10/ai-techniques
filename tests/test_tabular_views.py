import tempfile
import unittest
from pathlib import Path
from runtime import schema_reports as g
from runtime import tabular_views as v

class TestMixedViews(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/"local.db"
        self.cols=[["rank","Rank"],["units","Units"]]
        self.rows=[[" 01 ","3"],["total","99"],["1","-2"],["1.0","8"],["—","5"],["",""],[None,"4"],["１","7"],["1","1 unit"],["1","1000000001"]]
    def test_nonlossy_and_strict(self):
        s,rows=v.expand("table",self.cols,self.rows)
        self.assertEqual([r[0] for r in rows],[r[0] for r in self.rows])
        self.assertEqual([r[2] for r in rows],[1,None,1,None,None,None,None,1,1,1])
        self.assertEqual([r[5] for r in rows],[3,99,-2,8,5,None,4,7,None,None])
        self.assertEqual(rows[0][1],"01")
        self.assertEqual(rows[7][1],"1")
        self.assertEqual(v.expand("table",self.cols,[["total","none"]])[0],s)
        self.assertNotEqual(v.expand("table",[["rank","Position"],self.cols[1]],self.rows)[0],s)
    def test_live_authority_and_raw_revision(self):
        v.install(self.db,1,"table",self.cols,self.rows)
        p=dict(filter=v.view_id("rank","int"),value=1,agg="sum",measure=v.view_id("units","int"))
        text=dict(filter=v.view_id("rank","text"),value="1",agg="count",measure=None)
        s,r=v.expand("table",self.cols,self.rows)
        self.assertIn(p,g.catalog(s,r))
        o=g.open_offer(self.db,"task",1,"Sum units for numeric rank 1",[p,text])
        self.assertEqual(o["status"],"opened")
        e=g.set_grant(self.db,"task",True)
        b=dict(task="task",rev=1,offer=o["digest"],epoch=e,mode="select",plan=p)
        self.assertEqual(g.generate(self.db,"task"),{"status":"held"})
        self.assertEqual(g.approve(self.db,dict(b,plan=text),g.sign(b)),{"status":"held"})
        self.assertEqual(g.approve(self.db,b,g.sign(b)),{"status":"accepted"})
        first=g.generate(self.db,"task")["report"]
        self.assertEqual(first["value"],8)
        self.assertTrue(g.read(self.db,"task",first))
        revised=[row[:] for row in self.rows];revised[0][0]="01"
        v.install(self.db,2,"table",self.cols,revised)
        self.assertFalse(g.read(self.db,"task",first))
        second=g.generate(self.db,"task")["report"]
        self.assertEqual(second["value"],8)
        self.assertNotEqual(second["source"],first["source"])
        self.assertTrue(g.read(self.db,"task",second))
        self.assertEqual(g.generate(self.db,"task"),dict(status="reuse",report=second))
        v.install(self.db,3,"table",[["rank","Position"],self.cols[1]],revised)
        self.assertEqual(g.generate(self.db,"task"),{"status":"held"})
    def test_bounds_and_collisions(self):
        for cols,rows in [([["a","A"],["a","B"]],[]), (self.cols,[[1,"2"]]), (self.cols,[["a"]]), (self.cols,[["a"*1001,"b"]]), ([[str(i),str(i)] for i in range(22)],[])]:
            with self.assertRaises(ValueError):v.expand("table",cols,rows)
        self.assertIsNone(v.strict_integer("2,000"))
        self.assertIsNone(v.strict_integer("1e2"))
        self.assertIsNone(v.strict_integer("2.0"))
        self.assertIsNone(v.strict_integer("1x"))
if __name__=="__main__":unittest.main()
