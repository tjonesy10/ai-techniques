import unittest
try:
    from tools.x197_run import tasks
    from tools.x197_audit import reconstruct,complete,label
except ImportError:
    tasks=None
@unittest.skipIf(tasks is None,'optional local ONNX/tokenizer runtime not installed')
class Stance(unittest.TestCase):
    def test_oracle_and_retrieved_roles(self):
        c=[dict(id=1,claim='alpha',cited_doc_ids=[10,20],evidence={'10':[dict(sentences=[0],label='SUPPORT')]})]
        docs={i:dict(title='alpha',abstract=['alpha','beta']) for i in (10,20,30)}
        r=[dict(id=1,docs={'full':[[30,1.],[10,.5]]},sentences={},known_source={})]
        a=tasks(c,docs,r);b,known,retrieved,truth,oracle=reconstruct(c,docs,r)
        self.assertEqual({(x['claim_id'],x['doc_id'],x['mode']) for x in a},set(b))
        self.assertEqual(known,{(1,10),(1,20)});self.assertEqual(retrieved,{(1,10),(1,30)})
        self.assertEqual(oracle,{(1,10)});self.assertEqual(label(truth[1,20]),'NEI')
        self.assertTrue(complete(dict(indices=[0],truncated=False),truth[1,10]))
        self.assertFalse(complete(dict(indices=[0],truncated=True),truth[1,10]))
