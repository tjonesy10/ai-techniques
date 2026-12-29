import unittest
from tools.x479_pbe import synthesize, execute, split
from tools.audit_x479_pbe import interpret


class PbeTests(unittest.TestCase):
    def test_composition(self):
        demos=[(("abc",),"abc!"), (("xy",),"xy!"), (("z",),"z!")]
        s,c=synthesize(demos)
        self.assertFalse(s)
        self.assertTrue(c)
        self.assertEqual(execute(c[0],("other",)), "other!")
        self.assertEqual(interpret(c[0],("other",)), "other!")

    def test_invalid_bounds_hold(self):
        p=(("slice",0,("digits",0,0),("digits",0,1),"id"),)
        self.assertIsNone(execute(p,("abc",)))
        self.assertIsNone(interpret(p,("abc",)))

    def test_holdout_selection_ignores_outputs(self):
        d=[{"Input":[f"x{i}"],"Output":str(i)} for i in range(7)]
        a=split(d)
        for row in d:
            row["Output"]="other"
        b=split(d)
        self.assertEqual([r for r,y in a[0]],[r for r,y in b[0]])
        self.assertEqual([r for r,y in a[1]],[r for r,y in b[1]])
