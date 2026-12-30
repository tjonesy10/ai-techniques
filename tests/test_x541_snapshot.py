import tempfile
import unittest
from pathlib import Path

from runtime import source_bound_dag as s, durable_dag as d, schema_reports as base
from runtime.persistent_worker import canon,hash_of
from tools.x541_snapshot_cache import Backend

class TestSnapshotMemo(unittest.TestCase):
    def test_exact_bytes_and_current_grant(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"one.db";b=Backend("memo")
            doc={"table":[["name","amt"],["one","5"]],"pre_text":[],"post_text":[]}
            addresses=[["table",1,1,0]]
            digest,bindings,cells=b.install(path,1,doc,addresses)
            epoch=base.set_grant(path,"claim",True)
            contract=dict(task="claim",rev=1,epoch=epoch,version=1,source=digest,
                          program=[["observe",["cell",next(iter(bindings))]]],unit=d.ZERO)
            receipt=d.make_receipt(contract,d.evaluate(contract["program"],cells))
            tag=d.sign(contract)
            self.assertEqual(b.authorize(path,contract,tag),"accepted")
            self.assertEqual(b.publish(path,"claim",receipt),"publish")
            self.assertTrue(b.read(path,"claim",receipt))
            self.assertEqual((b.verifier.hits,b.verifier.misses),(2,1))
            base.set_grant(path,"claim",False)
            self.assertFalse(b.read(path,"claim",receipt))
            base.set_grant(path,"claim",True)
            self.assertFalse(b.read(path,"claim",receipt))
            with base.transaction(path) as c:
                c.execute("DROP TRIGGER dag_documents_no_update")
                doc["post_text"].append("altered")
                c.execute("UPDATE dag_documents SET body=?",(canon(doc),))
                self.assertIsNone(b.verifier(c))
            with base.transaction(path) as c:
                self.assertIsNone(b.verifier(c))
            self.assertEqual(b.verifier.misses,3)
    def test_public_wrapper_cannot_inject_verifier(self):
        with self.assertRaises(TypeError):
            s.authorize("unused",{}, "",snapshot_fn=lambda c: None)
