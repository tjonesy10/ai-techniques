import unittest
from tools.x433_incremental_probe import position_grammar,next_grammar,next_prompt,arg_rule
class IncrementalTest(unittest.TestCase):
    def setUp(self):
        self.r={"input":"test","tools":[{"name":"add","parameters":{"arg_0":{"description":"first"},"arg_1":{"description":"second"}}}]}
    def test_position(self):
        g=position_grammar(self.r)
        self.assertEqual(arg_rule(1),"arg1 ::= number")
        self.assertIn('arg2 ::= number |',g)
        self.assertNotIn('"r6"',arg_rule(6))
        self.assertNotIn('stop',next_grammar(self.r,1))
        self.assertIn('stop',next_grammar(self.r,2))
    def test_feedback(self):
        p=next_prompt(self.r,[["add",1,2]],[3]);self.assertIn("r1 = 3",p);self.assertIn("Question: test",p)
