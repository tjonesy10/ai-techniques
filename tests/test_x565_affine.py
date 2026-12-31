import unittest
import numpy as np
from tools.x565_affine import (load_head, manifest, digest, canon, require_contract,
                               transform, compile_head, validate, release, controls)

class AffineHeadTests(unittest.TestCase):
    def test_valid_and_modified_manifest(self):
        raw,w,b=load_head(1)
        m=manifest(1,1); expected=digest(canon(m))
        require_contract(m,expected,1,1,raw)
        self.assertEqual(controls(1,1,raw,m,expected,np.zeros_like(w)),(10,10))
        with self.assertRaises(ValueError):
            require_contract(m,expected,1,2,raw)
    def test_fused_mapping(self):
        _,w,b=load_head(2)
        p,s,t=transform(manifest(2,3)); v,c=compile_head(w,b,p,s,t)
        y=np.arange(len(w),dtype=np.float64)%33/256-16/256
        validate(y)
        self.assertAlmostEqual(float(np.dot(w,y[p]*s+t)+b),float(np.dot(v,y)+c),places=11)
    def test_abstention_boundary(self):
        self.assertIsNone(release(0.))
        self.assertIsNone(release(-1e-8))
        self.assertEqual(release(1.1e-8),1)
        self.assertEqual(release(-1.1e-8),0)
