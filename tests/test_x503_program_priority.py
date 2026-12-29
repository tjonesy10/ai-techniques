import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from x503_program_priority import features,prepare_env,priority,metrics,predict
from x503_verify import independent_order,accept_order

class ProgramPriority(unittest.TestCase):
    def test_lexical_crossover(self):
        e="# Task documentation\nalpha beta\n# Implementation under test\nalpha gamma\n# Execution context\ndelta"
        a=features("gamma",prepare_env(e));b=features("beta",prepare_env(e))
        self.assertEqual(len(a),21);self.assertEqual(a[12],1);self.assertEqual(b[12],0)
        self.assertEqual(b[15],1)
    def test_order_and_equal_budget(self):
        g={"stem":"s","arm":"heldout","rows":[[str(i),str(i),[float(i)]+[0.]*20] for i in range(8)]}
        labels={"s":{str(i):int(i>=6) for i in range(8)}}
        p=priority(g,predict(g,"length"))
        self.assertEqual(p[:2],["7","6"])
        self.assertEqual(p,independent_order(g,"length"))
        self.assertEqual(metrics([g],{"s":p},labels,"heldout")["recall_macro"],1)
        self.assertFalse(accept_order(p,p[::-1]));self.assertFalse(accept_order(p,p[:-1]))
    def test_hash_ties_and_reversal(self):
        g={"rows":[[str(i),str(i),[0.]*21] for i in range(16)]}
        expected=priority(g,[0.]*16)
        g["rows"].reverse()
        self.assertEqual(priority(g,[0.]*16),expected)
