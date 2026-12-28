import hashlib
import json
from pathlib import Path
import sqlite3
import unittest
from runtime.verified.adapters.proposal_acceptance_fixture import canonical, semantic_check, no_duplicates
from tools.x438_proposal_audit import corruptions, oracle

class ProposalTests(unittest.TestCase):
    def test_strict_duplicate_fields(self):
        with self.assertRaises(ValueError):
            no_duplicates([("revision",1),("revision",1)])
        self.assertTrue(oracle(["A","A","B"],'["B"," A ","A"]'))
        self.assertFalse(oracle(["A","A","B"],'["A","B"]'))
        self.assertEqual(corruptions(),3)

    def test_signed_bytes_not_semantics(self):
        with sqlite3.connect(":memory:") as c:
            c.execute("create table proposal_bytes(provider,effect,payload)")
            c.execute("create table task_reference(provider,scope,k,task_id,revision,ids)")
            c.execute("insert into task_reference values(1,1,1,'task',1,'[\"A\"]')")
            for answer,rev,expected in [('["A"]',1,True),('["B"]',1,False),('["A"]',2,False),('["A"]',True,False)]:
                payload=canonical("task",rev,answer)
                c.execute("delete from proposal_bytes")
                c.execute("insert into proposal_bytes values(1,101,?)",(payload,))
                dig=hashlib.sha256(payload).hexdigest()
                self.assertEqual(semantic_check(payload,c,(1,1,1,dig),(1,1,1,dig,101)),expected)

    def test_recorded_results(self):
        p=Path(__file__).resolve().parents[1]/"runs/X438-dev-001/metrics.json"
        m=json.loads(p.read_text())
        self.assertEqual(sum(m["gates"].values()),6)
        self.assertEqual(m["counts"]["verified_correct"],85)
        self.assertEqual(m["counts"]["verified_wrong"],0)
        self.assertEqual(m["outcomes"]["signed_wrong/invalid_semantics"],120)
        self.assertEqual(len(m["crashes"]),4)
