import unittest
from runtime.observation_projection import Fact,Mutation,project

class ObservationProjectionTest(unittest.TestCase):
    def setUp(self):
        self.fields=frozenset(("a","b","c"))
        self.state={"a":Fact(("A",),"t0"),"b":Fact((),"t0")}
        self.m=Mutation("a","B","t1")
    def run_policy(self,p,status="unreviewed",prop=None):
        return project(self.state,self.fields,p,prop,status,frozenset(("a","c")),frozenset(("b",)))
    def test_unknown_is_not_absence(self):
        self.assertEqual(self.run_policy("global"),{})
        r=self.run_policy("schema");self.assertEqual(r,{"b":Fact((),"t0")})
        self.assertNotIn("c",r)
    def test_reviewed_update(self):
        r=self.run_policy("schema","one",self.m)
        self.assertEqual(r["a"],Fact(("B",),"t1"));self.assertEqual(r["b"],self.state["b"])
        self.assertEqual(self.state["a"].origin,"t0")
    def test_unreviewed_proposal_not_authority(self):
        self.assertEqual(self.run_policy("verified_retain",prop=self.m),self.state)
        self.assertNotIn("a",self.run_policy("candidate",prop=self.m))
        self.assertEqual(self.run_policy("blind",prop=self.m)["a"].values,("B",))
    def test_oracle_mask_is_distinct(self):
        self.assertEqual(self.run_policy("oracle_mask"),{"a":self.state["a"]})
    def test_reject_malformed(self):
        with self.assertRaises(ValueError):self.run_policy("schema","one")
        with self.assertRaises(ValueError):self.run_policy("schema",prop=Mutation("outside","v","t"))
        with self.assertRaises(ValueError):self.run_policy("not-policy")
        with self.assertRaises(ValueError):self.run_policy("schema","unknown-status")
if __name__=="__main__":unittest.main()
