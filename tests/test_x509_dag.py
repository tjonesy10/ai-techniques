from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from x509_dag import linear,literal,selected_option,Unsupported,evaluate
from x509_verify import expected

class MathDAG(unittest.TestCase):
    def test_reused_intermediate_addresses(self):
        t,v,r,n=linear("add(n0,n2)|multiply(#0,#0)|subtract(#1,n1)|",[2,3,4])
        self.assertEqual((v,r,n),(33,(0,1,2),3))
        self.assertEqual(t,literal("subtract(multiply(add(4,2),add(2,4)),3)"))
    def test_no_dead_invalid_or_future_steps(self):
        for s in ("add(n0,n1)|add(n1,n2)", "add(#0,n1)", "divide(n0,const_999)",
                  "add(n8,n0)", "divide(n1,const_1)|sqrt(#0,n1)"):
            with self.subTest(s=s),self.assertRaises(Unsupported):
                linear(s,[2,3,4])
    def test_numeric_correctness_separate_from_source_agreement(self):
        row=dict(Problem="2 apples 3 oranges 4 baskets",linear_formula="add(n0,n1)|multiply(#0,n2)",
                 annotated_formula="multiply(add(2,3),4)",options="a ) 12 , b ) 20 , c ) 25 , d ) 15 , e ) 7",correct="a")
        r=evaluate(row)
        self.assertEqual((r["dual"],r["answer"]),("20","12"))
        self.assertEqual({k:r[k] for k in expected(row)},expected(row))
        row["annotated_formula"]="multiply(add(2,4),3)"
        self.assertIsNone(evaluate(row)["dual"])
    def test_occurrence_not_distinct_slot(self):
        t,v,r,n=linear("subtract(n2,n0)|",[7,7,9])
        self.assertEqual((v,r),(2,(0,2)))
    def test_option_hold(self):
        row={"options":"a ) 7 / 8, b ) 2, c ) 3, d ) 4, e ) 5","correct":"a"}
        with self.assertRaises(Unsupported):selected_option(row)
