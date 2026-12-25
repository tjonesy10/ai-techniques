from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from src.claim_gate import initialize,issue,revise,propose,release,visible


class ClaimGateTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=str(Path(self.tmp.name)/"db")
        self.source="Bob is red $query$ Bob is red."
        initialize(self.path,self.source)
        issue(self.path,"job")
        self.packet=propose(self.source)

    def test_history_not_active(self):
        self.assertEqual(release(self.path,"issued_checked","job","op",self.packet),"released")
        self.assertEqual(visible(self.path),[("op","true")])
        revise(self.path,source=self.source)
        self.assertEqual(visible(self.path),[])
        self.assertEqual(release(self.path,"issued_checked","job","op",self.packet),"replay")
        self.assertEqual(visible(self.path),[])
        with self.assertRaises(ValueError):issue(self.path,"job")
        issue(self.path,"next")
        self.assertEqual(release(self.path,"issued_checked","next","op",self.packet),"collision")
        self.assertEqual(release(self.path,"issued_checked","next","new-op",self.packet),"released")

    def test_malformed(self):
        for packet in (None,[],{},{"target":"Bob is red."}):
            self.assertEqual(release(self.path,"issued_checked","job","op",packet),"blocked")
        for value in (None,[],{"not_query":{},"query":{}}):
            p=deepcopy(self.packet);p["proofs"]=value
            self.assertEqual(release(self.path,"issued_checked","job","op",p),"blocked")
        self.assertEqual(visible(self.path),[])

    def test_unsupported_job(self):
        revise(self.path,active=False)
        with self.assertRaises(ValueError):issue(self.path,"new")
        self.assertEqual(release(self.path,"issued_checked","job","op",self.packet),"blocked")
