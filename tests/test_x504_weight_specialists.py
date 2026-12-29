"""Test the compact channel primitive on synthetic tensors, not held-out model data."""
import importlib.util
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))

@unittest.skipUnless(importlib.util.find_spec("torch") and importlib.util.find_spec("transformers"),"optional torch/transformers runtime")
class CompactPrimitive(unittest.TestCase):
    def test_dense_mask_equivalence(self):
        import torch
        from torch import nn
        from x504_weight_specialists import Narrow
        torch.manual_seed(71)
        class Base(nn.Module):
            def __init__(self):
                super().__init__()
                self.gate_proj=nn.Linear(8,16,bias=False)
                self.up_proj=nn.Linear(8,16,bias=False)
                self.down_proj=nn.Linear(16,8,bias=False)
        base=Base().eval();keep=[0,3,5,9,15];x=torch.randn(2,4,8)
        with torch.inference_mode():
            v=torch.nn.functional.silu(base.gate_proj(x))*base.up_proj(x)
            mask=torch.zeros(16);mask[keep]=1
            ref=base.down_proj(v*mask);compact=Narrow(base,keep).eval()
            y=compact(x)
            torch.testing.assert_close(ref,y,atol=1e-6,rtol=1e-6)
            self.assertLess(sum(p.numel() for p in compact.parameters()),sum(p.numel() for p in base.parameters()))
