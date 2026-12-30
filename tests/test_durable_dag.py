import tempfile
import unittest
from pathlib import Path
from runtime import durable_dag as d, schema_reports as base, calculation_dag as g
from tools.x523_durable_dag import fixture, reference, rehash, U, E

class DurableDagTest(unittest.TestCase):
    def test_exact_dimensions(self):
        for i in range(4):
            cells,p,e=fixture(i,1)
            self.assertTrue(reference(d.evaluate(p,cells),e))
        with self.assertRaises(g.Hold):
            d.evaluate([["add",["cell","a"],["cell","foreign"]]],cells)

    def test_type_aliases(self):
        cells,p,_=fixture(0,1)
        with self.assertRaises(g.Hold):
            d.evaluate([["multiply",["cell","a"],["const",True]]],cells)
        for v in ([True,1,U],[1,1,[True,0,0,0]],[2,2,U]):
            with self.assertRaises(g.Hold):
                d.decoded(v)

    def test_source_contract_and_grant(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"test.db"
            cells,p,e=fixture(0,1)
            source=d.install(path,1,cells); epoch=base.set_grant(path,"t",True)
            b=dict(task="t",rev=1,version=1,epoch=epoch,source=source,program=p,unit=e[-1][1])
            r=d.make_receipt(b,d.evaluate(p,cells))
            self.assertEqual(d.publish(path,"t",r),"held")
            self.assertEqual(d.authorize(path,b,d.sign(b)),"accepted")
            self.assertEqual(d.publish(path,"t",rehash(r,rev=True)),"held")
            self.assertEqual(d.publish(path,"t",r),"publish")
            self.assertTrue(d.read(path,"t",r))
            base.set_grant(path,"t",False)
            self.assertFalse(d.read(path,"t",r))
            base.set_grant(path,"t",True)
            self.assertFalse(d.read(path,"t",r))
            d.install(path,2,cells)
            self.assertFalse(d.read(path,"t",r))
