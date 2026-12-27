import unittest
from tools.x360_language_semantics import execute,extract,Abstain

FIXED={t:t for t in ('int','if','else','while','halt','break','continue','=','+','-','*','/','%','<','<=','>','>=','==','!=','&&','||','!')}
class TestSemantics(unittest.TestCase):
    def test_loop(self):
        r=execute("int a; a = 4; int b; while(a > 0){b = (b + a); a = (a - 1);};",FIXED)
        self.assertEqual(r["store"],{"a":0,"b":10})
    def test_swapped(self):
        alt=dict(FIXED,**{"+":"-","-":"+"})
        self.assertEqual(execute("int a; a = (7 - 3);",alt)["store"],{"a":10})
    def test_obfuscated(self):
        alt={**FIXED,"¤":"=","§":"+"}
        self.assertEqual(execute("int a; a ¤ (7 § 3);",alt)["store"],{"a":10})
    def test_fail_closed(self):
        for code in ("x = 1;","int x; x = 1 / 0;","int x; x = 9999999999999;","halt", "int x; while(true){};"):
            self.assertIsNone(execute(code,FIXED)["store"])
    def test_bad_spec(self):
        with self.assertRaises(Abstain):extract("not a K specification")
    def test_integer_types_and_remainder(self):
        self.assertEqual(execute("int x; x = ((- 7) % 3);",FIXED)["store"],{"x":-1})
        self.assertIsNone(execute("int x; x = true;",FIXED)["store"])
if __name__=="__main__":unittest.main()
