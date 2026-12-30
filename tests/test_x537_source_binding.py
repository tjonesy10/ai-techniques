import unittest
from fractions import Fraction
from tools.x537_source_binding_audit import operands,table_values,independent_cells,prose_index

class SourceBindings(unittest.TestCase):
    def test_literals(self):
        self.assertEqual(operands("subtract(2, 1), divide(#0, const_100)"),["2","1"])
        self.assertIsNone(operands("add(2, foo)"))
        self.assertIsNone(operands("add(2, 1) junk"))
        self.assertEqual(operands("-3"),["-3"])

    def test_duplicate_identity(self):
        row={"table":[["", "5"],["a","$5"],["b","5"],["c","(5)"]]}
        self.assertEqual(list(table_values(row)),[((1,1),Fraction(5)),((2,1),Fraction(5)),((3,1),Fraction(-5))])
        self.assertEqual(list(table_values(row)),independent_cells(row))

    def test_prose_boundaries(self):
        row={"pre_text":["a 10.5, b (10.5), c 1,000 and 10.5."],"post_text":["a10.5 10.567890123"]}
        idx=prose_index(row)
        self.assertEqual(len(idx[Fraction("10.5")]),2)
        self.assertEqual(len(idx[Fraction("-10.5")]),1)
        self.assertEqual(len(idx[Fraction(1000)]),1)
