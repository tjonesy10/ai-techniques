import unittest
from tools.x260_tandem_short import (
    World,Member,Appliance,APPS,SHARED,PRIVATE,DIRS,FLOOR,
    navigation,direct_navigation,interact,condition,attained,parse_program
)
class TandemShortTests(unittest.TestCase):
    def world(self):
        return World([Member((3,1),"left"),Member((1,1),"right")],
                     {k:Appliance() for k in APPS.values()},{},
                     [(("raw",),APPS["pot"],"cooked")],{"raw"},True,
                     SHARED|PRIVATE,"cooked",True)
    def test_geometry(self):
        for p in FLOOR:
            targets={(p[0]+dx,y+dy) for y in (1,2,3) for dx,dy in DIRS.values()}-FLOOR
            for t in targets:
                for d in DIRS:
                    self.assertEqual(navigation(p,d,t),direct_navigation(p,d,t))
    def test_chef_can_place_then_assistant_pickup(self):
        w=self.world();c,a=w.members;c.hold="raw"
        put=("put",(2,1),None);pick=("pickup",(2,1),None)
        self.assertFalse(interact(w,a,pick,False))
        self.assertFalse(condition(w,(2,1),"raw","present"))
        self.assertTrue(interact(w,c,put,True))
        self.assertTrue(interact(w,a,pick,True))
        self.assertEqual(a.hold,"raw")
    def test_start_holding_dish(self):
        w=self.world();c=w.members[0];c.hold="empty dish"
        a=w.apps[APPS["pot"]];a.items=["raw"]
        self.assertTrue(interact(w,c,("start",APPS["pot"],None),True))
        self.assertEqual(a.left,3)
        self.assertEqual(c.hold,"empty dish")
        self.assertFalse(condition(w,APPS["pot"],"cooked","finished processing"))
        self.assertTrue(attained(w,[("process",APPS["pot"],"cooked"),("hold",0,"empty dish")]))
    def test_private_counter_forbidden(self):
        w=self.world();w.counters_allowed=SHARED
        c=w.members[0];c.hold="raw"
        self.assertFalse(interact(w,c,("put",(4,1),None),True))
    def test_wait_parser(self):
        self.assertEqual(parse_program("Wait until the green peas are present at the upper shared counter (2,1)."),
                         [("wait",(2,1),("green peas","present"))])
