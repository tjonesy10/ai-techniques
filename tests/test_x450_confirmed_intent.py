import sqlite3
import tempfile
import unittest
from pathlib import Path

from runtime import persistent_worker_confirmation as gate
from tools.x450_confirmed_intent import body, offer, source, submit, state


class ConfirmedIntentTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/"local.db"
        source(self.db,1,[["north",4,6],["south",4,8]])
        self.short=[["north","units"],["north","count"]]
        self.d,_=offer(self.db,"x",1,self.short)

    def test_selection_and_out_of_list_correction(self):
        before=state(self.db)
        self.assertEqual(submit(self.db,body("x",1,self.d,"none")),{"status":"none"})
        self.assertEqual(submit(self.db,body("x",1,self.d,"select",["south","amount"])),{"status":"held"})
        self.assertEqual(state(self.db),before)
        reply=body("x",1,self.d,"correct",["south","amount"])
        self.assertEqual(submit(self.db,reply),{"status":"accepted"})
        self.assertEqual(submit(self.db,reply),{"status":"replay"})
        result=gate.generate(self.db,"x")
        self.assertEqual(result["report"]["value"],8)
        self.assertTrue(gate.read_current(self.db,"x",result["report"]))

    def test_source_and_intent_versions_independent(self):
        submit(self.db,body("x",1,self.d,"select",["north","units"]))
        r=gate.generate(self.db,"x")["report"]
        source(self.db,2,[["north",4,6],["south",4,8]])
        self.assertFalse(gate.read_current(self.db,"x",r))
        newer=gate.generate(self.db,"x")["report"]
        self.assertEqual(newer["value"],r["value"])
        offer(self.db,"x",2,self.short)
        self.assertFalse(gate.read_current(self.db,"x",newer))
        self.assertEqual(gate.generate(self.db,"x"),{"status":"held"})

    def test_conflict_and_regrant(self):
        b=body("x",1,self.d,"select",["north","units"])
        submit(self.db,b)
        r=gate.generate(self.db,"x")["report"]
        gate.set_grant(self.db,"x",False)
        gate.set_grant(self.db,"x",True)
        self.assertFalse(gate.read_current(self.db,"x",r))
        self.assertEqual(submit(self.db,b),{"status":"held"})
        d,_=offer(self.db,"x",2,self.short)
        self.assertEqual(submit(self.db,body("x",2,d,"select",["north","units"],epoch=3)),{"status":"accepted"})
        self.assertEqual(gate.generate(self.db,"x")["status"],"publish")
        self.assertEqual(gate.open_offer(self.db,"x",2,"conflicting",self.short)["status"],"conflict")
        self.assertEqual(gate.generate(self.db,"x"),{"status":"held"})

    def test_immutable_and_wrong_revision_type(self):
        b=body("x",True,self.d,"select",["north","units"])
        self.assertEqual(submit(self.db,b),{"status":"held"})
        b["rev"]=1
        self.assertEqual(submit(self.db,b),{"status":"accepted"})
        with sqlite3.connect(self.db) as c:
            with self.assertRaises(sqlite3.IntegrityError):
                c.execute("UPDATE intent_approvals SET body='{}'")
            with self.assertRaises(sqlite3.IntegrityError):
                c.execute("DELETE FROM intent_offers")


if __name__=="__main__":
    unittest.main()
