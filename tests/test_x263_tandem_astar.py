import unittest
from collections import Counter,deque
from tools import x260_tandem_short as b
from tools import x261_tandem_reference as ref
from tools import x262_tandem_search as s
from tools import x262_tandem_audit as a
from tools import x263_tandem_astar as h

def world():
    return b.World([b.Member((3,1),"up","raw"),b.Member((1,1),"right")],
        {k:b.Appliance() for k in b.APPS.values()},{},
        [(("raw",),b.APPS["pot"],"cooked")],set(),False,b.SHARED,"cooked",False)

class AStarTests(unittest.TestCase):
    def test_optimum_and_bound(self):
        w=world();g=[("process",b.APPS["pot"],"cooked")]
        x=h.astar(w,g,1000)
        self.assertEqual(x["steps"],2)
        self.assertEqual(h.lower_bound(ref.state_of(w),w,g),2)
        self.assertEqual(x,h.astar(w,g,1000,a.successors,a.goal_fn))
        self.assertTrue(a.replay(w,g,x["witness"]))
    def test_handoff_one_step(self):
        w=world();g=[("hold",1,"raw")]
        w.members[0].d="left"
        self.assertEqual(h.lower_bound(ref.state_of(w),w,g),1)
        self.assertEqual(h.astar(w,g,1000)["steps"],1)
    def test_relaxed_bound_against_exact_residual_distances(self):
        w=world();g=[("process",b.APPS["pot"],"cooked")]
        initial=ref.state_of(w);q=deque([initial]);seen={s.key(initial)};states=[]
        while q and len(states)<32:
            state=q.popleft();states.append(state)
            for n,_ in s.successors(state,w,Counter()):
                k=s.key(n)
                if k not in seen:seen.add(k);q.append(n)
        checked=0
        for state in states:
            actual=s.bfs(a.materialize(state,w),g,1000)
            if actual["status"]=="goal":
                self.assertLessEqual(h.lower_bound(state,w,g),actual["steps"])
                checked+=1
        self.assertGreaterEqual(checked,24)
    def test_active_product_and_counter_goal(self):
        w=world();w.apps[b.APPS["pot"]]=b.Appliance([],"cooked",1)
        self.assertEqual(h.lower_bound(ref.state_of(w),w,[("process",b.APPS["pot"],"cooked")]),0)
        w.counters[(2,1)]="raw"
        self.assertEqual(h.lower_bound(ref.state_of(w),w,[("shared",None,"raw")]),0)
    def test_cap_no_claim(self):
        w=world();g=[("hold",0,"unavailable")]
        r=h.astar(w,g,1)
        self.assertEqual(r["status"],"cap")
        self.assertIsNone(r["steps"])
