import unittest
from tools.x356_typed_question_routing import Fit,sigmoid,compare_rows
class TestQuestionRouting(unittest.TestCase):
    def test_sigmoid_extreme(self):
        self.assertEqual(sigmoid(-1000),0);self.assertEqual(sigmoid(1000),1)
    def test_unknown_key_fallback(self):
        a=dict(key="a",st={"one"},q={"yes"},tie="x",y=True)
        b=dict(key="b",st={"two"},q={"no"},tie="y",y=False)
        r,_=Fit([a,b]).predictions(dict(key="c",st={"one"},q={"other"}))
        self.assertEqual(r["pooled"],r["key_prior"]);self.assertEqual(r["pooled"],r["naive_bayes"])
    def test_nb_parity(self):
        rows=[dict(key="a",st={"one",str(i)},q={"q"},tie=str(i),y=i<3) for i in range(6)]
        q=dict(key="a",st={"one","2"},q={"q"})
        a,_=Fit(rows).predictions(q);b,_=Fit(rows,True).predictions(q)
        for k in a:self.assertAlmostEqual(a[k],b[k])
    def test_corrupt_receipt(self):
        with self.assertRaises(AssertionError):compare_rows([{"predictions":{"a":.3}}],[{"predictions":{"a":.5}}])
