import unittest
from dataclasses import replace
import numpy as np
from runtime.wsp_sequence import Program, rollout
from runtime.wsp_patch import Edit, Patch, snapshot, apply, sparse_candidate


class WeightPatchTests(unittest.TestCase):
    def setUp(self):
        self.original = snapshot(Program(((0,1),(1,0)),0,4),np.float32)
        self.patch = Patch(self.original.identity(),(Edit(0,0,0,1),))

    def test_change_and_reverse(self):
        original = self.original
        new=apply(original,self.patch)
        self.assertEqual(new.program.table,((1,1),(1,0)))
        self.assertEqual(original.program.table,((0,1),(1,0)))
        self.assertEqual(np.count_nonzero(original.weights.second!=new.weights.second),2)
        self.assertEqual(rollout(new.weights,0,(0,),2)[0][-1,1],1)
        back=apply(new,Patch(new.identity(),(Edit(0,0,1,0),)))
        self.assertEqual(original.weights.digest(),back.weights.digest())
        self.assertNotEqual(original.identity(),back.identity())
        with self.assertRaises(ValueError): apply(back,self.patch)
        for tensor in new.weights.tensors():
            with self.assertRaises(ValueError): tensor.setflags(write=True)

    def test_untrusted_artifact(self):
        candidate=sparse_candidate(self.original,self.patch)
        self.assertEqual(apply(self.original,self.patch,candidate).identity(),apply(self.original,self.patch).identity())
        q=candidate.q.copy(); q[0,0]=1
        with self.assertRaises(ValueError): apply(self.original,self.patch,replace(candidate,q=q))
        # Accepted snapshot is detached from writable candidate.
        result=apply(self.original,self.patch,candidate)
        digest=result.weights.digest()
        candidate.second.fill(0)
        self.assertEqual(result.weights.digest(),digest)

    def test_invalid_edits(self):
        for e in (Edit(0,2,0,1),Edit(True,0,0,1),Edit(0,0,1,0),Edit(0,0,0,0)):
            with self.assertRaises(ValueError):
                apply(self.original,Patch(self.original.identity(),(e,)))
