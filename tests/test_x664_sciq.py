import unittest
from tools.x664_sciq import matches,fields,canonical,grade,parse

class SciQ(unittest.TestCase):
    def test_boundary(self):
        self.assertEqual(matches("Water boils. A boiling point.","water boi point boiling".split()),[0,2,3])
        self.assertEqual(matches("The NÉW York.",["New","néw york","Yorkshire","no"]),[1])
    def test_identity(self):
        self.assertEqual(canonical("Q","S",["a","b","c","d"]),canonical("q","s",["d","c","b","a"]))
    def test_source_shape(self):
        self.assertIsNone(fields(dict(question="q",support="s",correct_answer="a",distractor1="A",distractor2="b",distractor3="c")))
    def test_grade(self):
        self.assertEqual([grade(x,2) for x in ([2,2],[3,3],[2,3],[None,2],[])],["correct","wrong","hold","hold","hold"])
    def test_log_integrity(self):
        mp={"a":{"order":[0,1,2,3]}}
        good="LOAD\t0\t0\na\t1\t41\tA\t1\t1\t4\t3\t2\t1\t0\t5"
        self.assertEqual(parse(good,mp)[0]["a"]["option"],0)
        for bad in (good.replace("\tA\t","\tB\t"),good+"\n"+good.splitlines()[1],good.replace("\t41\t","\txx\t")):
            with self.assertRaises(ValueError):parse(bad,mp)
