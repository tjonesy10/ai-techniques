import unittest
from collections import Counter
from tools import x260_tandem_short as b
from tools import x261_tandem_reference as ref
from tools import x262_tandem_search as c
from tools import x262_tandem_audit as a

def world():
    return b.World([b.Member((3,1),"up","raw"),b.Member((1,1),"right")],
                   {k:b.Appliance() for k in b.APPS.values()},{},
                   [(("raw",),b.APPS["pot"],"cooked")],set(),False,b.SHARED,"cooked",False)

class SearchTests(unittest.TestCase):
    def test_shortest_two(self):
        w=world();goal=[("process",b.APPS["pot"],"cooked")]
        r=c.bfs(w,goal,1000);s=c.bfs(w,goal,1000,a.successors,a.goal_fn)
        self.assertEqual(r,s)
        self.assertEqual(r["steps"],2)
        self.assertTrue(a.replay(w,goal,r["witness"]))
    def test_no_goal_at_cap(self):
        w=world();r=c.bfs(w,[("hold",0,"unavailable")],1)
        self.assertEqual(r["status"],"cap")
        self.assertIsNone(r["steps"])
    def test_omitted_action_changes_optimum_receipt(self):
        w=world();g=[("process",b.APPS["pot"],"cooked")]
        def corrupt(s,w,n):
            for nxt,acts in c.successors(s,w,n):
                if not any(x[0]=="start" for x in acts):yield nxt,acts
        good=c.bfs(w,g,100);bad=c.bfs(w,g,100,corrupt)
        self.assertEqual(good["steps"],2)
        self.assertNotEqual(good,bad)
    def test_false_witness(self):
        w=world();g=[("process",b.APPS["pot"],"cooked")]
        with self.assertRaises(ValueError):
            a.replay(w,g,[(("start",b.APPS["pot"],None),("wait",None,None))])
    def test_same_step_handoff(self):
        w=world();w.members[0].d="left"
        s=ref.state_of(w);expected=(("put",(2,1),None),("pickup",(2,1),None))
        x=[n for n,acts in c.successors(s,w,Counter()) if acts==expected]
        y=[n for n,acts in a.successors(s,w,Counter()) if acts==expected]
        self.assertEqual(x,y)
        self.assertEqual(x[0]["agents"][1][2],"raw")
    def test_inflight_timers(self):
        w=world();w.apps[b.APPS["oven"]]=b.Appliance([],"other",2)
        w.apps[b.APPS["pot"]]=b.Appliance([],"cooked",1)
        acts=(("wait",None,None),("wait",None,None))
        s=ref.state_of(w);x=[n for n,t in c.successors(s,w,Counter()) if t==acts]
        self.assertEqual(x[0]["devices"][b.APPS["oven"]][2],1)
        self.assertEqual(x[0]["devices"][b.APPS["pot"]][2],0)
