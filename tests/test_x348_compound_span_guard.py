import unittest
from tools.x348_compound_span_guard import distractors,make_inputs,options
class TestCompoundGuard(unittest.TestCase):
    def test_wrong_source(self):
        c="The blue whale dives. The red squirrel jumps. A speedy rabbit eats. Orange birds sing."
        x=distractors(c,"What dives?",{"blue whale"})
        self.assertEqual(len(x),2)
        self.assertTrue(x[0][1]<=x[1][0] or x[1][1]<=x[0][0])
        self.assertTrue(all("whale" not in c[a:b] and "dives" not in c[a:b] for a,b in x))
    def test_options(self):
        self.assertEqual(set(options("question","wrong")),{"YES","NO"})
        self.assertEqual(options("question","wrong"),options("question","wrong"))
if __name__=="__main__":unittest.main()
