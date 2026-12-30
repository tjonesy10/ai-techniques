import unittest
from decimal import Decimal

from runtime import calculation_dag as g, durable_dag as d
from tools.x536_conversation_dag import qualify, independently, check, suffix, prefix, publisher_ok


def fixture():
    return {"table":[["","a","b"],["value","12","3"]],
            "annotation":{"turn_program":["12","subtract(12, 3)","subtract(12, 3), divide(#0, 3)"]}}


class ConversationHandoff(unittest.TestCase):
    def test_prefix_is_ordered_and_literal_not_a_program(self):
        row=fixture()
        cells,programs=qualify(row)
        literal,first,second=programs
        self.assertFalse(prefix(literal,first))
        self.assertTrue(prefix(first,second))
        self.assertFalse(prefix(second,first))
        self.assertFalse(prefix(first,first))
        self.assertFalse(prefix([["multiply",*first[0][1:]]],second))
        values=suffix(second,cells,d.evaluate(first,cells))
        self.assertEqual(values,d.evaluate(second,cells))
        reference=independently(row,row["annotation"]["turn_program"][-1],second)
        self.assertEqual(reference,[Decimal(9),Decimal(3)])
        self.assertTrue(check(values,reference))
        self.assertTrue(publisher_ok(reference,3.000005))
        self.assertFalse(publisher_ok(reference,3.000006))

    def test_missing_or_duplicate_cell_held(self):
        row=fixture()
        row["table"].append(["another","12","100"])
        with self.assertRaisesRegex(g.Hold,"ambiguous_or_missing_cell"):
            qualify(row)

    def test_reference_checks_operand_and_operation(self):
        row=fixture()
        _,programs=qualify(row)
        raw=row["annotation"]["turn_program"][1]
        with self.assertRaises(AssertionError):
            independently(row,raw,[["add",*programs[1][0][1:]]])
        with self.assertRaises(AssertionError):
            independently(row,raw,[["subtract",["cell","1:2"],["cell","1:1"]]])
