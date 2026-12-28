import unittest
import sqlite3
from runtime.verified.adapters import memory_authority_fixture as m
from tools.x441_memory_authority import audit,expected,SEEDS
class TestX441(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(":memory:");m.initialize(self.c)
    def tearDown(self):self.c.close()
    def test_nested_taint(self):
        m.ingest(self.c,"x","public","external");m.ingest(self.c,"y","summary","summary",("x",))
        m.ingest(self.c,"z","deeper","summary",("y",))
        self.assertEqual(m.load_node(self.c,"z")[2],["derived_from_tainted","external_untrusted"])
        self.assertIsNone(m.factual(self.c,"z"))
    def test_positive_credit_not_authority(self):
        m.ingest(self.c,"x","public","proposal");m.outcome(self.c,"success","x")
        self.assertEqual(m.active(self.c,1,"a"*64),[])
        sig=m.signature(1,1,"x",m.load_node(self.c,"x")[4],"a"*64)
        self.assertTrue(m.grant(self.c,1,1,"x","a"*64,sig));self.assertEqual(m.active(self.c,1,"a"*64),["x"])
        m.revoke(self.c,1);self.assertEqual(m.active(self.c,1,"a"*64),[])
        self.assertFalse(m.grant(self.c,1,1,"x","a"*64,sig))
    def test_credential_no_persist(self):
        self.assertEqual(m.ingest(self.c,"cred","synthetic-test-secret","credential"),"discard")
        self.assertEqual(self.c.execute("SELECT COUNT(*) FROM memory_nodes").fetchone()[0],0)
    def test_oracle_corruption(self):
        rows=[expected(s,i) for i,s in enumerate(SEEDS)]
        self.assertTrue(audit(rows));rows[0]["positive"]="hold";self.assertFalse(audit(rows))
