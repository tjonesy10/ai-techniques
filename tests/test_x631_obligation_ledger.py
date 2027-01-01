from unittest import TestCase
from tools.x631_obligation_ledger import *

class Tests(TestCase):
    def test_revision_reopens(self):
        manifest={0:(0,1)}
        ev=[Event("receipt",0,0,1),Event("revise",0,1,2),Event("receipt",0,0,1),Event("receipt",0,1,2)]
        r=oracle(manifest,ev)
        self.assertEqual([x[1] for x in r],[False,True,False,False,True])
        self.assertEqual(r[3][0],"stale")
        for a in ("indexed","scan"):self.assertEqual(run_arm(a,manifest,ev)[0],r)
    def test_future_cannot_preaccept(self):
        m={0:(0,1)}
        ev=[Event("receipt",0,1,2),Event("revise",0,1,2)]
        self.assertEqual(run_arm("indexed",m,ev)[0][-1],("revision",False,(0,)))
        self.assertEqual(oracle(m,ev)[-1],("revision",False,(0,)))
    def test_invalid_receipts(self):
        m={0:(0,1)}
        ev=[Event("receipt",1,0,1),Event("receipt",0,0,9),Event("receipt",0,0,1),Event("receipt",0,0,1)]
        self.assertEqual([x[0] for x in oracle(m,ev)],["initial","unexpected","wrong","accepted","duplicate"])
    def test_replay_and_mutations(self):
        m,e=fixture(8,19,"revision");r=oracle(m,e)
        self.assertEqual(run_arm("indexed",m,e,restart=True)[0],r)
        self.assertEqual(controls(r),6)
