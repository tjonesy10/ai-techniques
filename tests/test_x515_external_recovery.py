import ast
import unittest
from tools.x515_external_recovery import declarations, resolve, ref_resolve, Visitor

class TestExternalRecovery(unittest.TestCase):
    def test_relative_renamed_module(self):
        raw=b"from . import b\nfrom .. import c\nfrom ... import d\nimport p.q.e\nimport extern"
        dec=declarations(raw)
        visitor=Visitor();visitor.visit(ast.parse(raw))
        self.assertEqual(dec,sorted(visitor.items))
        mods={"p","p.q","p.q.b","p.c","p.q.e","z.q.b"}
        self.assertEqual(resolve("p.q.a",False,dec,mods),["p","p.c","p.q","p.q.b","p.q.e"])
        self.assertEqual(resolve("p.q.a",False,dec,mods),ref_resolve("p.q.a",False,dec,mods))
        self.assertEqual(resolve("p.q",True,dec,mods),resolve("p.q.a",False,dec,mods))
        self.assertNotEqual(resolve("z.q.a",False,dec,mods),resolve("p.q.a",False,dec,mods))
