import tempfile
import unittest
from pathlib import Path
from src.checked_action import Coordinator
from benchmarks.integration.fixtures import set_event

class CheckedActionTest(unittest.TestCase):
    def test_receipt_and_revocation(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(Path(d)/"db")
            c.append([set_event("j",k,v) for k,v in {"approval":True,"quality":True,"veto":False,"destination":"A"}.items()])
            p=c.plan("j","a")
            self.assertEqual(c.execute(p),"applied")
            c.append([set_event("j","approval",False,1)])
            self.assertEqual(c.execute(p),"already_applied")
            self.assertEqual(c.execute(c.plan("j","b")),"blocked")
            self.assertEqual(c.effects(),[("a","j","A")])
    def test_stale_correction_then_replan(self):
        with tempfile.TemporaryDirectory() as d:
            c=Coordinator(Path(d)/"db")
            c.append([set_event("j",k,v) for k,v in {"approval":True,"quality":True,"veto":False,"destination":"A"}.items()])
            p=c.plan("j","a")
            c.append([set_event("j","destination","B",1)])
            self.assertEqual(c.execute(p),"stale")
            self.assertEqual(c.execute(c.plan("j","a")),"applied")
            self.assertEqual(c.effects(),[("a","j","B")])
