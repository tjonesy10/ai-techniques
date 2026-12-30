import tempfile
import unittest
from pathlib import Path

from runtime import source_text_receipts as s, schema_reports as base
from runtime.persistent_worker import hash_of


class SourceTextReceiptsTest(unittest.TestCase):
    def test_duplicate_spans_and_revisions(self):
        key=b"public-test-only"
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"t.db"
            text="é alpha alpha"
            epoch=base.set_grant(path,"a",True)
            digest=s.install(path,1,text)
            b=dict(task="a",rev=1,epoch=epoch,version=1,source=digest,address=[2,7])
            self.assertEqual(s.authorize(path,b,s.sign(b,key),key),"accepted")
            r=s.candidate(b,text)
            self.assertEqual(r["value"],"alpha")
            wrong=dict(r,address=[8,13]);wrong.pop("digest");wrong["digest"]=hash_of(wrong)
            self.assertEqual(s.publish(path,"a",wrong,key),"held")
            self.assertEqual(s.publish(path,"a",r,key),"publish")
            self.assertTrue(s.read(path,"a",r,key))
            self.assertEqual(s.publish(path,"a",r,key),"reuse")
            s.install(path,2,"x "+text)
            self.assertFalse(s.read(path,"a",r,key))
            self.assertEqual(s.publish(path,"a",r,key),"held")

    def test_invalid_bound_type(self):
        b=dict(task="a",rev=1,version=1,source="x",address=[False,1])
        with self.assertRaises(ValueError):
            s.candidate(b,"x")
