import unittest
from tools import x475_cogs_binding
import sys
sys.modules.setdefault("x475_cogs_binding",x475_cogs_binding)
from tools import audit_x475_cogs_binding
sys.modules.setdefault("audit_x475_cogs_binding",audit_x475_cogs_binding)
from tools.x476_local_binding import model,local
from tools.x476_counterfactual import variants
from tools.audit_x476_local_binding import canonical

class CompositionalBinding(unittest.TestCase):
    def test_recursive_cp(self):
        train=[("Emma liked that Liam liked a dog .","like . agent ( x _ 1 , Emma ) AND like . ccomp ( x _ 1 , x _ 4 ) AND like . agent ( x _ 4 , Liam ) AND like . theme ( x _ 4 , x _ 6 ) AND dog ( x _ 6 )","in_distribution"),
               ("James","James","primitive"),("Ava","Ava","primitive")]
        m=model(train)
        text="James liked that Ava liked that Liam liked a dog ."
        result=local(text,m,"local_typed")
        self.assertIsNotNone(result)
        self.assertIn("like . ccomp ( x _ 4 , x _ 7 )",result)
        self.assertIsNone(local("Unknown liked a dog .",m,"local_typed"))
    def test_counterfactual_prefix(self):
        text="Emma liked a dog ."; target="like . agent ( x _ 1 , Emma ) AND like . theme ( x _ 1 , x _ 3 ) AND dog ( x _ 3 )"
        out=list(variants(text,target))
        self.assertEqual(len(out),3)
        for i,(s,t,_) in zip((1,4,8),out):
            self.assertEqual(len(canonical(s,t)),3+2*i)
            self.assertIn(f"dog ( x _ {3+3*i} )",t)
if __name__=="__main__": unittest.main()
