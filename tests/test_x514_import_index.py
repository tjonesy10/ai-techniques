import unittest
import ast
from tools.x514_import_index import declarations, ReferenceVisitor, graph_of, reverse_closures, forward_reference, receipts, certify

class TestImportIndex(unittest.TestCase):
    def test_absolute_and_dynamic(self):
        src=b"import tools.a as a\nfrom tools import b\nfrom . import c\nif True:\n from src.d import f\n__import__('tools.c')"
        expected=["src.d","src.d.f","tools","tools.a","tools.b"]
        self.assertEqual(declarations(src),expected)
        v=ReferenceVisitor();v.visit(ast.parse(src));self.assertEqual(sorted(v.names),expected)
    def test_resolution_and_cycles(self):
        decl={"a":["b","missing"],"b":["c"],"c":["a"],"d":["a"]}
        g=graph_of(decl,decl)
        self.assertEqual(reverse_closures(g),forward_reference(g))
        self.assertEqual(reverse_closures(g)["a"],["b","c","d"])
        bigger=dict(decl,missing=[])
        self.assertIn("missing",graph_of(bigger,bigger)["a"])
    def test_revision_binding(self):
        first=receipts("r1","m","g",{"a":[]})["a"]
        second=receipts("r2","m","g",{"a":[]})["a"]
        self.assertFalse(certify(first,second))
        self.assertTrue(certify(first,first))
