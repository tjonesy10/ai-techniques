import unittest
from tools import x260_tandem_short as b
from tools import x261_tandem_empty as c
from tools import x261_tandem_reference as r

SYNTHETIC="""[Task and Recipe]
Recipe: raw --boil at the pot--> cooked; deliver the finished food directly.
[Map and Coordinates]
In this question, items may be placed or retrieved at all 6 reachable counters.
[Current Global State]
Start timing from the state below.
Chef: position (3,1), facing up, holding: raw.
Assistant: position (1,1), facing right, holding: none.
Apart from the items listed above, all other counters and appliances are empty. There are no additional ingredients or items in transit.
[Question]
"the pot has started producing the cooked"
[Options]
"""

class IndependentTransitionTests(unittest.TestCase):
    def test_empty_wait_not_inserted(self):
        w=b.parse_world(SYNTHETIC)
        a=b.APPS["pot"]
        self.assertTrue(c.ready(w,a,c.EMPTY_TOKEN,"present"))
        w.apps[a].items=["raw"]
        self.assertFalse(c.ready(w,a,c.EMPTY_TOKEN,"present"))
        self.assertFalse(r.ready(r.state_of(w),a,c.EMPTY_TOKEN,"present",w.counters_allowed))
        w.apps[a].items=[];w.apps[a].product="cooked";w.apps[a].left=0
        self.assertFalse(c.ready(w,a,c.EMPTY_TOKEN,"present"))
    def test_two_steps_with_empty_wait(self):
        g=b.parse_goal(SYNTHETIC)
        pr=([("wait",b.APPS["pot"],(c.EMPTY_TOKEN,"present")),("put",None,None),("start",None,None)],[])
        self.assertEqual(c.simulate(SYNTHETIC,pr,g),(2,"reached"))
        self.assertEqual(r.simulate(SYNTHETIC,pr,g),(2,"reached"))
    def test_start_wait_finish(self):
        p=SYNTHETIC.replace('"the pot has started producing the cooked"','"the chef is holding the cooked"')
        g=b.parse_goal(p);pr=([("put",None,None),("start",None,None),("wait",b.APPS["pot"],("cooked","finished processing")),("retrieve",None,"cooked")],[])
        self.assertEqual(c.simulate(p,pr,g),(5,"reached"))
        self.assertEqual(r.simulate(p,pr,g),(5,"reached"))
    def test_wait_deadlock(self):
        g=b.parse_goal(SYNTHETIC)
        pr=([("wait",(2,1),("raw","present"))],[])
        self.assertEqual(c.simulate(SYNTHETIC,pr,g),(None,"deadlock"))
        self.assertEqual(r.simulate(SYNTHETIC,pr,g),(None,"deadlock"))
    def test_no_early_assistant_wait(self):
        p=SYNTHETIC.replace("Chef: position (3,1), facing up, holding: raw.","Chef: position (3,1), facing left, holding: raw.").replace('"the pot has started producing the cooked"','"counter (2, 1) holds the raw"')
        g=b.parse_goal(p)
        pr=([("put",None,None)],[("wait",(2,1),("raw","present")),("pickup",None,None)])
        self.assertEqual(c.simulate(p,pr,g),(1,"reached"))
        self.assertEqual(r.simulate(p,pr,g),(1,"reached"))
