import unittest
from tools.x432_nested_audit import execute,decode,reference,close
from tools.x432_nested_probe import grammar,prompt

class NestedTest(unittest.TestCase):
    def setUp(self):
        self.r={"input":"two plus three times four","tools":[{"name":n,"parameters":{"arg_0":{"description":"first"},"arg_1":{"description":"second"}}} for n in ("add","multiply")],
                "output":[{"name":"multiply","label":"$x","arguments":{"arg_0":3,"arg_1":4}},{"name":"add","label":"$y","arguments":{"arg_0":2,"arg_1":"$x.result$"}}]}
    def test_reference(self):
        p=reference(self.r)
        self.assertEqual(p,[["multiply",3,4],["add",2,"r1"]])
        self.assertEqual(execute(self.r,p),(14,1))
    def test_reject(self):
        for p in [[["add","r1",1]],[["add",True,1]],[["bad",1,2]],[["add",1]],[["add",1e50,2]],[]]:
            with self.assertRaises(ValueError):execute(self.r,p)
    def test_parse(self):
        self.assertEqual(decode('{"steps":[["add",1,2]]}'),[["add",1,2]])
        with self.assertRaises(ValueError):decode('{"steps":[],"steps":[]}')
        self.assertTrue(close(1.00000001,1));self.assertFalse(close(1.1,1))
    def test_prompt(self):
        self.assertIn("previous step",prompt(self.r))
        self.assertIn("multiply",grammar(self.r))
