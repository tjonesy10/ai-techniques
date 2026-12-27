import unittest
from tools.x371_event_memory import decide, evaluate, update, Memory
from tools.x371_event_audit import independent
from tools.x369_eligibility import NOW

class EventMemoryTest(unittest.TestCase):
    def setUp(self):
        self.k=("A","2024-05-15");self.k2=("B","2024-05-15")
        self.rs={"R":{"cabin":"business","created_at":"2024-05-10 15:00:00","insurance":False,"reason":"health","baggage":0,"legs":(self.k,self.k2)}}
        self.f={self.k:"on time",self.k2:"delayed"};self.p={"recent_hours":24,"covered":("health","weather"),"cabins":("business",)}
    def test_precedence_and_shared_updates(self):
        a,proof,n=decide("R",self.rs,self.f,self.p);self.assertEqual(a,1)
        mem=Memory();mem.replace("R",proof);self.assertEqual(len(mem.index[("flight",self.k,"status")]),1)
        self.assertNotIn(("reservation","R","baggage"),mem.index)
        update(("flight",self.k,"status","flying"),self.rs,self.f,self.p)
        self.assertFalse(all(evaluate(k,"R",self.rs,self.f,self.p)==v for k,v in proof))
        a,proof,n=decide("R",self.rs,self.f,self.p);self.assertEqual(a,2);mem.replace("R",proof)
        self.assertEqual(mem.references,1)
        self.assertNotIn(("policy","global","cabins"),mem.index)
    def test_policy_global_scope(self):
        self.rs["R"]["cabin"]="economy"
        a,proof,n=decide("R",self.rs,self.f,self.p);self.assertEqual(a,0)
        mem=Memory();mem.replace("R",proof);self.assertIn(("policy","global","cabins"),mem.index)
        self.assertTrue(update(("policy","global","cabins",("business","economy")),self.rs,self.f,self.p))
        self.assertFalse(all(evaluate(k,"R",self.rs,self.f,self.p)==v for k,v in proof))
        self.assertEqual(decide("R",self.rs,self.f,self.p)[0],1)
    def test_independent_agreement(self):
        for a in ("on time","flying","cancelled","landed"):
            self.f[self.k]=a
            for c in ("business","economy"):
                self.rs["R"]["cabin"]=c
                for ins in (True,False):
                    self.rs["R"]["insurance"]=ins
                    r={"R":[__import__("datetime").datetime.fromisoformat(self.rs["R"]["created_at"]),c,ins,"health",0]}
                    actual=decide("R",self.rs,self.f,self.p);ref=independent("R",r,{"R":[self.k,self.k2]},self.f,[24,{"health","weather"},{"business"}])
                    self.assertEqual((actual[0],actual[2]),(ref[0],ref[2]))
