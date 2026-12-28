"""Whole-table scope is a typed, explicitly authorized operation."""
import tempfile
import unittest
from pathlib import Path
from runtime import schema_reports as g, tabular_views as v, report_proposals as p
from runtime.persistent_worker import canon
from tools.x454_spider_reports import candidate_pool, lexical


class WholeScopeTest(unittest.TestCase):
    def test_distinct_scope(self):
        s={"table":"t","columns":[["a","text"],["b","int"]]}
        base=dict(filter=None,value=None,agg="count",measure=None)
        self.assertTrue(g.plan_ok(s,base))
        for altered in (dict(value="a"),dict(filter="a"),dict(filter="unknown"),
                        dict(filter="",value=""),dict(filter=False),dict(value=False),
                        dict(agg="sum"),dict(agg="sum",measure="a")):
            self.assertFalse(g.plan_ok(s,dict(base,**altered)))
        self.assertFalse(g.plan_ok(s,{k:v for k,v in base.items() if k!="filter"}))
        self.assertFalse(g.plan_ok(s,{k:v for k,v in base.items() if k!="value"}))

    def test_whole_scope_receipts_and_revisions(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"r.db"
            s={"table":"t","columns":[["a","text"],["b","int"]]}
            count=dict(filter=None,value=None,agg="count",measure=None)
            total=dict(filter=None,value=None,agg="sum",measure="b")
            filtered=dict(filter="a",value="x",agg="sum",measure="b")
            revisions=[([["x",3],["y",-5],[None,None],["x",2]],4,0,5),
                       ([["x",3],["y",-5],[None,None],["x",2]],4,0,5),
                       ([["x",None],["y",None]],2,None,None),
                       ([],0,None,None)]
            old={}
            for rev,(rows,n,sumval,filteredval) in enumerate(revisions,1):
                g.install(db,rev,s,rows)
                for task,plan,expected in (("count",count,n),("total",total,sumval),("filtered",filtered,filteredval)):
                    if rev==1:
                        o=g.open_offer(db,task,1,"task",[count,total,filtered])
                        self.assertEqual(g.generate(db,task),{"status":"held"})
                        epoch=g.set_grant(db,task,True)
                        body=dict(task=task,rev=1,offer=o["digest"],epoch=epoch,mode="select",plan=plan)
                        other=filtered if plan==total else total
                        self.assertEqual(g.approve(db,dict(body,plan=other),g.sign(body)),{"status":"held"})
                        self.assertEqual(g.approve(db,body,g.sign(body)),{"status":"accepted"})
                    else:
                        self.assertFalse(g.read(db,task,old[task]))
                    r=g.generate(db,task)
                    self.assertEqual(r["status"],"publish")
                    report=r["report"]
                    self.assertEqual(report["value"],expected)
                    self.assertEqual(report["plan"],plan)
                    self.assertTrue(g.read(db,task,report))
                    self.assertEqual(g.generate(db,task),{"status":"reuse","report":report})
                    old[task]=report
            # Revocation and schema change are still separate from data values.
            g.set_grant(db,"count",False)
            self.assertFalse(g.read(db,"count",old["count"]))
            self.assertEqual(g.generate(db,"count"),{"status":"held"})
            g.install(db,5,{"table":"t2","columns":s["columns"]},[])
            self.assertEqual(g.generate(db,"total"),{"status":"held"})

    def test_proposal_scopes(self):
        headers={"a":"city","b":"amount","c":"amount"}
        for rows in ([],[["A",None,None]],[["A","2",None],["B","3","4"]]):
            s,r=v.expand("t",[[k,h] for k,h in headers.items()],rows)
            all_scope=[dict(filter=None,value=None,agg="count",measure=None)]
            all_scope.extend(dict(filter=None,value=None,agg="sum",measure=c) for c,t in s["columns"] if t=="int")
            for q in ("how many cities","total amount","how many A"):
                def key(plan):
                    if plan["filter"] is not None:
                        return lexical(q,headers,plan),canon(plan)
                    # Reference scope rank has no filter match, but retains
                    # original operation and measure components.
                    dummy=dict(plan,filter="raw:a",value="")
                    _,cue,_,measure=lexical(q,headers,dummy)
                    return ((0,0),cue,0,measure),canon(plan)
                for scope,pool in (("whole",all_scope),("both",all_scope+list(candidate_pool(s,r)))):
                    actual,stats=p.shortlist(q,headers,s,r,k=5,scope=scope)
                    self.assertEqual(actual,sorted(pool,key=key,reverse=True)[:5])
                    self.assertEqual(stats["full_candidates"],len(pool))
                    self.assertLessEqual(stats["finalists"],25)
                with self.assertRaises(ValueError):
                    p.shortlist(q,headers,s,r,scope="whole",explicit=[{"filter":"raw:a","value":"A"}])
                with self.assertRaises(ValueError):
                    p.shortlist(q,headers,s,r,explicit=[{"filter":None,"value":None}])
